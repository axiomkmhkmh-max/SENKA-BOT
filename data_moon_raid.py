"""Moon Raid (رید ماه شکسته): a party-only raid against one colossal boss. Pure data and rules, no I/O.

Difference from the Abyss raid: nobody can beat it alone. One fighter's damage counts only up to CAP_SHARE of the boss's HP, so even a
player who hits for billions needs at least 1 / CAP_SHARE = 10 fighters. The boss itself hits back lightly (a Moon Pulse that drains one stored
strike charge now and then), so the fight is about numbers, timing and teamwork, not about surviving.

How it plays
  * A player at level MIN_LEVEL opens the raid (one opening a day); up to MAX_PARTY fighters join. It lasts HOURS hours.
  * Three buttons, each with its own charges: Strike (a charge every 10 minutes, 6 stored), Special (a bigger blow, a charge an hour,
    3 stored) and Rally (a charge every 2 hours, 2 stored): a Rally lifts EVERY fighter's damage for 30 minutes, up to 8 rallies at once.
  * Phases: below 66% HP the Lunar Veil (strikes weaker, specials stronger), below 33% the Eclipse (strikes much weaker, specials much stronger).
  * When it falls everyone who took part is paid by damage share: Moon Coins (the raid's own currency: see the shop), coins, XP, and chances
    at Mythic items. The top damage dealer, the final blow and everyone with a real share also earn Mythic titles.
"""
import random

# ---- the boss --------------------------------------------------------------------------------------------------------------------
RAID = {"icon": "🌕", "fa": "ماه شکسته: فرمانروای لاس نوچس", "en": "Shattered Moon: Sovereign of Las Noches",
        "hp": 3_000_000_000, "min_level": 200,
        "line_fa": "ماهِ لاس نوچس شکست و از دلش فرمانروایی بیرون آمد که هیچ تنی نمی‌تواند تنها در برابرش بایستد.",
        "line_en": "The moon of Las Noches shattered and a sovereign crawled out of it, one no single body can stand against."}
HOURS = 72
MAX_PARTY = 30
DAILY_OPENINGS = 1
CAP_SHARE = 0.10          # one fighter's damage counts up to this share of the boss's max HP

STRIKE = {"sec": 600, "cap": 6}
SPECIAL = {"sec": 3600, "cap": 3}
RALLY = {"sec": 7200, "cap": 2}
RALLY_MINUTES = 30
RALLY_PER = 0.04          # each live Rally adds this to everyone's damage
RALLY_MAX = 8             # at most this many live at once (+32%)
SPECIAL_K = 3.0           # a Special is this many times a Strike
RETALIATE = 0.18          # chance that a Strike draws a Moon Pulse, which drains one stored Strike charge (no damage to the fighter)

KINDS = {"hit": STRIKE, "spc": SPECIAL, "rly": RALLY}
FIELD = {"hit": ("t", "c"), "spc": ("st", "sc"), "rly": ("rt", "rc")}   # member fields per kind: (timestamp, stored charges)


def phase(frac: float) -> int:
    return 1 if frac > 0.66 else (2 if frac > 0.33 else 3)


PHASE_MULT = {1: (1.0, 1.0), 2: (0.90, 1.10), 3: (0.80, 1.25)}   # (strike, special)
PHASE_NOTE = {
    2: ("🌘 پرده‌ی ماه: ضربه ۱۰٪ کمتر، ویژه ۱۰٪ بیشتر.", "🌘 Lunar Veil: strikes 10% weaker, specials 10% stronger."),
    3: ("🌑 گرفتگی: ضربه ۲۰٪ کمتر، ویژه ۲۵٪ بیشتر!", "🌑 Eclipse: strikes 20% weaker, specials 25% stronger!"),
}


def cap_for(max_hp: int, share: float = CAP_SHARE) -> int:
    return max(1, int(int(max_hp) * float(share)))


def min_party(share: float = CAP_SHARE) -> int:
    """The fewest fighters that can possibly kill it, whatever their power."""
    import math
    return int(math.ceil(1.0 / float(share) - 1e-9)) if share > 0 else 10 ** 9


def rally_mult(live: int) -> float:
    return 1.0 + RALLY_PER * max(0, min(int(live), RALLY_MAX))


def hit_damage(power: int, k: float, stance: float, frac: float, live_rallies: int, kind: str, rng=random) -> int:
    pm = PHASE_MULT[phase(frac)][0 if kind == "hit" else 1]
    base = power * k * stance * pm * rally_mult(live_rallies) * rng.uniform(0.85, 1.15)
    return max(1, int(base * (SPECIAL_K if kind == "spc" else 1.0)))


# ---- charges: the same idea as the Abyss raid, with a config per kind -----------------------------------------------------------
def charges(member: dict, now: float, kind: str) -> tuple:
    """(stored charges now, seconds until the next one)."""
    cfg = KINDS[kind]
    tk, ck = FIELD[kind]
    last = float(member.get(tk) or now)
    have = member.get(ck)
    have = cfg["cap"] if have is None else int(have)
    if have >= cfg["cap"]:
        return cfg["cap"], 0
    gained = int((now - last) // cfg["sec"])
    have = min(cfg["cap"], have + gained)
    if have >= cfg["cap"]:
        return cfg["cap"], 0
    return have, int(cfg["sec"] - ((now - last) - gained * cfg["sec"]))


def after_use(member: dict, now: float, kind: str, extra: int = 0) -> dict:
    """Member fields after spending one charge (the timer keeps its leftover). `extra` more charges are lost (Moon Pulse), never below 0."""
    cfg = KINDS[kind]
    tk, ck = FIELD[kind]
    have, _ = charges(member, now, kind)
    full_before = have >= cfg["cap"]
    last = float(member.get(tk) or now)
    gained = int((now - last) // cfg["sec"]) if not full_before else 0
    new_t = now if full_before else last + gained * cfg["sec"]
    return {tk: new_t, ck: max(0, have - 1 - max(0, int(extra)))}


def new_member(now: float) -> dict:
    return {"t": now, "c": STRIKE["cap"], "st": now, "sc": SPECIAL["cap"], "rt": now, "rc": RALLY["cap"]}


# ---- who is paid and how much -------------------------------------------------------------------------------------------------
def paid_weight(share: float) -> float:
    """0 for nobody who struck; 0.4 for a token share; 1.0 from a tenth of the boss's HP up (the cap)."""
    if share <= 0:
        return 0.0
    return min(1.0, 0.4 + share * 6.0)


COINS_BASE = 150          # Moon Coins for a full-weight fighter
COINS_TOP = (100, 60, 40)  # extra Moon Coins for the top three
COIN_BASE = (8000, 120)   # coins: base + per level, times weight
XP_LEVELS = 1.5           # XP: this many levels' worth, times weight


def reward(level: int, xp_next: int, weight: float, rank: int) -> tuple:
    """(xp, coins, moon_coins). rank is the 0-based place by damage."""
    xp = int(XP_LEVELS * xp_next * weight)
    coins = int((COIN_BASE[0] + COIN_BASE[1] * max(1, level)) * weight)
    mc = int(COINS_BASE * weight) + (COINS_TOP[rank] if 0 <= rank < len(COINS_TOP) else 0)
    return xp, coins, mc


# ---- Mythic items ---------------------------------------------------------------------------------------------------------------
def _m(iid, cat, en, fa, d_en, d_fa, level_req, price, eff, stack=99, **extra):
    d = {"_id": iid, "item_id": iid, "category": cat, "subtype": cat, "name_en": en, "name_fa": fa, "desc_en": d_en, "desc_fa": d_fa,
         "rarity": "Mythic", "stats": {}, "effect": eff, "slot": None, "level_req": level_req, "base_price": price,
         "sell_price": int(price * 0.4), "tradeable": False, "stack_max": stack, "special": True}
    d.update(extra)
    return d


PET_NAME = ("Moon Sovereign Cub", "توله‌ی فرمانروای ماه")   # appended to PETS (service_economy); never hatches from a random egg
PET_ROLE = ("dmg", 0.016)                                     # a stronger damage companion than the common ones (0.010)

MOON_ITEMS = [
    _m("it_mn01", "relic", "Crescent Shard of the Shattered Moon", "تکه‌ی هلال ماه شکسته",
       "A sliver of the moon that broke over Las Noches. An old power that answers when attuned: a great boost to damage. Needs level 350.",
       "تکه‌ای از ماهی که بر لاس نوچس شکست. قدرتی کهن که با هم‌سازی بیدار می‌شود: افزایش بزرگ آسیب. لول ۳۵۰ لازم است.",
       350, 400000, {"type": "relic", "kind": "dmg", "loc": None, "v": 0.15}),
    _m("it_mn02", "relic", "Lunar Eye of the Sovereign", "چشم ماهتابی فرمانروا",
       "It sees what the dark hides. Attuned, rare things find you far more often. Needs level 250.",
       "هر آنچه تاریکی پنهان کرده را می‌بیند. هم‌سازی‌اش یافتن چیزهای کمیاب را بسیار بیشتر می‌کند. لول ۲۵۰ لازم است.",
       250, 300000, {"type": "relic", "kind": "drop", "loc": None, "v": 0.20}),
    _m("it_mn03", "relic", "Hollow Heart of Las Noches", "قلب تهی لاس نوچس",
       "A heart that never stopped beating in the sand. Attuned, blows barely reach you: a great boost to defence. Needs level 300.",
       "قلبی که در شن هرگز از تپیدن نایستاد. هم‌سازی‌اش ضربه‌ها را به‌سختی به تو می‌رساند: افزایش بزرگ دفاع. لول ۳۰۰ لازم است.",
       300, 350000, {"type": "relic", "kind": "def", "loc": None, "v": 0.14}),
    _m("it_mn04", "egg", "Egg of the Moon Sovereign", "تخم فرمانروای ماه",
       "A pale egg that hums at night. Hatches the Moon Sovereign Cub: a companion of the highest grade (★9) that hits harder than any ordinary one.",
       "تخمی رنگ‌پریده که شب‌ها زمزمه می‌کند. توله‌ی فرمانروای ماه را بیرون می‌آورد: همراهی در بالاترین درجه (★۹) که از هر همراه عادی قوی‌تر می‌زند.",
       1, 500000, {"type": "pet", "tier": 8, "sp_key": "moon"}),
    _m("it_mn05", "cosmetic", "Halo of the Shattered Moon", "هاله‌ی ماه شکسته",
       "A broken halo that still shines. It glows beside your name for the whole world to see.",
       "هاله‌ای شکسته که هنوز می‌درخشد؛ کنار نامت می‌درخشد تا همه‌ی جهان ببیند.",
       1, 250000, {"type": "cosmetic", "slot": "aura", "icon": "🌕", "fame": 12}, stack=1),
    _m("it_mn06", "charm", "Moonlit Resolve Charm", "طلسم عزم مهتاب",
       "A silver thread from the Sovereign's mane. Your strikes hit far harder for 180 minutes.",
       "رشته‌ای نقره‌ای از یال فرمانروا. ۱۸۰ دقیقه ضربه‌هایت خیلی سنگین‌تر می‌زنند.",
       1, 90000, {"type": "buff", "stat": "dmg", "pct": 0.22, "minutes": 180}),
    _m("it_mn07", "charm", "Eclipse Edge Charm", "طلسم لبه‌ی گرفتگی",
       "Cut in the dark of the Eclipse. Critical chance is far higher for 180 minutes.",
       "بریده‌شده در تاریکی گرفتگی. ۱۸۰ دقیقه شانس کریتیکال خیلی بیشتر است.",
       1, 90000, {"type": "buff", "stat": "crit", "pct": 0.16, "minutes": 180}),
]
# the mythic weapon (a full weapon item: it is equipped like any weapon; it is not one of the retired old blades)
MOON_WEAPON = {
    "_id": "wp_moon", "item_id": "wp_moon", "category": "weapon",
    "name_en": "Tsukikage, Fang of the Shattered Moon", "name_fa": "تسوکی‌کاگه، نیش ماه شکسته",
    "meaning_en": "Moon Shadow", "meaning_fa": "سایه‌ی ماه",
    "desc_en": "Forged from the moon's own splinter. The strongest weapon a raid can give.",
    "desc_fa": "ساخته‌شده از تکه‌ی خودِ ماه. قوی‌ترین سلاحی که یک رید می‌دهد.",
    "rarity": "Mythic", "element": "shadow", "weapon_type": "hybrid", "attack": 270, "crit": 0.07, "level_req": 200,
    "skills": [{"id": "execute", "p": 22}, {"id": "lifesteal", "p": 12}], "durability": 240, "base_price": 800000, "sell_price": 320000,
    "tradeable": False, "stack_max": 1, "slot": "weapon", "special": True,
}
MOON_ITEM_IDS = [x["_id"] for x in MOON_ITEMS] + [MOON_WEAPON["_id"]]
EGG_IDS = {"it_mn04": "moon"}    # egg item -> the species key it hatches (see SPECIES)
# drop chances per kill for a fighter with a real share (the top damage dealer gets x3); every item is also sold in the shop
DROPS = {"it_mn01": 0.03, "it_mn02": 0.03, "it_mn03": 0.03, "it_mn04": 0.04, "it_mn05": 0.03, "wp_moon": 0.015}
TOP_DROP_K = 3.0

# ---- Mythic titles: one equipped at a time; each gives a small permanent bonus --------------------------------------------------
TITLES = {
    "moonbreaker": {"fa": "ماه‌شکن", "en": "Moonbreaker", "icon": "🌕", "bonus": {"dmg": 0.03, "xp": 0.02},
                    "d_fa": "برای هر کس که در شکستن غول ماه سهمی واقعی داشت (۵٪ از جان غول).",
                    "d_en": "For everyone who had a real share in breaking the Moon Sovereign (5% of its HP)."},
    "sovereign_bane": {"fa": "بلای فرمانروا", "en": "Sovereign's Bane", "icon": "👑", "bonus": {"dmg": 0.05, "crit": 0.02},
                       "d_fa": "برای بیشترین آسیب‌زننده‌ی یک غول ماه.", "d_en": "For the top damage dealer of a Moon Sovereign kill."},
    "last_light": {"fa": "آخرین نور", "en": "Last Light", "icon": "✨", "bonus": {"drop": 0.05, "coin": 0.03},
                   "d_fa": "برای کسی که ضربه‌ی آخر را به غول ماه زد.", "d_en": "For the one who struck the final blow."},
}
TITLE_MIN_SHARE = 0.05


def titles_for(share: float, rank: int, killer: bool) -> list:
    out = []
    if share >= TITLE_MIN_SHARE:
        out.append("moonbreaker")
    if rank == 0:
        out.append("sovereign_bane")
    if killer:
        out.append("last_light")
    return out


def title_bonus(ch: dict) -> dict:
    t = TITLES.get((ch or {}).get("moon_title") or "")
    if not t or (ch.get("moon_title") not in (ch.get("moon_titles") or [])):
        return {}
    return dict(t["bonus"])


# ---- the shop (Moon Coins) -----------------------------------------------------------------------------------------------------
# (item id, price in Moon Coins, weekly limit per fighter or 0 for none). Every item is bound to its buyer.
def _legendary_weapons() -> list:
    from data_weapons import WEAPONS
    ids = [w["_id"] for w in WEAPONS if w["rarity"] == "Legendary"]
    return [ids[0], ids[len(ids) // 2], ids[-1]] if len(ids) >= 3 else ids[:3]


def shop_list() -> list:
    out = [
        ("it_mn06", 120, 3), ("it_mn07", 120, 3),                     # the new Moon charms
        ("it_m001", 150, 5), ("it_m002", 150, 5),                     # full HP / full reiatsu
        ("it_m004", 260, 3), ("it_m005", 260, 3),                     # old Mythic charms
        ("it_m010", 300, 3),                                          # Hōgyoku Reishi Crystal
        ("it_m009", 600, 1), ("it_mn05", 700, 1),                     # auras
        ("it_m003", 900, 1),                                          # Tessai's grimoire: a Hadō up to 99
        ("it_m007", 1000, 1), ("it_m008", 1000, 1),                   # old Mythic relics
        ("it_m006", 1200, 1), ("it_mn04", 1800, 1),                   # companion eggs (★8, and the exclusive ★9)
        ("it_mn02", 1300, 1), ("it_mn03", 1500, 1), ("it_mn01", 2000, 1),   # the Moon relics
        ("wp_moon", 3000, 1),                                         # the Mythic weapon
    ]
    out += [(wid, 700, 1) for wid in _legendary_weapons()]            # three Legendary weapons
    return out


def shop_price(item_id: str):
    for iid, price, lim in shop_list():
        if iid == item_id:
            return price, lim
    return None
