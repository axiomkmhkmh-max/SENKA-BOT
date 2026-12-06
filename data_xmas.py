"""THE LAST CHRISTMAS — "When the snow remembers your name." Pure data and rules, no I/O (the database side is service_xmas.py).

The event is fully automatic: it opens on 25 December 00:00:00 and closes on 26 December 00:00:00 in the timezone given by
EVENT_TIMEZONE (UTC when unset or unknown). The year is detected from the clock, nothing is configured per year.

What it adds to the shared world
  * Frozen World: four frozen zones with their own enemy pool and Corruption. Enemies are fought with the normal PvE engine
    (service_combat.pve_start), so every weapon, armour, artifact and release works exactly as in any other hunt.
  * World Corruption: the average of the zones. It grows while enemies are alive and falls when they are beaten. It makes the
    zone's enemies stronger, pacifying slower and the Silent King harder to hurt, and it decides the ending.
  * The Silent King: ONE shared HP pool. Four phases separated by three Ice Seals. Until a seal is broken the King cannot fall
    below that phase's gate (75% / 50% / 25%), so the community must pacify zones, break the seals and then finish him.
    Players are Damage (strike) or Support (kindle warmth: thaws chill, lifts everyone's damage).
  * Forgotten Gifts, Secret Missions, a Frost Shard shop, three Endings and permanent event gear.
Nothing here is cosmetic only: every number below is read by real combat, real drops or real rewards.
"""
import random
from datetime import datetime, timezone, tzinfo

# ---- timing -----------------------------------------------------------------------------------------------------------------------
START_MONTH, START_DAY = 12, 25
END_MONTH, END_DAY = 12, 26


def get_tz(name) -> tzinfo:
    """EVENT_TIMEZONE -> tzinfo (zoneinfo). Empty or unknown names fall back to UTC; the event must never crash on a typo."""
    try:
        from zoneinfo import ZoneInfo
        if name and str(name).strip():
            return ZoneInfo(str(name).strip())
    except Exception:
        pass
    return timezone.utc


def window(year: int, tz: tzinfo) -> tuple:
    """(start_ts, end_ts) of the event of `year`: [25 Dec 00:00:00, 26 Dec 00:00:00) in tz."""
    s = datetime(year, START_MONTH, START_DAY, 0, 0, 0, tzinfo=tz)
    e = datetime(year, END_MONTH, END_DAY, 0, 0, 0, tzinfo=tz)
    return s.timestamp(), e.timestamp()


def event_year(now_ts: float, tz: tzinfo) -> int:
    return datetime.fromtimestamp(now_ts, tz).year


def phase_at(now_ts: float, tz: tzinfo) -> tuple:
    """(year, 'before' | 'active' | 'after') for the event of the clock's own year."""
    y = event_year(now_ts, tz)
    s, e = window(y, tz)
    return y, ("before" if now_ts < s else "active" if now_ts < e else "after")


def event_id(year: int) -> str:
    return f"xmas:{int(year)}"


def member_id(year: int, uid: int) -> str:
    return f"{int(year)}:{int(uid)}"


# ---- zones, seals -----------------------------------------------------------------------------------------------------------------
# scale: enemy strength of the zone; seal: the Ice Seal that lives there (None = no seal)
ZONES = {
    "soul_society": {"icon": "🏮", "scale": 1.00, "seal": None},
    "seireitei": {"icon": "❄️", "scale": 1.12, "seal": "memory"},
    "hueco_mundo": {"icon": "🌑", "scale": 1.25, "seal": "silence"},
    "dangai": {"icon": "🌌", "scale": 1.40, "seal": "dawn"},
}
ZONE_IDS = list(ZONES)
SEAL_ZONE = {z["seal"]: zid for zid, z in ZONES.items() if z["seal"]}
SEAL_ICON = {"memory": "🧊", "silence": "🔇", "dawn": "🌅"}
FOE_KINDS = ("frost", "elite", "hidden")   # normal, elite, a gift's hidden enemy


def seal_zones() -> list:
    return [zid for zid, z in ZONES.items() if z["seal"]]


# ---- the Silent King: phases and gates --------------------------------------------------------------------------------------------
# With k seals broken the King cannot be brought below GATES[k] of his HP. 3 seals broken = no gate.
GATES = (0.75, 0.50, 0.25, 0.0)
PHASES = 4


def phase_of(hp: int, max_hp: int) -> int:
    f = max(0, hp) / max(1, max_hp)
    return 1 if f > 0.75 else 2 if f > 0.50 else 3 if f > 0.25 else 4


def gate_hp(max_hp: int, seals_down: int) -> int:
    return int(max_hp * GATES[max(0, min(3, int(seals_down)))])


def boss_gain(hp: int, max_hp: int, seals_down: int, dmg: int) -> int:
    """Damage that actually lands: never below the gate of the seals still standing."""
    return max(0, min(int(dmg), int(hp) - gate_hp(max_hp, seals_down)))


# The King's own frost attacks, one per phase: (chance after a strike, chill stacks given)
FROST_ATTACKS = {1: ("frostbite", 0.30, 1), 2: ("whiteout", 0.40, 2), 3: ("glacial_prison", 0.45, 2), 4: ("last_winter", 0.55, 3)}


def chill_now(stacks: int, at: float, now: float, decay_min: float) -> int:
    """Chill melts one stack every `decay_min` minutes."""
    if stacks <= 0:
        return 0
    return max(0, int(stacks) - int(max(0.0, now - float(at or now)) // (max(0.1, float(decay_min)) * 60)))


def chill_after_attack(cur: int, give: int, cap: int, gear: dict) -> int:
    """Stacks after a frost attack, with gear. Winter Mantle removes one stack from every attack (never below 0)."""
    give = max(0, int(give) - int(gear.get("chill_guard", 0)))
    return min(int(cap), int(cur) + give)


def reiatsu_penalty(chill: int, per: float, gear: dict) -> float:
    """Share of Reiatsu lost to chill (the Frozen Heart halves it). Never more than 75%."""
    p = max(0, int(chill)) * float(per) * (1.0 - float(gear.get("chill_re_cut", 0.0)))
    return max(0.0, min(0.75, p))


def corr_resist(corr: float, k: float) -> float:
    """Multiplier on damage dealt to the King and the seals while the world is corrupted (corr 0..100)."""
    return max(0.3, 1.0 - float(k) * max(0.0, min(100.0, float(corr))) / 100.0)


def warm_mult(live: int, per: float, cap: int) -> float:
    return 1.0 + float(per) * max(0, min(int(live), int(cap)))


def wp_for_damage(dmg: int, pool_hp: int, pool_wp: int) -> int:
    """Winter Points for damage: the whole pool of HP is worth `pool_wp` points."""
    return max(1, int(int(dmg) * int(pool_wp) / max(1, int(pool_hp)))) if dmg > 0 else 0


BOSS_WP_POOL = 12000      # all damage to the King together
SEAL_WP_POOL = 1500       # all damage to one seal together
SEAL_BREAK_WP = 150       # extra for the finishing blow
SUPPORT_WP = 15
GIFT_WP = 12
MISSION_WP = 60
MISSION_ALL_WP = 100
KILL_WP = {"frost": 10, "elite": 30, "hidden": 25}
KILL_SHARDS = {"frost": 3, "elite": 8, "hidden": 15}
HUNT_BONUS_ZONE = 1          # + zone index shards for tougher zones

# ---- corruption and spawning ------------------------------------------------------------------------------------------------------
def enemy_scale(zone: str, corr: float, st: dict, kind: str = "frost") -> float:
    """Strength of an enemy of `zone` when its Corruption is `corr` (0..100)."""
    s = float(st.get("xmas_enemy_k", 0.9)) * ZONES[zone]["scale"] * (1.0 + float(st.get("xmas_corr_scale", 0.5)) * float(corr) / 100.0)
    return s * (1.4 if kind in ("elite", "hidden") else 1.0)


def kill_corr_drop(corr: float, st: dict) -> float:
    """Corruption removed by one kill: pacifying gets harder the more corrupted the zone is."""
    return float(st.get("xmas_corr_kill", 0.25)) / (1.0 + float(corr) / 100.0)


def corr_growth(foes: int, cap: int, minutes: float, st: dict) -> float:
    """Corruption a zone gains in `minutes`: proportional to how crowded it is with living enemies."""
    return float(st.get("xmas_corr_rate", 0.12)) * (max(0, int(foes)) / max(1, int(cap))) * float(minutes)


def world_corruption(zones: dict) -> float:
    vals = [float((zones.get(z) or {}).get("corr", 0.0)) for z in ZONE_IDS]
    return round(sum(vals) / max(1, len(vals)), 3)


def world_mods(corr: float, st: dict) -> dict:
    """Winter Corruption in the ordinary world while the event runs: tougher enemies and slightly better drops."""
    c = max(0.0, min(100.0, float(corr))) / 100.0
    return {"enemy": 1.0 + float(st.get("xmas_world_enemy", 0.20)) * c, "drop": 1.0 + float(st.get("xmas_world_drop", 0.10)) * c, "xp": 1.0, "coin": 1.0}


# ---- gear: four permanent items ---------------------------------------------------------------------------------------------------
def _item(iid, cat, sub, en, fa, d_en, d_fa, rarity, level_req, price, **extra):
    d = {"_id": iid, "item_id": iid, "category": cat, "subtype": sub, "name_en": en, "name_fa": fa, "desc_en": d_en, "desc_fa": d_fa,
         "rarity": rarity, "stats": {}, "effect": None, "slot": None, "level_req": level_req, "base_price": price,
         "sell_price": int(price * 0.4), "tradeable": False, "stack_max": 1, "special": True}
    d.update(extra)
    return d


XM_WEAPON = {
    "_id": "wp_xm_frost", "item_id": "wp_xm_frost", "category": "weapon",
    "name_en": "Silent Frost", "name_fa": "سکوتِ یخ",
    "meaning_en": "The Last Silence", "meaning_fa": "واپسین سکوت",
    "desc_en": "The Silent King's own blade, cut from a night that never ended. Each blow may freeze, weaken or pierce. Against the Silent King itself it hits +8% harder and shrugs off his chill.",
    "desc_fa": "تیغ خودِ پادشاه خاموش، بریده‌شده از شبی که تمام نشد. هر ضربه ممکن است یخ بزند، ضعیف کند یا زره را بشکافد. در برابر خودِ پادشاه خاموش ۸٪ محکم‌تر می‌زند و سرمایش را پس می‌زند.",
    "rarity": "Legendary", "element": "ice", "weapon_type": "melee", "attack": 120, "crit": 0.06, "level_req": 50,
    "skills": [{"id": "freeze", "p": 14}, {"id": "weaken", "p": 20}, {"id": "pierce", "p": 12}], "durability": 240,
    "base_price": 120000, "sell_price": 48000, "tradeable": False, "stack_max": 1, "slot": "weapon", "special": True,
}
XM_CROWN = _item(
    "ac_xm_crown", "accessory", "ring", "King's Crown", "تاجِ پادشاه",
    "A ring of black ice that remembers every king. Blows land 4% softer and every fight opens behind a barrier of 6% HP. The Silent King's frost has a 35% chance to break on it.",
    "حلقه‌ای از یخ سیاه که یاد همه‌ی پادشاهان را در خود دارد. ضربه‌ها ۴٪ ضعیف‌تر فرود می‌آیند و هر نبرد با سپری ۶٪ جان شروع می‌شود. سرمای پادشاه خاموش با شانس ۳۵٪ روی آن می‌شکند.",
    "Mythic", 50, 150000, stats={"stat": "hakuda", "bonus": 52, "stat2": "hoho", "bonus2": 18}, slot="accessory")
XM_HEART = _item(
    "ac_xm_heart", "accessory", "necklace", "Frozen Heart", "قلبِ یخ‌زده",
    "A heart that kept beating inside the ice. Your Reiatsu pool is 12% larger in every fight, and the Silent King's chill steals only half as much Reiatsu from you.",
    "قلبی که درون یخ هم می‌تپید. ذخیره‌ی ریاتسوی تو در هر نبرد ۱۲٪ بزرگ‌تر است و سرمای پادشاه خاموش نصف ریاتسوی کمتری از تو می‌دزدد.",
    "Legendary", 50, 110000, stats={"stat": "reiatsu", "bonus": 40, "stat2": "kido", "bonus2": 16}, slot="accessory")
XM_MANTLE = _item(
    "ar_xm_mantle", "armor", "armor", "Winter Mantle", "ردای زمستان",
    "A mantle woven from the first snow. Passive, Winter's Embrace: frost shards reflect 8% of the damage you take and your wounds close a little every turn. Each of the Silent King's frost attacks gives one stack of chill less.",
    "ردایی بافته‌شده از نخستین برف. توان نهفته‌ی آغوش زمستان: خرده‌های یخ ۸٪ از دمیجی که می‌گیری را بازمی‌گردانند و زخم‌هایت هر نوبت کمی بسته می‌شوند. هر حمله‌ی یخی پادشاه خاموش یک لایه سرمای کمتر می‌دهد.",
    "Legendary", 50, 130000, stats={"def": 56}, slot="armor", perk={"hp": 0.09, "def": 0.07})
XM_SURVIVOR = _item(
    "it_xm_survivor", "cosmetic", "cosmetic", "Winter Survivor", "بازمانده‌ی زمستان",
    "You stood in the black snow and did not fall. Shown beside your name.",
    "در برف سیاه ایستادی و نیفتادی. کنار نامت نمایش داده می‌شود.",
    "Epic", 1, 50000, effect={"type": "cosmetic", "slot": "banner", "icon": "❄️", "fame": 6}, tradeable=False)
XM_DEFIED = _item(
    "it_xm_defied", "cosmetic", "cosmetic", "The One Who Defied Winter", "آن‌که زمستان را به چالش کشید",
    "Nobody gave more to the fight against the Silent King. The snow remembers your name.",
    "هیچ‌کس بیش از تو در نبرد با پادشاه خاموش نداد. برف نام تو را به یاد دارد.",
    "Mythic", 1, 250000, effect={"type": "cosmetic", "slot": "aura", "icon": "👑", "fame": 15}, tradeable=False)
XM_ITEMS = [XM_CROWN, XM_HEART, XM_MANTLE, XM_SURVIVOR, XM_DEFIED]
XM_ITEM_IDS = [x["_id"] for x in XM_ITEMS] + [XM_WEAPON["_id"]]
XM_GEAR_IDS = ("wp_xm_frost", "ac_xm_crown", "ac_xm_heart", "ar_xm_mantle")

# Combat effects, read by service_combat.build_player (so they work in every fight, not only in the event). The keys are the ones
# the engine already uses for artifacts: art_mitigate (engine caps it at 12%), art_open_shield, art_thorns, regen, plus re_pool.
GEAR_COMBAT = {
    "ac_xm_crown": {"art_mitigate": 0.04, "art_open_shield": 0.06},
    "ac_xm_heart": {"re_pool": 0.12},
    "ar_xm_mantle": {"art_thorns": 0.08, "regen": 0.008},
    "wp_xm_frost": {},
}
# Effects against the Silent King's frost and on damage to him
GEAR_BOSS = {
    "wp_xm_frost": {"boss_dmg": 0.08, "chill_guard": 0},
    "ac_xm_crown": {"ward": 0.35},
    "ac_xm_heart": {"chill_re_cut": 0.5},
    "ar_xm_mantle": {"chill_guard": 1},
}


def equipped_ids(ch: dict) -> list:
    return [x for x in (ch.get("weapon_id"), ch.get("armor_id"), ch.get("acc_id"), ch.get("charm_id")) if x in GEAR_COMBAT]


def combat_effects(ch: dict) -> dict:
    out = {}
    for iid in equipped_ids(ch or {}):
        for k, v in GEAR_COMBAT[iid].items():
            out[k] = out.get(k, 0.0) + float(v)
    return out


def boss_effects(ch: dict) -> dict:
    out = {}
    for iid in equipped_ids(ch or {}):
        for k, v in GEAR_BOSS[iid].items():
            out[k] = out.get(k, 0.0) + float(v)
    return out


# ---- rewards ----------------------------------------------------------------------------------------------------------------------
# A reward is {"coins": base coins (x level factor), "shards": n, "items": {item_id: qty}}.
def coin_scale(level: int) -> float:
    return 1.0 + max(1, int(level)) / 40.0


MILESTONES = [   # personal Winter Points -> claimable during the event (and paid automatically at the end if unclaimed)
    (100, {"coins": 2000, "shards": 20}),
    (300, {"shards": 40, "items": {"it_0121": 2}}),
    (700, {"coins": 6000, "shards": 60, "items": {"it_t001": 1}}),
    (1500, {"shards": 100, "items": {"it_0145": 1}}),
    (3000, {"coins": 20000, "shards": 150, "items": {"it_0157": 1}}),
]

SHOP = [   # (item id, Frost Shards, limit per player)
    ("it_0121", 40, 10), ("it_0129", 40, 10), ("it_0145", 110, 5), ("it_t001", 150, 5), ("it_m002", 420, 2),
    ("ar_xm_mantle", 1800, 1), ("ac_xm_heart", 1500, 1), ("ac_xm_crown", 2200, 1),
]

# Boss ranking (by boss points). (first rank, last rank, reward). Items are the permanent event gear.
RANK_REWARDS = [
    (1, 1, {"coins": 100000, "items": {"wp_xm_frost": 1, "ac_xm_crown": 1, "it_m010": 1}}),
    (2, 3, {"coins": 50000, "items": {"wp_xm_frost": 1, "ar_xm_mantle": 1}}),
    (4, 10, {"coins": 25000, "items": {"ac_xm_heart": 1, "it_0157": 1}}),
    (11, 25, {"coins": 12000, "items": {"ar_xm_mantle": 1, "it_0145": 2}}),
    (26, 50, {"coins": 6000, "items": {"it_0145": 1, "it_t001": 1}}),
]
LOSS_RANK_LIMIT = 3          # Eternal Winter: only the top 3 get gear; the rest of the table is not paid

ENDINGS = {
    "miracle": {"icon": "🌅", "boss_dead": True,
                "survivor": {"coins": 8000, "shards": 80, "items": {"it_t001": 1, "it_0145": 1}}, "fighter": {"coins": 4000, "items": {"it_0129": 3}}},
    "kings_return": {"icon": "👑", "boss_dead": True,
                     "survivor": {"coins": 5000, "shards": 50, "items": {"it_0145": 1}}, "fighter": {"coins": 6000, "items": {"it_0157": 1}}},
    "eternal_winter": {"icon": "🥶", "boss_dead": False,
                       "survivor": {"coins": 3000, "shards": 40, "items": {"it_0121": 2}}, "fighter": {}},
}
SECRETS = {   # hidden conditions, never listed in the UI: key -> (member stat, minimum, reward)
    "collector": ("gifts", 8, {"items": {"it_0145": 2}}),
    "sealbreaker": ("seals", 1, {"items": {"it_m002": 1}}),
    "helper": ("sup", 25, {"items": {"it_0157": 1}}),
    "lastlight": ("last_hit", 1, {"items": {"it_m010": 1}}),
    "dawn": ("missions_done", 3, {"coins": 15000, "shards": 60}),
}
SHARD_COIN = 5               # unspent Frost Shards become this many coins each when the event closes (x level factor)


def decide_ending(boss_dead: bool, corruption: float, st: dict) -> str:
    """MIRACLE: the King fell and the world is clean. THE KING'S RETURN: the King fell but the corruption stayed (the truth:
    the winter was the world's own grief). ETERNAL WINTER: the King still stands when the day ends."""
    if not boss_dead:
        return "eternal_winter"
    return "miracle" if float(corruption) <= float(st.get("xmas_miracle_corr", 45)) else "kings_return"


def rank_reward(rank: int, ending: str):
    """Reward of boss-rank `rank` (1-based) or None. Under Eternal Winter only the top LOSS_RANK_LIMIT are paid."""
    if ending == "eternal_winter" and rank > LOSS_RANK_LIMIT:
        return None
    for lo, hi, r in RANK_REWARDS:
        if lo <= rank <= hi:
            return r
    return None


def merge_reward(*rs) -> dict:
    out = {"coins": 0, "shards": 0, "items": {}}
    for r in rs:
        if not r:
            continue
        out["coins"] += int(r.get("coins", 0))
        out["shards"] += int(r.get("shards", 0))
        for k, v in (r.get("items") or {}).items():
            out["items"][k] = out["items"].get(k, 0) + int(v)
    return out


# ---- missions ---------------------------------------------------------------------------------------------------------------------
# kind -> (target, reward). Targets are multiplied by xmas_mission_k. "zone" kinds get a zone when assigned.
MISSIONS = {
    "kill": (10, {"coins": 3000, "shards": 40}),
    "kill_zone": (6, {"coins": 3000, "shards": 45}),
    "elite": (2, {"coins": 4000, "shards": 55, "items": {"it_0121": 1}}),
    "gift": (2, {"coins": 3000, "shards": 45}),
    "seal": (2, {"coins": 5000, "shards": 60, "items": {"it_0129": 1}}),
    "support": (3, {"coins": 3500, "shards": 50}),
    "strike": (5, {"coins": 3500, "shards": 45}),
}
MISSION_COUNT = 3
MISSION_BONUS = {"coins": 8000, "shards": 60, "items": {"it_0145": 1}}   # all three done


def mission_target(kind: str, st: dict) -> int:
    return max(1, int(round(MISSIONS[kind][0] * float(st.get("xmas_mission_k", 1.0)))))


def assign_missions(uid: int, year: int, st: dict) -> list:
    """Three DIFFERENT missions per player, the same ones if asked again (seeded by player and year): no rerolling for easy ones."""
    rng = random.Random(f"{int(year)}:{int(uid)}:xmas")
    kinds = rng.sample(list(MISSIONS), MISSION_COUNT)
    out = []
    for i, k in enumerate(kinds):
        m = {"i": i, "kind": k, "target": mission_target(k, st), "prog": 0, "done": False, "claimed": False, "seen": False}
        if k == "kill_zone":
            m["zone"] = rng.choice(ZONE_IDS)
        out.append(m)
    return out


def mission_hit(m: dict, kind: str, zone: str = None) -> bool:
    """Does an action of `kind` (in `zone`) advance mission m?"""
    if m.get("done"):
        return False
    if m["kind"] != kind:
        return False
    return m["kind"] != "kill_zone" or m.get("zone") == zone


# ---- Forgotten Gifts --------------------------------------------------------------------------------------------------------------
GIFT_TABLE = [   # (outcome, weight)
    ("rare", 33), ("resource", 30), ("material", 20), ("gear", 2), ("hidden", 15),
]
GIFT_RARE = [("it_0121", 40), ("it_0129", 40), ("it_0145", 17), ("it_0157", 3)]
GIFT_MATERIAL = [("it_t001", 30), ("it_0826", 25), ("it_0827", 25), ("it_0828", 20)]
GIFT_GEAR = ("ac_xm_heart", "ar_xm_mantle", "ac_xm_crown")     # never the sword; one per player at most, from gifts
GIFT_RESOURCE_COINS = 1500
GIFT_RESOURCE_SHARDS = (8, 18)
HIDDEN_BONUS = {"shards": 10, "items": {"it_0145": 1}}


def _wchoice(table, rng):
    total = sum(w for _, w in table)
    r = rng.uniform(0, total)
    acc = 0.0
    for v, w in table:
        acc += w
        if r <= acc:
            return v
    return table[-1][0]


def roll_gift(rng=random, own_gear: bool = False) -> dict:
    """What a Forgotten Gift holds. `own_gear` (the player already won gear from a gift) turns the gear outcome into a rare item."""
    out = _wchoice(GIFT_TABLE, rng)
    if out == "gear" and own_gear:
        out = "rare"
    if out == "rare":
        return {"kind": "rare", "item": _wchoice(GIFT_RARE, rng)}
    if out == "material":
        return {"kind": "material", "item": _wchoice(GIFT_MATERIAL, rng)}
    if out == "resource":
        return {"kind": "resource", "shards": rng.randint(*GIFT_RESOURCE_SHARDS)}
    if out == "gear":
        return {"kind": "gear", "item": rng.choice(GIFT_GEAR)}
    return {"kind": "hidden"}


def all_reward_item_ids() -> set:
    ids = set(XM_ITEM_IDS)
    for _, r in MILESTONES:
        ids |= set(r.get("items") or {})
    for iid, _, _ in SHOP:
        ids.add(iid)
    for _, _, r in RANK_REWARDS:
        ids |= set(r.get("items") or {})
    for e in ENDINGS.values():
        for k in ("survivor", "fighter"):
            ids |= set((e.get(k) or {}).get("items") or {})
    for _, _, r in SECRETS.values():
        ids |= set(r.get("items") or {})
    for _, r in MISSIONS.values():
        ids |= set(r.get("items") or {})
    ids |= set(MISSION_BONUS.get("items") or {})
    ids |= {i for i, _ in GIFT_RARE} | {i for i, _ in GIFT_MATERIAL} | set(GIFT_GEAR) | set(HIDDEN_BONUS.get("items") or {})
    return ids
