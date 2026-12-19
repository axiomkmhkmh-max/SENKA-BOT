"""1000+ catalog items generated from themed name banks (original text)."""
from data_crafting import EVO_KINDS, MAT_GROUP, MAT_KINDS, book_effect, cosmetic_effect, relic_effect
from data_lore import ITEM_FLAVOR
from data_misc import KIDO_NAMES as KN
from data_races import DUNGEONS
from data_weapons import PRICE, RARITIES, WEAPONS

ADJ = [("Seireitei", "سیرایتی"), ("Rukongai", "روکونگای"), ("Hueco Mundo", "هوئکو موندو"), ("Garganta", "گارگانتا"),
       ("Gotei", "گوتی"), ("Quincy", "کوئینسی"), ("Karakura", "کاراکورا"), ("Dangai", "دنگای"), ("Vasto Lorde", "واستو لورد"),
       ("Gillian", "گیلیان"), ("Soul King", "شاه ارواح"), ("Senkaimon", "سنکایمون"), ("Las Noches", "لاس‌نوچس"),
       ("Wandenreich", "وندن‌رایش"), ("Fullbring", "فول‌برینگ"), ("Visored", "ویزورد")]
NOUNS = {
    "charm": [("Kon Plush Charm", "طلسم عروسک کن"), ("Kuchiki Ribbon Charm", "طلسم روبان کوچیکی"),
             ("Visored Mask Charm", "طلسم ماسک ویزورد"), ("Konpaku Tag Charm", "طلسم برچسب کونپاکو"),
             ("Urahara Hat Charm", "طلسم کلاه اوراهارا")],
    "material": [("Reishi Shard", "تکه‌ی ریشی"), ("Sekkiseki Chip", "تراشه‌ی سکی‌سکی"), ("Hollow Bone", "استخوان هالو"),
                 ("Spirit Thread", "نخ روحی"), ("Menos Fang", "نیش منوس"), ("Gigai Cloth", "پارچه‌ی گیگای"),
                 ("Mask Fragment", "پاره‌ی ماسک"), ("Spirit Ribbon", "نوار روحی"), ("Zanpakuto Ore", "سنگ‌معدن زانپاکتو"),
                 ("Reiatsu Dust", "غبار ریاتسو")],
    "potion": [("Soul Candy", "شیرینی روح"), ("Reiatsu Tonic", "نوشدارو ریاتسو"), ("Kidō Salve", "مرهم کیدو"),
               ("Sakura Tea", "چای شکوفه"), ("Urahara Elixir", "اکسیر اوراهارا")],
    "armor": [("Shihakushō", "شیهاکوشو"), ("Haori", "هائوری"), ("Quincy Vest", "جلیقه‌ی کوئینسی"), ("Hollow Plate", "زره‌ی هالو"),
              ("Espada Coat", "کت اسپادا"), ("Captain's Cloak", "شنل کاپیتان"), ("Hirenkyaku Wrap", "نوار هیرنکیاکو"),
              ("Fullbring Jacket", "ژاکت فول‌برینگ"), ("Gotei Sash", "کمربند گوتی"), ("Reishi Mantle", "عبای ریشی")],
    "ring": [("Seal Ring", "انگشتر مهر"), ("Reiatsu Band", "حلقه‌ی ریاتسو"), ("Vice-Captain Signet", "مهر معاون")],
    "necklace": [("Quincy Cross", "صلیب کوئینسی"), ("Spirit Pendant", "آویز روح"), ("Mask Amulet", "طلسم ماسک")],
    "scroll": [("Scroll", "طومار")],
    "book": [("Academy Manual", "راهنمای آکادمی"), ("Kidō Treatise", "رساله‌ی کیدو"), ("Captain's Journal", "خاطرات کاپیتان")],
    "evolution": [("Hōgyoku Fragment", "پاره‌ی هوگیوکو"), ("Vasto Core", "هسته‌ی واستو"), ("Ginto Sigil", "نشان گینتو")],
    "cosmetic": [("Moonlit Trail", "رد مهتابی"), ("Reiatsu Aura", "هاله‌ی ریاتسو"), ("Squad Banner", "پرچم جوخه"),
                 ("Hollow Mask Charm", "آویز ماسک هالو"), ("Sakura Petals", "گلبرگ‌های شکوفه")],
    "relic": [("Soul King Relic", "یادگار شاه ارواح"), ("Ancient Seal", "مهر باستانی"), ("Zanpakuto Idol", "تندیس زانپاکتو"),
              ("Reishi Idol", "تندیس ریشی")],
    "egg": [("Spirit Egg", "تخم روح")], "key": [("Key", "کلید")],
}
# category, count, slot, stack, base price factor
PLAN = [("material", 160, None, 99, 1.0), ("potion", 100, None, 99, 1.2), ("armor", 150, "armor", 1, 2.5),
        ("ring", 75, "accessory", 1, 3.0), ("necklace", 75, "accessory", 1, 3.0), ("kido_card", 198, None, 99, 2.0),
        ("book", 40, None, 99, 2.0), ("evolution", 30, None, 99, 3.0), ("cosmetic", 80, None, 1, 1.5),
        ("relic", 60, None, 1, 4.0), ("egg", 30, None, 99, 4.0), ("key", 120, None, 99, 2.0),
        ("charm", 30, None, 99, 2.0),
        ("keyx", 25, None, 99, 2.0),
        ("keyz", 30, None, 99, 2.0),
        ("keyw", 30, None, 99, 2.0),
        ("keyv", 30, None, 99, 2.0)]  # keyz = keys of the level 100+ dungeons (appended last, older ids unchanged)  # SENKA+: appended last so every older item id stays the same; keyx = keys of the newer dungeons (appended after everything)
KIDO_NAMES = {"had": ("Hadō", "هادو"), "bak": ("Bakudō", "باکودو")}
DUNGEON_IDS = ["trial", "hollow_den", "menos_forest", "noches_depths", "quincy_fort", "palace_trial", "dangai_rift",
               "academy_exam", "urahara_pit", "senzaikyu_tower", "maggot_nest", "muken",
               "clinic_nightwatch", "visored_gauntlet", "srdi_lab", "schatten_depths",
               "karakura_midnight", "captains_trial", "jigoku_pit", "hogyoku_vault",
               "riverbank_vigil", "bount_labyrinth", "precipice_run", "zero_trial", "rukongai_sewers", "fullbring_nexus", "sokyoku_execution", "hueco_sands", "espada_arena",
               "valley_depths", "zanpakuto_graveyard", "inverted_palace", "silbern_ruins", "soulking_heart", "beyond_reioukyuu",
               "eleventh_arena", "kuchiki_archive", "fake_karakura_rift", "bankai_dojo", "vasto_lair", "final_trial_gate", "mirror_labyrinth", "hell_ninth_gate", "wahrwelt", "sokyoku_ashes", "silent_garganta", "first_gotei"]
DIFFS = ["normal", "hard", "nightmare", "abyss", "legendary"]
_KEY_LEGACY_DUNGEONS = 24  # the first 24 dungeons get their keys from the "key" block, the next 5 from "keyx", the level 100+ ones from "keyz"
_KEY_START = {"key": 0, "keyx": 24, "keyz": 29, "keyw": 35, "keyv": 41}  # keyw = the six Nov 22 dungeons (appended last, older ids unchanged)
assert sum(c[1] for c in PLAN if c[0] in ("key", "keyx", "keyz", "keyw", "keyv")) == 5 * len(DUNGEON_IDS), "key count must match DUNGEON_IDS x difficulties"
STATS = ["zanjutsu", "kido", "hakuda", "hoho", "reiatsu"]
ACC_STAT_K = 2.0    # x on every ring / necklace stat bonus
HOHO_ACC_K = 1.35   # extra x on Hohō accessories (they gave the least)


_STAT_EN = {"dmg": "damage", "def": "defense", "crit": "crit chance", "xp": "XP", "drop": "drop rate"}
_RSTAT_FA = {"zanjutsu": "زنجوتسو", "kido": "کیدو", "hakuda": "هاکودا", "hoho": "هوهو", "reiatsu": "ریاتسو"}
DIFF_FA = {"normal": "عادی", "hard": "سخت", "nightmare": "کابوس", "abyss": "ورطه", "legendary": "افسانه‌ای"}
# Persian spellings of the named Hadō / Bakudō spells, so Persian card names carry no Latin letters
KN_FA = {"Sai": "سای", "Hainawa": "هاینوا", "Geki": "گکی", "Shitotsu Sansen": "شیتوتسو سانسن", "Tsuribōshi": "تسوریبوشی",
         "Enkōsen": "انکوسن", "Rikujōkōrō": "ریکوجوکورو", "Hyapporankan": "هیاپورانکان", "Sajō Sabaku": "ساجو ساباکو",
         "Tozanshō": "توزانشو", "Danku": "دانکو", "Kin": "کین", "Shō": "شو", "Byakurai": "بیاکورای", "Shakkahō": "شاکاهو",
         "Sōkatsui": "سوکاتسوی", "Tenran": "تن‌ران", "Raikōhō": "رایکوهو", "Sōren Sōkatsui": "سورن سوکاتسوی",
         "Hiryūgekizoku Shinten Raihō": "هیریوگکیزوکو شینتن رایهو", "Kurohitsugi": "کوروهیتسوگی",
         "Tsuzuri Raiden": "تسوزوری رایدن", "Fushibi": "فوشیبی", "Ōkasen": "اوکاسن", "Haien": "هاین", "Senju Kōtenkan": "سنجو کوتنکان",
         "Ittō Kasō": "ایتو کاسو", "Sekienton": "سکیینتون", "Kyokkō": "کیوککو", "Kakushitsuijaku": "کاکوشیتسویجاکو", "Gochūtekkan": "گوچوتکان",
         "Seki": "سکی", "Tenteikūra": "تنتی‌کورا", "Zangeki": "زانگکی", "Daichi Tenyō": "دایچی تن‌یو"}
_STAT_FA = {"dmg": "آسیب", "def": "دفاع", "crit": "شانس کریتیکال", "xp": "تجربه", "drop": "نرخ دراپ"}


def _book_desc(e):
    t = e["type"]
    if t == "xp":
        return f"Grants {e['amount']} XP.", f"{e['amount']} تجربه می‌دهد."
    if t == "buff":
        p = f"{e['pct'] * 100:g}"
        return (f"+{p}% {_STAT_EN[e['stat']]} for {e['minutes']} min.", f"+{p}٪ {_STAT_FA[e['stat']]} تا {e['minutes']} دقیقه.")
    if t == "kido_book":
        b_en, b_fa = KIDO_NAMES[e["branch"]]
        return f"Teaches an unknown {b_en} (up to No. {e['cap']}).", f"یک {b_fa} ناشناخته می‌آموزد (تا شماره {e['cap']})."
    return f"+{e['amount']} bond with your blade.", f"+{e['amount']} پیوند با تیغه‌ات."


def _rarity(i, n):
    f = i / n
    return RARITIES[0 if f < .5 else 1 if f < .75 else 2 if f < .9 else 3 if f < .97 else 4 if f < .995 else 5]


# Portals, monster ranks and the like don't brew potions or sew armour: these place/faction words are skipped for
# those kinds of item so names stay believable. Only names change; item ids, stats and effects never do.
_NOT_FOR = {k: {"Garganta", "Dangai", "Senkaimon", "Gillian", "Vasto Lorde"} for k in ("potion", "armor", "ring", "necklace", "book")}
# Repeat names get a word, never a number: "Seireitei Soul Candy" -> "Ancient Seireitei Soul Candy" (fa: "... کهن").
# Index 0 is unused (tier 0 = the plain name). Every pair is one en prefix + one fa suffix, so en and fa stay unique together.
_EPITHET = [("", ""), ("Ancient", "کهن"), ("Hallowed", "مقدس"), ("Silent", "خاموش"), ("Crimson", "سرخ"), ("Frozen", "یخ‌زده"),
            ("Radiant", "درخشان"), ("Shattered", "شکسته"), ("Veiled", "پوشیده"), ("Eternal", "جاودان"), ("Wandering", "سرگردان"),
            ("Twilight", "غروبی"), ("Verdant", "سبزفام"), ("Gilded", "زرین"), ("Forsaken", "رهاشده"), ("Sovereign", "فرمانروا")]
_SEEN: set = set()


def _name(cat, i):
    nouns = NOUNS.get(cat, NOUNS["relic"])
    adjs = [x for x in ADJ if x[0] not in _NOT_FOR.get(cat, ())]
    A = len(adjs)
    a, n = i % A, (i // A) % len(nouns)
    tier = i // (A * len(nouns))
    for _ in range(A):  # no "Quincy Quincy Vest": skip an adjective whose first word is already in the noun
        if adjs[a][0].split()[0].lower() not in nouns[n][0].lower().split():
            break
        a = (a + 1) % A
    if cat not in NOUNS:  # kido cards etc. rename themselves later; they must not use up names
        return f"{adjs[a][0]} {nouns[n][0]}", f"{nouns[n][1]} {adjs[a][1]}"
    while True:
        e_en, e_fa = _EPITHET[min(tier, len(_EPITHET) - 1)]
        en = f"{e_en} {adjs[a][0]} {nouns[n][0]}".strip()
        fa = f"{nouns[n][1]} {adjs[a][1]} {e_fa}".strip()
        if en not in _SEEN:
            break
        tier += 1
        if tier >= len(_EPITHET):  # never reuse a name: move on to the next adjective / noun instead of printing a number
            a = (a + 1) % A
            tier = 1
    _SEEN.add(en)
    return en, fa


def _build():
    out = []
    seq = 0
    for cat, count, slot, stack, fac in PLAN:
        for i in range(count):
            seq += 1
            iid = f"it_{seq:04d}"
            rar = _rarity(i, count)
            tier = RARITIES.index(rar)
            en, fa = _name(cat, i)
            eff, stats, desc_en, desc_fa = None, {}, "", ""
            if cat == "kido_card":
                branch = "had" if i < 99 else "bak"
                num = (i % 99) + 1
                sp = KN.get((branch, num))
                en = f"{KIDO_NAMES[branch][0]} {num}{': ' + sp if sp else ''} Card"
                fa = f"کارت {KIDO_NAMES[branch][1]} {num}{' (' + KN_FA[sp] + ')' if sp else ''}"
                rar = RARITIES[min(5, num // 20)]
                tier = RARITIES.index(rar)
                eff = {"type": "kido", "branch": branch, "num": num}
                desc_en, desc_fa = f"Teaches {KIDO_NAMES[branch][0]} {num}.", f"{KIDO_NAMES[branch][1]} شماره {num} را می‌آموزد."
            elif cat == "charm":  # SENKA+ charms: a timed battle buff, or a Konpaku life for duels
                if i % 2 == 0:
                    stat = ["dmg", "def", "crit"][(i // 2) % 3]
                    eff = {"type": "buff", "stat": stat, "pct": round((0.03 if stat == "crit" else 0.05) + 0.01 * tier, 3),
                           "minutes": 45 + 15 * tier}
                    desc_en, desc_fa = _book_desc(eff)
                else:
                    eff = {"type": "konpaku", "minutes": 60 + 30 * tier}
                    desc_en = f"Duel charm: one extra Konpaku life for {eff['minutes']} minutes."
                    desc_fa = f"طلسم دوئل: یک جان کونپاکوی اضافه برای {eff['minutes']} دقیقه."
            elif cat == "potion":
                # the effect follows the name (was index parity, which mixed Reiatsu Tonic into HP potions)
                if not ("Reiatsu" in en or "Tea" in en):
                    # healing potions are gone (damage is too high for a heal to matter): they are defense potions now
                    eff = {"type": "buff", "stat": "def", "pct": round(0.05 + 0.01 * tier, 3), "minutes": 45 + 15 * tier}
                    desc_en, desc_fa = _book_desc(eff)
                else:
                    eff = {"type": "reiatsu", "pct": 15 + tier * 10}
                    desc_en, desc_fa = f"Restores {eff['pct']}% reiatsu.", f"{eff['pct']}٪ ریاتسو را بازمی‌گرداند."
            elif cat == "book":
                eff = book_effect(i, tier)
                desc_en, desc_fa = _book_desc(eff)
            elif cat == "egg":
                eff = {"type": "pet", "tier": tier}
                desc_en, desc_fa = "Hatches a companion.", "یک همراه از آن بیرون می‌آید."
            elif cat in ("key", "keyx", "keyz", "keyw", "keyv"):
                d, df = DUNGEON_IDS[_KEY_START[cat] + i // 5], DIFFS[i % 5]
                en, fa = f"{DUNGEONS[d]['en']} Key ({df})", f"کلید {DUNGEONS[d]['fa']} ({DIFF_FA[df]})"
                eff = {"type": "key", "dungeon": d, "diff": df}
                rar = RARITIES[min(5, 1 + i % 5)]
                tier = RARITIES.index(rar)
                desc_en, desc_fa = f"Opens {DUNGEONS[d]['en']} on {df} difficulty.", f"ورود به {DUNGEONS[d]['fa']} در سختی {DIFF_FA[df]}."
            elif cat == "armor":
                stats = {"def": 4 + tier * 9 + (i % 6) * 2}
                desc_en, desc_fa = f"+{stats['def']} defense.", f"+{stats['def']} دفاع."
            elif cat in ("ring", "necklace"):
                st = STATS[(i + (2 if cat == "necklace" else 0)) % 5]
                # Rings and necklaces were far too weak (+1..+21 on stats that run into the hundreds), and Hohō the weakest of all.
                stats = {"stat": st, "bonus": max(1, round((1 + tier * 2 + (i % 3)) * ACC_STAT_K * (HOHO_ACC_K if st == "hoho" else 1.0)))}
                if i % 7 == 0:
                    stats["luck"] = 1 + tier
                desc_en, desc_fa = f"+{stats['bonus']} {st}.", f"+{stats['bonus']} {_RSTAT_FA[st]}."
            elif cat == "material":
                kind = MAT_KINDS[(i // 16) % len(MAT_KINDS)]
                eff = {"type": "mat", "kind": kind, "group": MAT_GROUP[kind]}
                desc_en, desc_fa = "Crafting material.", "ماده‌ی ساخت."
            elif cat == "evolution":
                eff = {"type": "evo", "kind": EVO_KINDS[(i // 16) % len(EVO_KINDS)]}
                desc_en, desc_fa = "Fuel for evolution trials.", "سوخت آزمون‌های تکامل."
            elif cat == "relic":
                eff = relic_effect(i, tier)
                desc_en, desc_fa = "An old power that answers when attuned.", "قدرتی کهن که با هم‌سازی بیدار می‌شود."
            elif cat == "cosmetic":
                eff = cosmetic_effect(i, tier)
                desc_en, desc_fa = "Worn beside your name for the world to see.", "کنار نامت می‌درخشد تا جهان ببیند."
            else:
                desc_en, desc_fa = "A collectible keepsake.", "یک یادگاری کلکسیونی."
            fl = ITEM_FLAVOR.get(cat)
            if fl:
                f_fa, f_en = fl[i % len(fl)]
                desc_fa, desc_en = f"{desc_fa} {f_fa}".strip(), f"{desc_en} {f_en}".strip()
            base = int(PRICE[rar] * fac / 6 * (1 + (i % 7) / 10))
            out.append({"_id": iid, "item_id": iid, "category": "accessory" if cat in ("ring", "necklace") else ("key" if cat in ("keyx", "keyz", "keyw", "keyv") else cat),
                        "subtype": "key" if cat in ("keyx", "keyz", "keyw", "keyv") else cat, "name_en": en, "name_fa": fa, "desc_en": desc_en, "desc_fa": desc_fa,
                        "rarity": rar, "stats": stats, "effect": eff, "slot": slot, "level_req": [1, 5, 15, 30, 50, 80][tier] if slot else 1,
                        "base_price": max(5, base), "sell_price": max(2, int(base * 0.4)),
                        "tradeable": rar != "Mythic" and cat not in ("key", "keyx", "keyz", "keyw", "keyv"), "stack_max": stack})
    return out


ITEMS = _build()
# Curated Quincy items (Bleach). Appended after the generated catalog on purpose: inserting earlier would renumber
# every item id and break existing inventories. Category "quincy" keeps them out of random drop pools;
# Quincy raids hand them out directly (service_hollowraid.raid_settle).
CURATED = []
CURATED.append({"_id": "it_q001", "item_id": "it_q001", "category": "quincy", "subtype": "quincy", "name_en": "Yhwach's Eye", "name_fa": 'چشم یوهاباخ', "desc_en": 'The eye of the Almighty. For an hour, the first fatal blow of each battle leaves you standing with a sliver of life.', "desc_fa": 'چشم «Almighty». تا یک ساعت، اولین ضربه\u200cی کشنده\u200cی هر نبرد فقط تو را با یک تکه جان باقی می\u200cگذارد.', "rarity": "Mythic", "stats": {}, "effect": {"type": "almighty", "minutes": 60}, "slot": None, "level_req": 1, "base_price": 5000, "sell_price": 2000, "tradeable": False, "stack_max": 1})
CURATED.append({"_id": "it_q002", "item_id": "it_q002", "category": "quincy", "subtype": "quincy", "name_en": 'Blut Arterie', "name_fa": 'بلوت آرتری', "desc_en": 'Reishi sent through the blood vessels. Your strikes hit harder for an hour.', "desc_fa": 'ریشی که از رگ\u200cها عبور می\u200cکند. ضربه\u200cهایت یک ساعت سنگین\u200cتر می\u200cزنند.', "rarity": "Epic", "stats": {}, "effect": {"type": "buff", "stat": "dmg", "pct": 0.12, "minutes": 60}, "slot": None, "level_req": 1, "base_price": 1500, "sell_price": 600, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q003", "item_id": "it_q003", "category": "quincy", "subtype": "quincy", "name_en": 'Blut Vene', "name_fa": 'بلوت وینه', "desc_en": 'Reishi that reinforces the body. You take less damage for an hour.', "desc_fa": 'ریشی که بدن را تقویت می\u200cکند. یک ساعت آسیب کمتری می\u200cبینی.', "rarity": "Epic", "stats": {}, "effect": {"type": "buff", "stat": "def", "pct": 0.12, "minutes": 60}, "slot": None, "level_req": 1, "base_price": 1500, "sell_price": 600, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q004", "item_id": "it_q004", "category": "quincy", "subtype": "quincy", "name_en": 'Ginto Cross', "name_fa": 'صلیب گینتو', "desc_en": 'A cross that gathers spirit energy. Your critical hits land more often for an hour.', "desc_fa": 'صلیبی که انرژی روحی را جمع می\u200cکند. یک ساعت ضربه\u200cهای کاری\u200cات بیشتر می\u200cنشینند.', "rarity": "Rare", "stats": {}, "effect": {"type": "buff", "stat": "crit", "pct": 0.08, "minutes": 60}, "slot": None, "level_req": 1, "base_price": 600, "sell_price": 240, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q005", "item_id": "it_q005", "category": "quincy", "subtype": "quincy", "name_en": 'Medallion', "name_fa": 'مدال', "desc_en": 'A medallion that pins down the strongest fighters. Critical chance is higher for an hour.', "desc_fa": 'مدالی که قوی\u200cترین رزمنده\u200cها را میخکوب می\u200cکند. یک ساعت شانس ضربهٔ کاری بالاتره.', "rarity": "Legendary", "stats": {}, "effect": {"type": "buff", "stat": "crit", "pct": 0.10, "minutes": 60}, "slot": None, "level_req": 1, "base_price": 4000, "sell_price": 1600, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q006", "item_id": "it_q006", "category": "quincy", "subtype": "quincy", "name_en": 'Heilig Bogen', "name_fa": 'هایلیگ بوگن', "desc_en": "The Quincy bow. For half an hour your strikes carry a bow's force.", "desc_fa": 'کمان کوئینسی. نیم ساعت ضربه\u200cهایت قدرت کمان را دارند.', "rarity": "Rare", "stats": {}, "effect": {"type": "buff", "stat": "dmg", "pct": 0.15, "minutes": 30}, "slot": None, "level_req": 1, "base_price": 600, "sell_price": 240, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q007", "item_id": "it_q007", "category": "quincy", "subtype": "quincy", "name_en": 'Reishi Sword', "name_fa": 'شمشیر ریشی', "desc_en": 'A sword made of hardened reishi. Your strikes hit a little harder for an hour.', "desc_fa": 'شمشیری از ریشی سخت\u200cشده. یک ساعت ضربه\u200cهایت کمی قوی\u200cتر می\u200cزنند.', "rarity": "Uncommon", "stats": {}, "effect": {"type": "buff", "stat": "dmg", "pct": 0.10, "minutes": 60}, "slot": None, "level_req": 1, "base_price": 300, "sell_price": 120, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q008", "item_id": "it_q008", "category": "quincy", "subtype": "quincy", "name_en": 'Ginjo', "name_fa": 'گینجو', "desc_en": 'A reishi guard. You take less damage for an hour.', "desc_fa": 'سپر ریشی. یک ساعت آسیب کمتری می\u200cبینی.', "rarity": "Uncommon", "stats": {}, "effect": {"type": "buff", "stat": "def", "pct": 0.10, "minutes": 60}, "slot": None, "level_req": 1, "base_price": 300, "sell_price": 120, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q009", "item_id": "it_q009", "category": "quincy", "subtype": "quincy", "name_en": 'Seele Schneider', "name_fa": 'زیله اشنایدر', "desc_en": 'A blade that cuts through the soul. Critical chance is higher for 45 minutes.', "desc_fa": 'تیغی که روح را می\u200cبرد. ۴۵ دقیقه شانس ضربهٔ کاری بالاتره.', "rarity": "Epic", "stats": {}, "effect": {"type": "buff", "stat": "crit", "pct": 0.12, "minutes": 45}, "slot": None, "level_req": 1, "base_price": 1500, "sell_price": 600, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q010", "item_id": "it_q010", "category": "quincy", "subtype": "quincy", "name_en": 'Auswahlen', "name_fa": 'آوسوالن', "desc_en": "The Quincy's selection of power. Your strikes hit harder for 45 minutes.", "desc_fa": 'انتخاب قدرت کوئینسی. ۴۵ دقیقه ضربه\u200cهایت قوی\u200cتر می\u200cزنند.', "rarity": "Epic", "stats": {}, "effect": {"type": "buff", "stat": "dmg", "pct": 0.10, "minutes": 45}, "slot": None, "level_req": 1, "base_price": 1500, "sell_price": 600, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q011", "item_id": "it_q011", "category": "quincy", "subtype": "quincy", "name_en": 'Kraft', "name_fa": 'کرافت', "desc_en": 'Quincy power held in the body. You take less damage for 45 minutes.', "desc_fa": 'قدرت کوئینسی که در بدن نگه داشته می\u200cشود. ۴۵ دقیقه آسیب کمتری می\u200cبینی.', "rarity": "Rare", "stats": {}, "effect": {"type": "buff", "stat": "def", "pct": 0.12, "minutes": 45}, "slot": None, "level_req": 1, "base_price": 600, "sell_price": 240, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q012", "item_id": "it_q012", "category": "quincy", "subtype": "quincy", "name_en": 'Soul Distribution', "name_fa": 'توزیع روح', "desc_en": 'Part of a soul shared with you. You take less damage for 90 minutes.', "desc_fa": 'بخشی از یک روح که با تو تقسیم شده. ۹۰ دقیقه آسیب کمتری می\u200cبینی.', "rarity": "Epic", "stats": {}, "effect": {"type": "buff", "stat": "def", "pct": 0.08, "minutes": 90}, "slot": None, "level_req": 1, "base_price": 1500, "sell_price": 600, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q013", "item_id": "it_q013", "category": "quincy", "subtype": "quincy", "name_en": 'Antithesis', "name_fa": 'آنتی\u200cتزیس', "desc_en": 'The Schrift of opposition. Your strikes hit harder for an hour.', "desc_fa": 'شرفت تضاد. یک ساعت ضربه\u200cهایت قوی\u200cتر می\u200cزنند.', "rarity": "Legendary", "stats": {}, "effect": {"type": "buff", "stat": "dmg", "pct": 0.10, "minutes": 60}, "slot": None, "level_req": 1, "base_price": 4000, "sell_price": 1600, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q014", "item_id": "it_q014", "category": "quincy", "subtype": "quincy", "name_en": 'Balance', "name_fa": 'بالانس', "desc_en": 'The Schrift of balance. You take less damage for an hour.', "desc_fa": 'شرفت تعادل. یک ساعت آسیب کمتری می\u200cبینی.', "rarity": "Legendary", "stats": {}, "effect": {"type": "buff", "stat": "def", "pct": 0.08, "minutes": 60}, "slot": None, "level_req": 1, "base_price": 4000, "sell_price": 1600, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q015", "item_id": "it_q015", "category": "quincy", "subtype": "quincy", "name_en": 'Fear', "name_fa": 'فیر', "desc_en": 'The Schrift of fear. Critical chance is higher for an hour.', "desc_fa": 'شرفت ترس. یک ساعت شانس ضربهٔ کاری بالاتره.', "rarity": "Legendary", "stats": {}, "effect": {"type": "buff", "stat": "crit", "pct": 0.10, "minutes": 60}, "slot": None, "level_req": 1, "base_price": 4000, "sell_price": 1600, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q016", "item_id": "it_q016", "category": "quincy", "subtype": "quincy", "name_en": 'Vollständig', "name_fa": 'ولشتندیگ', "desc_en": 'The full Quincy transformation. A short, violent surge of strength.', "desc_fa": 'تبدیل کامل کوئینسی. یک افزایش قدرت کوتاه و شدید.', "rarity": "Mythic", "stats": {}, "effect": {"type": "buff", "stat": "dmg", "pct": 0.20, "minutes": 15}, "slot": None, "level_req": 1, "base_price": 5000, "sell_price": 2000, "tradeable": True, "stack_max": 99})
CURATED.append({"_id": "it_q017", "item_id": "it_q017", "category": "quincy", "subtype": "quincy",
                "name_en": "Weapon Rebirth Seal", "name_fa": "مهر بازآفرینی سلاح",
                "desc_en": "Your race weapon is reborn as another of your race's ten weapons. Its colour, forge level and bond are kept.",
                "desc_fa": "سلاح نژادت به یکی دیگر از ده سلاح نژادت تبدیل می‌شود. رنگ، سطح فورج و پیوندش حفظ می‌شود.",
                "rarity": "Legendary", "stats": {}, "effect": {"type": "znp_reset"}, "slot": None, "level_req": 1,
                "base_price": 8000, "sell_price": 3000, "tradeable": True, "stack_max": 99})
ITEMS += CURATED
# Dungeon special items (real Bleach objects). They drop only from a full dungeon clear (service_dungeonshop.roll_special),
# never from hunts, chests or summons: category "dungeon" keeps them out of every random pool. Appended at the end on
# purpose so no older item id changes. Effects reuse types the bag already handles: buff, konpaku, xp, bond.
DG_SPECIAL = {d: [] for d in ("normal", "hard", "nightmare", "abyss", "legendary")}


def _dg(n, diff, rar, en, fa, d_en, d_fa, eff, price):
    iid = f"it_d{n:03d}"
    ITEMS.append({"_id": iid, "item_id": iid, "category": "dungeon", "subtype": "dungeon", "name_en": en, "name_fa": fa,
                  "desc_en": d_en, "desc_fa": d_fa, "rarity": rar, "stats": {}, "effect": eff, "slot": None, "level_req": 1,
                  "base_price": price, "sell_price": int(price * 0.4), "tradeable": True, "stack_max": 99})
    DG_SPECIAL[diff].append(iid)


_dg(1, "normal", "Uncommon", "Sekkiseki Fragment", "تکه‌ی سکی‌سکی",
    "A chip of the stone that blocks spirit energy. You take less damage for 45 minutes.",
    "تکه‌ای از سنگی که ریاتسو را مسدود می‌کند. ۴۵ دقیقه آسیب کمتری می‌بینی.",
    {"type": "buff", "stat": "def", "pct": 0.08, "minutes": 45}, 500)
_dg(2, "normal", "Uncommon", "Gikongan", "گیکونگان",
    "The Mod Soul pill. In a duel you get one extra Konpaku life for 60 minutes.",
    "قرص روح مصنوعی. ۶۰ دقیقه در دوئل یک جان کونپاکوی اضافه داری.",
    {"type": "konpaku", "minutes": 60}, 600)
_dg(3, "hard", "Rare", "Hollow Mask Shard", "پاره‌ی ماسک هالو",
    "A shard of a Hollow mask. Your critical chance is higher for 60 minutes.",
    "پاره‌ای از ماسک هالو. ۶۰ دقیقه شانس کریتیکالت بیشتر است.",
    {"type": "buff", "stat": "crit", "pct": 0.08, "minutes": 60}, 1800)
_dg(4, "hard", "Rare", "Substitute Soul Reaper Badge", "نشان رسمی شینیگامی جایگزین",
    "The badge that lends a living human a Soul Reaper's power. Your strikes hit harder for 60 minutes.",
    "نشانی که به یک انسان زنده قدرت شینیگامی می‌دهد. ۶۰ دقیقه ضربه‌هایت سنگین‌تر می‌زنند.",
    {"type": "buff", "stat": "dmg", "pct": 0.10, "minutes": 60}, 2000)
_dg(5, "nightmare", "Epic", "Denreishinki", "دن‌ریشینکی",
    "The Soul Reaper communicator. It stores battle records: instant XP.",
    "ارتباط‌دهنده‌ی شینیگامی‌ها. سوابق نبرد را نگه می‌دارد: تجربه‌ی فوری.",
    {"type": "xp", "amount": 900}, 5000)
_dg(6, "nightmare", "Epic", "Ginto Vial", "ویال گینتو",
    "A vial of Quincy ginto. You take less damage for 75 minutes.",
    "ویالی از گینتوی کوئینسی. ۷۵ دقیقه آسیب کمتری می‌بینی.",
    {"type": "buff", "stat": "def", "pct": 0.12, "minutes": 75}, 6500)
_dg(7, "abyss", "Legendary", "Arrancar Mask Fragment", "پاره‌ی ماسک آرانکار",
    "What is left of an Arrancar's Hollow mask. Your critical chance is much higher for 90 minutes.",
    "آنچه از ماسک هالوی یک آرانکار مانده. ۹۰ دقیقه شانس کریتیکالت خیلی بیشتر است.",
    {"type": "buff", "stat": "crit", "pct": 0.12, "minutes": 90}, 22000)
_dg(8, "abyss", "Legendary", "Hell Butterfly Cocoon", "پیله‌ی پروانه‌ی جهنمی",
    "A cocoon of the Jigokuchō that carry souls between worlds. It grows your Zanpakutō's bond.",
    "پیله‌ی جیگوکوچوها که ارواح را میان جهان‌ها می‌برند. پیوند زانپاکتوی تو را رشد می‌دهد.",
    {"type": "bond", "amount": 60}, 25000)
_dg(9, "legendary", "Legendary", "Ōken Fragment", "پاره‌ی اوکن",
    "A splinter of the Royal Key's power. Your strikes hit much harder for 90 minutes.",
    "ذره‌ای از قدرت کلید سلطنتی. ۹۰ دقیقه ضربه‌هایت بسیار سنگین‌تر می‌زنند.",
    {"type": "buff", "stat": "dmg", "pct": 0.15, "minutes": 90}, 30000)
_dg(10, "legendary", "Legendary", "Hōgyoku Residue", "غبار هوگیوکو",
    "A trace of the orb that bends wishes. A large amount of instant XP.",
    "ردی از گوی خواسته‌ها. مقدار زیادی تجربه‌ی فوری.",
    {"type": "xp", "amount": 2500}, 32000)
QUINCY_DROPS = [x["_id"] for x in CURATED if x["_id"] not in ("it_q001", "it_q017")]  # raids: no eye, no seal
ALL = {x["_id"]: x for x in ITEMS}
for _w in WEAPONS:
    _w.setdefault("sell_price", max(2, int(_w["base_price"] * 0.4)))
    _w["retired"] = True   # the old blades no longer drop or sell; every player grows a race weapon instead
    _w["tradeable"] = False
    ALL[_w["_id"]] = _w
from data_raceweapons import RACE_WEAPON_ITEMS  # noqa: E402  (ten race weapons per race, one item per colour)
for _w in RACE_WEAPON_ITEMS:
    ALL[_w["_id"]] = _w
from data_racegear import RACE_ARMOUR_ITEMS, RACE_CARD_ITEMS  # noqa: E402  (race armour, race technique cards)
for _x in ITEMS:
    if _x["category"] == "armor":
        _x["retired"] = True   # the old shared armour no longer drops; every race has its own twenty kinds
for _x in RACE_CARD_ITEMS:
    _x["retired"] = True   # old technique cards: they became the ability family cards (data_abilities, Nov 21)
for _x in RACE_ARMOUR_ITEMS + RACE_CARD_ITEMS:
    ALL[_x["_id"]] = _x
from data_abilities import ABILITY_CARD_ITEMS, ABILITY_CARDS_BY_RACE  # noqa: E402  (ability type cards, race-locked)
for _x in ABILITY_CARD_ITEMS:
    ALL[_x["_id"]] = _x
# ---- Nov 19 batch: 500 accessories, merged materials, new items and relics ---------------------------------------------
# Everything below is appended or flagged, never renumbered: old ids stay valid, so old bags, listings and equipped slots
# keep working (service_migrate_rework moves them once: MAT_MERGE for materials, ACC_SWAP for accessories).
from data_accessories import ACCESSORIES  # noqa: E402
from data_extras2 import NEW_ITEMS, NEW_RELICS  # noqa: E402
from data_pack7 import PACK7_ITEMS  # noqa: E402  (Dec 3 variety pack: leveled elixirs, scrolls, high-level gear, place relics)

_POOL_CATS = ("material", "potion", "accessory", "book", "egg", "relic")
# the share of each colour's random drops that were accessories BEFORE the rework: kept as it was (pick_shared)
ACC_SHARE = {}
for _r in RARITIES:
    _pool = [x for x in ITEMS if x["rarity"] == _r and x["category"] in _POOL_CATS]
    ACC_SHARE[_r] = round(sum(x["category"] == "accessory" for x in _pool) / len(_pool), 4) if _pool else 0.0

# materials: one live item per (group, colour); every other copy is retired and points at it
_MAT_NAME = {"reishi": ("Reishi Material", "ماده‌ی ریشی"), "spirit": ("Spirit Material", "ماده‌ی روحی"),
             "hard": ("Hardened Material", "ماده‌ی سخت")}
MAT_MERGE = {}
_surv = {}
for _x in ITEMS:
    if _x["category"] != "material" or not _x.get("effect"):
        continue
    _k = (_x["effect"]["group"], _x["rarity"])
    if _k not in _surv:
        _surv[_k] = _x["_id"]
        _en, _fa = _MAT_NAME[_k[0]]
        _x["name_en"], _x["name_fa"] = f"{_en} ({_x['rarity']})", f"{_fa} ({_x['rarity']})"
    else:
        _x["retired"] = True
        _x["merge_into"] = _surv[_k]
        MAT_MERGE[_x["_id"]] = _surv[_k]

# accessories: the old ring / necklace copies retire; each maps to a new one of the same colour and slot
_new_acc = {}
for _a in ACCESSORIES:
    _new_acc.setdefault((_a["rarity"], _a["subtype"]), []).append(_a["_id"])
ACC_SWAP = {}
_cursor = {}
for _x in ITEMS:
    if _x["category"] != "accessory":
        continue
    _key = (_x["rarity"], _x["subtype"])
    _targets = _new_acc.get(_key)
    if not _targets:
        continue  # no replacement of that colour and slot: the old item simply stays live
    _n = _cursor.get(_key, 0)
    _cursor[_key] = _n + 1
    _x["retired"] = True
    ACC_SWAP[_x["_id"]] = _targets[_n % len(_targets)]
MAT_MERGE.update(ACC_SWAP)  # merged() also upgrades an old accessory in a listing or trade

ITEMS += ACCESSORIES + NEW_ITEMS + NEW_RELICS + PACK7_ITEMS
for _x in ACCESSORIES + NEW_ITEMS + NEW_RELICS + PACK7_ITEMS:
    ALL[_x["_id"]] = _x
MYTHIC_ACCESSORIES = [a["_id"] for a in ACCESSORIES if a["special"]]  # red: jackpots, roll shop, level boss, summons only


def merged(item_id: str) -> str:
    """A retired material (or old accessory) becomes the item that replaced it; anything else is unchanged."""
    return MAT_MERGE.get(item_id, item_id)


EVO_BY_RARITY = {r: [x["_id"] for x in ITEMS if x["rarity"] == r and x["category"] == "evolution"] for r in RARITIES}
COSMETIC_BY_RARITY = {r: [x["_id"] for x in ITEMS if x["rarity"] == r and x["category"] == "cosmetic"] for r in RARITIES}
BY_RARITY = {r: [x["_id"] for x in ITEMS if x["rarity"] == r and x["category"] in _POOL_CATS
                 and not x.get("retired") and not x.get("special")] for r in RARITIES}
_ACC_POOL = {r: [i for i in BY_RARITY[r] if ALL[i]["category"] == "accessory"] for r in RARITIES}
# everything else, retired materials counted under the item that replaced them: their drop odds stay what they were
_REST_POOL = {r: [merged(x["_id"]) for x in ITEMS if x["rarity"] == r and x["category"] in _POOL_CATS and x["category"] != "accessory"
                  and (not x.get("retired") or x.get("merge_into"))] for r in RARITIES}


_NEW7 = {x["_id"] for x in PACK7_ITEMS}


def _pick_weighted(pool, rng):
    """Dec 3 pack items each count as PACK7_DROP_WEIGHT of an old item, so the new variety does not crowd the old drops out."""
    from data_pack7 import PACK7_DROP_WEIGHT
    x = rng.choice(pool)
    for _ in range(12):
        if x not in _NEW7 or rng.random() < PACK7_DROP_WEIGHT:
            return x
        x = rng.choice(pool)
    return x


def pick_shared(rarity: str, rng=None):
    """A random shared drop of one colour: an accessory with the share accessories always had, else anything else."""
    import random as _random
    rng = rng or _random
    acc, rest = _ACC_POOL.get(rarity) or [], _REST_POOL.get(rarity) or []
    if acc and (not rest or rng.random() < ACC_SHARE.get(rarity, 0.0)):
        return _pick_weighted(acc, rng)
    return _pick_weighted(rest, rng) if rest else None


# Race-only drops: the race's own armour, and its cards (Kidō cards for Shinigami / Visored, technique cards for the rest).
KIDO_CARD_BY_RARITY = {r: [x["_id"] for x in ITEMS if x["rarity"] == r and x["category"] == "kido_card"] for r in RARITIES}
RACE_ARMOUR_BY_RARITY = {}
RACE_CARD_BY_RARITY = {}
for _x in RACE_ARMOUR_ITEMS:
    RACE_ARMOUR_BY_RARITY.setdefault(_x["race"], {r: [] for r in RARITIES})[_x["rarity"]].append(_x["_id"])
for _r, _by in ABILITY_CARDS_BY_RACE.items():  # Nov 21: the race's ability cards (never another race's)
    RACE_CARD_BY_RARITY[_r] = {r: list(_by.get(r, [])) for r in RARITIES}


def race_cards(race: str, rarity: str) -> list:
    """Cards that drop for this race: its own ability type cards, plus Kidō cards for Shinigami and Visored only."""
    out = list((RACE_CARD_BY_RARITY.get(race) or {}).get(rarity, []))
    if race in ("shinigami", "visored"):
        out += KIDO_CARD_BY_RARITY.get(rarity, [])
    return out
WEAPON_BY_RARITY = {r: [] for r in RARITIES}  # blades no longer drop anywhere (race weapons are chosen and grown)


def iname(item_id: str, lang: str) -> str:
    x = ALL.get(item_id)
    return item_id if not x else x["name_fa" if lang == "fa" else "name_en"]

# Ten red items for the kinds that had none (potion, book, charm, egg, relic, cosmetic, material). Appended AFTER every random
# pool above was built on purpose: they never enter a random drop; the wheel, the roll shop (egg) and the top level boss hand them out.
from data_mythic import MYTHIC_ITEM_IDS, MYTHIC_ITEMS  # noqa: E402
ITEMS += MYTHIC_ITEMS
for _x in MYTHIC_ITEMS:
    ALL[_x["_id"]] = _x
from data_elite import ELITE_ITEM_IDS, ELITE_ITEMS  # noqa: E402  (Elite wheel: six Mythic items; never in a random pool)
ITEMS += ELITE_ITEMS
for _x in ELITE_ITEMS:
    ALL[_x["_id"]] = _x
from data_abyss import RAID_ITEMS  # noqa: E402  (Abyss Raid: quest items + very high level relics; never in a random pool)
ITEMS += RAID_ITEMS
for _x in RAID_ITEMS:
    ALL[_x["_id"]] = _x
from data_moon_raid import MOON_ITEMS, MOON_WEAPON  # noqa: E402  (Moon Raid: Mythic relics, egg, aura, charms and one weapon; never in a random pool)
ITEMS += MOON_ITEMS
for _x in MOON_ITEMS:
    ALL[_x["_id"]] = _x
ALL[MOON_WEAPON["_id"]] = MOON_WEAPON
from data_xmas import XM_ITEMS, XM_WEAPON  # noqa: E402  (THE LAST CHRISTMAS: Silent Frost, King's Crown, Frozen Heart, Winter Mantle + two cosmetics; never in a random pool)
ITEMS += XM_ITEMS
for _x in XM_ITEMS:
    ALL[_x["_id"]] = _x
ALL[XM_WEAPON["_id"]] = XM_WEAPON


# Divine endgame items are appended after all legacy drop pools have been frozen.
# They are deliberately absent from BY_RARITY / _REST_POOL and cannot enter random drops.
from data_divine import DIVINE_ITEMS, DIVINE_BY_ID, DIVINE_BY_CATEGORY  # noqa: E402
from data_weapons import DIVINE_WEAPONS  # noqa: E402
for _w in DIVINE_WEAPONS:
    _w["desc_fa"] = "زانپاکتوی رده الهی با قابلیت اختصاصی؛ فقط از کارگاه الهی به دست می‌آید."
    _w["desc_en"] = "A Divine-tier Zanpakutō with a unique power; obtainable only through the Divine Forge."
    _w["stats"] = {"dmg": round(_w["attack"] / 10000, 3)}
DIVINE_BY_ID.update({x["_id"]: x for x in DIVINE_WEAPONS})
DIVINE_BY_CATEGORY["weapon"] = DIVINE_WEAPONS
ITEMS += DIVINE_ITEMS
ALL.update(DIVINE_BY_ID)
ALL.update({x["_id"]: x for x in DIVINE_WEAPONS})


# Final catalogue integrity pass: later reward packs are appended after the legacy pools,
# but material uniqueness must cover the entire catalogue, not only the original drop table.
for _x in ITEMS:
    if _x.get("category") != "material" or not _x.get("effect") or not _x["effect"].get("group"):
        continue
    _k = (_x["effect"]["group"], _x["rarity"])
    if _x.get("retired") and _x.get("merge_into"):
        continue
    if _k not in _surv:
        _surv[_k] = _x["_id"]
        _en, _fa = _MAT_NAME.get(_k[0], (f"{_k[0].title()} Material", f"ماده‌ی {_k[0]}"))
        _x["name_en"], _x["name_fa"] = f"{_en} ({_x['rarity']})", f"{_fa} ({_x['rarity']})"
    elif _surv[_k] != _x["_id"]:
        _x["retired"] = True
        _x["merge_into"] = _surv[_k]
        MAT_MERGE[_x["_id"]] = _surv[_k]
