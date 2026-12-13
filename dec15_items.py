"""Dec 15 items: 172 new tradeable items built with the dec14 builders (pure data).

Every item carries p7=True so the fixed final-stage drops of existing dungeons never shift (see data_dungeon_drops).
"""
from dec14_items import LEVEL, PRICE, STAT_FA, _item, make_accessory, make_book, make_charm, make_cosmetic, make_potion, make_relic

R5 = ["Common", "Uncommon", "Rare", "Epic", "Legendary"]
TIER_EN = ["Faded", "Clear", "Bright", "Royal", "Primordial"]
TIER_FA = ["کم‌رنگ", "زلال", "درخشان", "شاهانه", "ازلی"]

# stat, en, fa, values per tier
POTIONS = [
    ("hp", "Mending Draught", "شهد ترمیم", [12, 18, 25, 32, 40]),
    ("reiatsu", "Reiatsu Spring", "آب چشمه‌ی ریاتسو", [12, 18, 25, 32, 40]),
    ("dmg", "Tiger Extract", "عصاره‌ی ببر", [.06, .08, .10, .13, .18]),
    ("def", "Tortoise Brew", "دم‌نوش لاک‌پشت", [.06, .08, .10, .14, .18]),
    ("crit", "Falcon Tincture", "تنتور شاهین", [.02, .03, .05, .07, .09]),
    ("xp", "Sage Infusion", "جوشانده‌ی فرزانه", [.10, .12, .15, .20, .28]),
    ("drop", "Magpie Syrup", "شربت زاغچه", [.08, .10, .12, .16, .22]),
]
CHARMS = [("dmg", "Fang Omamori", "حرز نیش", [.06, .09, .11, .15, .20]),
          ("def", "Shell Omamori", "حرز صدف", [.06, .09, .11, .15, .20]),
          ("crit", "Needle Omamori", "حرز سوزن", [.02, .04, .06, .08, .10]),
          ("xp", "Owl Omamori", "حرز جغد", [.10, .14, .18, .22, .30]),
          ("drop", "Fox Omamori", "حرز روباه", [.08, .11, .13, .17, .22])]
BOOK_TITLES = [("Swordsmanship Scroll", "طومار شمشیرزنی"), ("Kidō Chant Codex", "دفتر وردهای کیدو"),
               ("Hollow Bestiary", "جانورنامه‌ی هالو"), ("Soul Society Chronicle", "تاریخ‌نامه‌ی سول‌سوسایتی")]
BOOK_XP = [240, 560, 1200, 2700, 6000]
RELIC_R = ["Common", "Rare", "Epic", "Legendary"]
RELIC_T = [("Cracked", "ترک‌خورده"), ("Polished", "صیقلی"), ("Gilded", "زرین"), ("Sovereign", "سلطنتی")]
RELICS = [("dmg", "War Drum", "طبل جنگ", [.01, .02, .03, .045]), ("def", "Stone Lantern", "فانوس سنگی", [.01, .022, .032, .045]),
          ("crit", "Hawk Talisman", "تندیس باز", [.005, .009, .013, .02]), ("xp", "Inkstone", "سنگ مرکب", [.03, .06, .08, .11]),
          ("drop", "Lucky Gourd", "کدوی اقبال", [.03, .06, .09, .12]), ("hunt", "Tracker's Horn", "بوق ردیاب", [.03, .06, .08, .11]),
          ("regen", "Healing Censer", "بخوردان شفا", [.002, .004, .006, .008]), ("coin", "Merchant Abacus", "چرتکه‌ی تاجر", [.04, .07, .09, .12])]

# ring / necklace names, weakest first: 8 Uncommon, 12 Rare, 14 Epic, 14 Legendary
ACC = """Reed Ring,انگشتر نی;Pebble Necklace,گردنبند سنگ‌ریزه;Copper Ring,انگشتر مسی;Feather Necklace,گردنبند پر;Iron Ring,انگشتر آهنی;Shell Necklace,گردنبند صدف;Bone Ring,انگشتر استخوانی;Cord Necklace,گردنبند بند چرمی
Moonstone Ring,انگشتر سنگ ماه;Wolf Fang Necklace,گردنبند دندان گرگ;Jade Ring,انگشتر یشم;Amber Necklace,گردنبند کهربا;Garnet Ring,انگشتر لعل;Coral Necklace,گردنبند مرجان;Onyx Ring,انگشتر عقیق سیاه;Crane Necklace,گردنبند درنا;Willow Ring,انگشتر بید;Koi Necklace,گردنبند ماهی کوی;Plum Ring,انگشتر آلو;Lotus Necklace,گردنبند نیلوفر
Thunder Ring,انگشتر تندر;Raven Necklace,گردنبند کلاغ;Comet Ring,انگشتر دنباله‌دار;Serpent Necklace,گردنبند مار;Blaze Ring,انگشتر اخگر;Glacier Necklace,گردنبند یخچال;Tempest Ring,انگشتر توفان;Eclipse Necklace,گردنبند کسوف;Tiger Ring,انگشتر ببر;Phantom Necklace,گردنبند شبح;Meteor Ring,انگشتر شهاب;Mirage Necklace,گردنبند سراب;Obsidian Ring,انگشتر ابسیدین;Aurora Necklace,گردنبند شفق
Phoenix Ring,انگشتر ققنوس;Dragon Necklace,گردنبند اژدها;Titan Ring,انگشتر غول;Zenith Necklace,گردنبند اوج;Oblivion Ring,انگشتر نیستی;Genesis Necklace,گردنبند آفرینش;Monarch Ring,انگشتر فرمانروا;Seraph Necklace,گردنبند فرشته‌ی روح;Abyssal Ring,انگشتر ژرفنا;Celestial Necklace,گردنبند آسمانی;Eternity Ring,انگشتر جاودانگی;Cosmos Necklace,گردنبند کیهان;Origin Ring,انگشتر سرآغاز;Infinity Necklace,گردنبند بی‌کران"""

COSMETICS = [("Common", "Falling Leaves Trail", "رد برگ‌ریزان", "trail", "🍁", 1), ("Common", "Little Wave Banner", "درفش موج کوچک", "banner", "🌊", 1),
             ("Uncommon", "Firefly Aura", "هاله‌ی کرم شب‌تاب", "aura", "✨", 2), ("Uncommon", "Bamboo Banner", "درفش خیزران", "banner", "🎋", 2),
             ("Rare", "Crow Feather Trail", "رد پر کلاغ", "trail", "🪶", 3), ("Rare", "Storm Aura", "هاله‌ی رعد", "aura", "⚡", 3),
             ("Epic", "Wolf Banner", "درفش گرگ", "banner", "🐺", 4), ("Epic", "Lotus Aura", "هاله‌ی نیلوفر", "aura", "🪷", 4),
             ("Epic", "Comet Trail", "رد دنباله‌دار", "trail", "☄️", 4), ("Legendary", "Dragon Banner", "درفش اژدها", "banner", "🐲", 6),
             ("Legendary", "Eclipse Aura", "هاله‌ی کسوف", "aura", "🌘", 6), ("Legendary", "Galaxy Trail", "رد کهکشان", "trail", "🌌", 6)]


def _heal(iid, rar, en, fa, kind, pct):
    d_en = f"Restores {pct}% {'HP' if kind == 'hp' else 'Reiatsu'} in battle."
    d_fa = f"{pct}٪ {'جان' if kind == 'hp' else 'ریاتسو'} را وسط نبرد برمی‌گرداند."
    return _item(iid, "potion", "potion", rar, en, fa, d_en, d_fa, {}, {"type": kind, "pct": pct}, None, LEVEL[rar], PRICE["potion"][rar], True, 99)


def _accessories():
    rows = [x.split(",") for x in ACC.replace("\n", ";").split(";")]
    stats = list(STAT_FA)
    bands = [("Uncommon", 8, 10, 0), ("Rare", 12, 13, 4), ("Epic", 14, 19, 7), ("Legendary", 14, 30, 12)]
    out, n = [], 0
    for rar, count, base, second in bands:
        for i in range(count):
            en, fa = rows[n]
            s1, s2 = stats[n % 5], stats[(n + 2) % 5]
            bonus = base + (i * 2) // 3
            out.append(make_accessory(f"it_n15_a{n + 1:02d}", rar, en, fa, "ring" if en.endswith("Ring") else "necklace",
                                      s1, bonus, s2 if second else None, second + i // 6 if second else 0))
            n += 1
    return out


def build_all() -> list:
    out = []
    for p, (stat, en, fa, vals) in enumerate(POTIONS):
        for t, rar in enumerate(R5):
            iid, ne, nf = f"it_n15_p{p}{t}", f"{TIER_EN[t]} {en}", f"{fa} {TIER_FA[t]}"
            if stat in ("hp", "reiatsu"):
                out.append(_heal(iid, rar, ne, nf, stat, vals[t]))
            else:
                out.append(make_potion(iid, rar, ne, nf, (stat, vals[t], 30 + 15 * t)))
    for c, (stat, en, fa, vals) in enumerate(CHARMS):
        for t, rar in enumerate(R5):
            out.append(make_charm(f"it_n15_c{c}{t}", rar, f"{TIER_EN[t]} {en}", f"{fa} {TIER_FA[t]}", (stat, vals[t], 45 + 20 * t)))
    for b, (en, fa) in enumerate(BOOK_TITLES):
        for t, rar in enumerate(R5):
            out.append(make_book(f"it_n15_b{b}{t}", rar, f"{TIER_EN[t]} {en}", f"{fa} {TIER_FA[t]}", BOOK_XP[t] + b * BOOK_XP[t] // 10))
    for r, (kind, en, fa, vals) in enumerate(RELICS):
        for t, rar in enumerate(RELIC_R):
            out.append(make_relic(f"it_n15_r{r}{t}", rar, f"{RELIC_T[t][0]} {en}", f"{fa} {RELIC_T[t][1]}", (kind, vals[t])))
    out += _accessories()
    for n, (rar, en, fa, slot, icon, fame) in enumerate(COSMETICS, 1):
        out.append(make_cosmetic(f"it_n15_s{n:02d}", rar, en, fa, slot, icon, fame))
    for it in out:
        it["p7"] = True
    return out
