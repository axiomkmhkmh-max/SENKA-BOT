"""Dec 13 content pack, in one hook file (installed by dec12_patch.install() between part 2 and part 3).

  * THREE new dungeons for the top of the ladder (levels 85, 125 and 215) with all five difficulties: dungeon entries, enemies and
    boss, five key items each, key recipes (so the lite-key pass of dec12c covers them too).
  * TWELVE new dungeon-special items (every full clear can drop one, by difficulty): buffs, a Konpaku charm, XP, bond and a Mythic seal.
  * TWO new world events with their war texts, so they can come up like every other event.

Each part is installed on its own: if one cannot be added, the others still are. Data first, hooks last, so the pure parts are easy to test.
Everything is added at start-up in memory, the same way the older packs are (nothing renumbers an older id).
"""
import logging

log = logging.getLogger("senka.dec13")

DIFFS = ["normal", "hard", "nightmare", "abyss", "legendary"]
DIFF_FA = {"normal": "عادی", "hard": "سخت", "nightmare": "کابوس", "abyss": "ورطه", "legendary": "افسانه‌ای"}

# id: (fa, en, level, stages, boss (fa, en), enemies [(fa, en)], key price multiplier)
DUNGEONS13 = {
    "twilight_shrine": ("پرستشگاه غروب", "Twilight Shrine", 85, 8,
                        ("راهبه‌ی غروبِ بی‌پایان", "The Nun of Endless Dusk"),
                        [("نگهبان محراب", "Altar Warden"), ("شمع‌دار روحی", "Spirit Candlebearer"), ("سایه‌ی نذر", "Votive Shade")], 14),
    "frozen_seireitei": ("سیرایتیِ یخ‌زده", "Frozen Seireitei", 125, 9,
                         ("فرمانده‌ی یخ‌زده‌ی گوتی", "The Frostbound Commander"),
                         [("کاپیتان منجمد", "Frozen Captain"), ("باد سفید", "White Gale"), ("غول یخ‌پوش", "Rimed Colossus")], 20),
    "ashen_throne": ("تخت خاکستر", "Throne of Ash", 215, 10,
                     ("پادشاه خاکسترنشین", "The Ash-Throned King"),
                     [("شوالیه‌ی خاکستر", "Cinder Knight"), ("مرده‌ی تاجدار", "Crowned Dead"), ("نگهبان تاج", "Crown Warden")], 34),
}

# (n, difficulty, rarity, en, fa, desc en, desc fa, effect, price)
SPECIAL13 = [
    (101, "normal", "Uncommon", "Zanpakutō Whetstone", "سنگ تیغ‌زنی", "A whetstone for a spirit blade. Your strikes hit harder for 45 minutes.",
     "سنگی برای تیز کردن تیغ روحی. ۴۵ دقیقه ضربه‌هایت سنگین‌تر می‌زنند.", {"type": "buff", "stat": "dmg", "pct": 0.10, "minutes": 45}, 600),
    (102, "normal", "Uncommon", "Gigai Charm", "طلسم گیگای", "A charm sewn into an artificial body. One extra Konpaku life in duels for 75 minutes.",
     "طلسمی دوخته‌شده در بدن مصنوعی. ۷۵ دقیقه در دوئل یک جان کونپاکوی اضافه داری.", {"type": "konpaku", "minutes": 75}, 700),
    (103, "hard", "Rare", "Captain's Haori Thread", "نخ هائوری کاپیتان", "A thread from a captain's haori. You take less damage for 60 minutes.",
     "نخی از هائوری یک کاپیتان. ۶۰ دقیقه آسیب کمتری می‌بینی.", {"type": "buff", "stat": "def", "pct": 0.12, "minutes": 60}, 2200),
    (104, "hard", "Rare", "Kidō Corps Seal", "مهر سپاه کیدو", "The seal of the Kidō Corps. Your critical chance is higher for 60 minutes.",
     "مهر سپاه کیدو. ۶۰ دقیقه شانس کریتیکالت بیشتر است.", {"type": "buff", "stat": "crit", "pct": 0.09, "minutes": 60}, 2400),
    (105, "nightmare", "Epic", "Visored Mask Core", "هسته‌ی ماسک ویزورد", "The core of a Visored mask. Your strikes hit much harder for 75 minutes.",
     "هسته‌ی ماسک یک ویزورد. ۷۵ دقیقه ضربه‌هایت بسیار سنگین‌تر می‌زنند.", {"type": "buff", "stat": "dmg", "pct": 0.14, "minutes": 75}, 7000),
    (106, "nightmare", "Epic", "Reiatsu Codex", "کدکس ریاتسو", "A codex of battle records. A large amount of instant XP.",
     "کدکسی از سوابق نبرد. مقدار زیادی تجربه‌ی فوری.", {"type": "xp", "amount": 1400}, 6500),
    (107, "abyss", "Legendary", "Quincy Silver Tube", "لوله‌ی نقره‌ی کوئینسی", "Silver tube of a Quincy. Your critical chance is much higher for 90 minutes.",
     "لوله‌ی نقره‌ای یک کوئینسی. ۹۰ دقیقه شانس کریتیکالت خیلی بیشتر است.", {"type": "buff", "stat": "crit", "pct": 0.13, "minutes": 90}, 24000),
    (108, "abyss", "Legendary", "Tear of the Soul King", "اشک شاه ارواح", "A tear that fell from the throne. It grows your Zanpakutō's bond a lot.",
     "اشکی که از تخت چکید. پیوند زانپاکتوی تو را خیلی رشد می‌دهد.", {"type": "bond", "amount": 90}, 27000),
    (109, "abyss", "Legendary", "Dangai Precipice Shard", "تکه‌ی پرتگاه دانگای", "A shard of the Precipice World. You take far less damage for 90 minutes.",
     "تکه‌ای از جهان پرتگاه. ۹۰ دقیقه آسیب خیلی کمتری می‌بینی.", {"type": "buff", "stat": "def", "pct": 0.15, "minutes": 90}, 26000),
    (110, "legendary", "Legendary", "Royal Guard Sigil", "نشان نگهبان سلطنتی", "The sigil of the Royal Guard. Your strikes hit far harder for 90 minutes.",
     "نشان نگهبانان سلطنتی. ۹۰ دقیقه ضربه‌هایت بسیار سنگین‌تر می‌زنند.", {"type": "buff", "stat": "dmg", "pct": 0.18, "minutes": 90}, 34000),
    (111, "legendary", "Legendary", "Hōgyoku Echo", "پژواک هوگیوکو", "An echo of the orb that bends wishes. A huge amount of instant XP.",
     "پژواکی از گوی خواسته‌ها. مقدار بسیار زیادی تجربه‌ی فوری.", {"type": "xp", "amount": 4000}, 36000),
    (112, "legendary", "Mythic", "Founder's Seal", "مهر بنیان‌گذار", "The seal of the one who wrote the law. Your strikes hit at their very hardest for 2 hours.",
     "مهر کسی که قانون را نوشت. دو ساعت ضربه‌هایت با تمام قدرت می‌زنند.", {"type": "buff", "stat": "dmg", "pct": 0.20, "minutes": 120}, 60000),
]

# kind -> icon, points, (enemy, drop, xp, coin) multipliers, (threat, stability) on win / on loss, war sides, story, names, descriptions
EVENTS13 = {
    "ash_coronation": {"icon": "👑", "pts": {"dungeon_clear": 5, "boss_hit": 3, "key": 2}, "mods": (1.35, 1.60, 1.20, 1.0), "win": (-14.0, 10.0), "lose": (12.0, -10.0),
                       "war": ("aizen", "gotei", ("quincy", "hollow"), ("shinigami", "visored")),
                       "story": ("خاکستر یک تاج تازه ساخته؛ هر دانجن که پاک شود، یک گام از تخت دورش می‌کند.",
                                 "Ash has forged a new crown; every dungeon cleared pushes it a step from the throne."),
                       "name": ("تاج‌گذاری خاکستر", "Coronation of Ash"),
                       "desc": ("دانجن‌ها را پاک کنید و باس‌ها را بزنید؛ دراپ‌ها بیشتر است.", "Clear dungeons and hit the bosses; drops are richer.")},
    "frost_march": {"icon": "❄️", "pts": {"elite_win": 3, "explore": 2, "pve_win": 1, "dungeon_clear": 3}, "mods": (1.25, 1.40, 1.35, 1.15), "win": (-10.0, 8.0), "lose": (8.0, -8.0),
                    "war": ("aizen", "gotei", ("hollow", "arrancar"), ("shinigami", "visored")),
                    "story": ("سرمایی که از سیرایتیِ یخ‌زده می‌آید، پیش‌روی می‌کند.", "A cold from the frozen Seireitei is on the march."),
                    "name": ("یورش یخ", "The Frost March"),
                    "desc": ("نخبه‌ها را بزنید و کاوش کنید؛ تجربه و سکه بیشتر است.", "Beat elites and explore; XP and coins pay more.")},
}


def key_item(dungeon_id: str, fa: str, en: str, diff_idx: int, price_of, rarities) -> dict:
    """One key item, shaped like the generated ones in data_items._build()."""
    df = DIFFS[diff_idx]
    rar = rarities[min(5, 1 + diff_idx % 5)]
    iid = f"it_k13_{dungeon_id}_{diff_idx}"
    base = int(price_of[rar] * 2.0 / 6 * (1 + (diff_idx % 7) / 10))
    return {"_id": iid, "item_id": iid, "category": "key", "subtype": "key", "name_en": f"{en} Key ({df})", "name_fa": f"کلید {fa} ({DIFF_FA[df]})",
            "desc_en": f"Opens {en} on {df} difficulty.", "desc_fa": f"ورود به {fa} در سختی {DIFF_FA[df]}.", "rarity": rar, "stats": {},
            "effect": {"type": "key", "dungeon": dungeon_id, "diff": df}, "slot": None, "level_req": 1, "base_price": max(5, base),
            "sell_price": max(2, int(base * 0.4)), "tradeable": False, "stack_max": 99}


def key_recipes(dungeon_id: str, index: int, key_ids: dict, cost_k: int) -> list:
    """The four key recipes (hard .. legendary), the same formula as data_crafting.build_recipes."""
    out = []
    for idx in range(1, 5):
        out.append({"id": f"key_{dungeon_id}_{idx}", "type": "key", "out": key_ids[idx], "dungeon": dungeon_id, "diff": DIFFS[idx],
                    "coins": 300 * idx * cost_k, "in": [{"g": "hard", "n": 3 * idx, "t": 0}, {"g": "any", "n": 2 * idx, "t": idx}]})
    return out


def special_item(n, diff, rar, en, fa, d_en, d_fa, eff, price) -> dict:
    iid = f"it_d{n:03d}"
    return {"_id": iid, "item_id": iid, "category": "dungeon", "subtype": "dungeon", "name_en": en, "name_fa": fa, "desc_en": d_en, "desc_fa": d_fa,
            "rarity": rar, "stats": {}, "effect": eff, "slot": None, "level_req": 1, "base_price": price, "sell_price": int(price * 0.4),
            "tradeable": rar != "Mythic", "stack_max": 99}


# ---------------------------------------------------------------------- hooks
def _install_dungeons():
    import data_crafting as C
    import data_items as I
    import data_races as R
    import service_crafting as SCR
    from data_weapons import PRICE, RARITIES

    new_recipes = []
    for d, (fa, en, lvl, stages, boss, foes, k) in DUNGEONS13.items():
        if d in R.DUNGEONS:
            continue
        R.DUNGEONS[d] = {"fa": fa, "en": en, "level": lvl, "stages": stages}
        R.DUNGEON_ENEMIES[d] = {"race": None, "boss": boss, "enemies": foes}
        for lst in {id(I.DUNGEON_IDS): I.DUNGEON_IDS, id(C.DUNGEON_IDS): C.DUNGEON_IDS}.values():
            if d not in lst:
                lst.append(d)
        C._KEY_COST_K[d] = k
        key_ids = {}
        for i in range(5):
            it = key_item(d, fa, en, i, PRICE, RARITIES)
            I.ALL[it["_id"]] = it
            I.ITEMS.append(it)
            key_ids[i] = it["_id"]
        new_recipes += key_recipes(d, C.DUNGEON_IDS.index(d), key_ids, k)
    SCR.RECIPES.extend(new_recipes)
    SCR.RECIPE_BY_ID.update({r["id"]: r for r in new_recipes})


def _install_items():
    import data_items as I
    for row in SPECIAL13:
        it = special_item(*row)
        if it["_id"] in I.ALL:
            continue
        I.ITEMS.append(it)
        I.ALL[it["_id"]] = it
        I.DG_SPECIAL[row[1]].append(it["_id"])


def _install_events():
    import data_war as WR
    import data_world as W
    for k, e in EVENTS13.items():
        if k in W.EVENTS:
            continue
        W.EVENTS[k] = {"icon": e["icon"], "pts": dict(e["pts"]), "locs": None, "mods": dict(zip(("enemy", "drop", "xp", "coin"), e["mods"])),
                       "mod_locs": W.HOLLOW_LOCS, "core": 1.5, "win": dict(zip(("threat", "stability"), e["win"])),
                       "lose": dict(zip(("threat", "stability"), e["lose"]))}
        if k not in W.EVENT_KINDS:
            W.EVENT_KINDS.append(k)
        WR.WARS[k] = e["war"]
        WR.WAR_STORY[k] = e["story"]
        try:
            import admin_fa
            admin_fa.EVENT_FA[k] = e["name"][0]
        except Exception:
            pass
        for modname, attr, idx_name, idx_desc in (("locale_extras", "FA", 0, 0), ("locale_extras", "EN", 1, 1), ("locale_fa", "FA", 0, 0), ("locale_en", "EN", 1, 1)):
            try:
                mod = __import__(modname)
                d = getattr(mod, attr)
                d[f"ev_{k}_name"], d[f"ev_{k}_desc"] = e["name"][idx_name], e["desc"][idx_desc]
            except Exception:
                pass


def install() -> bool:
    ok = True
    for name, fn in (("dungeons", _install_dungeons), ("special items", _install_items), ("events", _install_events)):
        try:
            fn()
            log.info("dec13: %s installed", name)
        except Exception:
            ok = False
            log.exception("dec13: %s failed; the rest still installs", name)
    return ok
