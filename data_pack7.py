"""Variety pack (Dec 3) — pure data, no I/O.

* 105 new items in five level bands (elixirs, scrolls, rings / necklaces, relics). They join the normal random drop
  pools (data_items), so they drop from hunts, chests and the shops like everything else. A consumable's `level_req`
  is checked when it is used (service_economy.use_item).
* 21 new world bosses (`_EXTRA7`, built in data_bosses) that fill the gaps in the level list.
* The weekly daily themes (one small bonus per weekday) and the texts of the 7 new events (`EVENT_TEXT`).
Old ids never change: everything here is appended.
"""
from data_weapons import PRICE

PACK7_DROP_WEIGHT = 0.3   # each new item drops 30% as often as an old one (1.0 = equal share); tune here
RARITIES = ["Common", "Uncommon", "Rare", "Epic", "Legendary"]
BAND_LEVEL = [1, 20, 40, 70, 100]            # consumables: level needed to use tier I..V
BAND_EN = ["Rukongai", "Academy", "Gotei", "Captain's", "Royal"]
BAND_FA = ["روکونگای", "آکادمی", "گوتی", "کاپیتان", "سلطنتی"]
ROMAN = ["I", "II", "III", "IV", "V"]


def _item(iid, cat, sub, rar, en, fa, d_en, d_fa, price, eff=None, stats=None, slot=None, lvl=1, stack=99):
    return {"_id": iid, "item_id": iid, "category": cat, "subtype": sub, "name_en": en, "name_fa": fa, "desc_en": d_en,
            "desc_fa": d_fa, "rarity": rar, "stats": stats or {}, "effect": eff, "slot": slot, "level_req": lvl,
            "base_price": price, "sell_price": max(2, int(price * 0.4)), "tradeable": True, "stack_max": stack, "p7": True}


_P = lambda x: f"{x * 100:g}"
_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def _fa(n):
    return str(n).translate(_FA_DIGITS)


# ---- 1) Elixirs: a timed buff, five tiers each (25 items) ---------------------------------------------------------
# stat: (en, fa, [pct per tier], [minutes per tier], word en, word fa)
_ELIXIRS = {
    "dmg": ("Battle-Rage Draught", "معجون خشم نبرد", [0.05, 0.07, 0.09, 0.11, 0.14], [30, 45, 60, 75, 90], "damage", "آسیب"),
    "def": ("Hierro Guard Tonic", "نوشدارو سپر هیرو", [0.05, 0.07, 0.09, 0.11, 0.14], [30, 45, 60, 75, 90], "defense", "دفاع"),
    "crit": ("Hawk-Eye Elixir", "اکسیر چشم عقاب", [0.03, 0.04, 0.05, 0.07, 0.09], [30, 45, 60, 75, 90], "crit chance", "شانس کریتیکال"),
    "xp": ("Scholar's Tea", "چای دانشمند", [0.10, 0.14, 0.18, 0.22, 0.28], [30, 40, 50, 60, 75], "XP", "تجربه"),
    "drop": ("Fortune Sake", "ساکه‌ی بخت", [0.08, 0.12, 0.16, 0.20, 0.25], [30, 40, 50, 60, 75], "drop rate", "نرخ دراپ"),
}
ELIXIRS = []
_n = 0
for _stat, (_en, _fa_n, _pcts, _mins, _w_en, _w_fa) in _ELIXIRS.items():
    for _t in range(5):
        _n += 1
        _rar = RARITIES[_t]
        _e = {"type": "buff", "stat": _stat, "pct": _pcts[_t], "minutes": _mins[_t]}
        ELIXIRS.append(_item(
            f"it_p7{_n:03d}", "potion", "potion", _rar, f"{BAND_EN[_t]} {_en}", f"{_fa_n} {BAND_FA[_t]}",
            f"+{_P(_pcts[_t])}% {_w_en} for {_mins[_t]} min. Needs level {BAND_LEVEL[_t]}.",
            f"+{_fa(_P(_pcts[_t]))}٪ {_w_fa} تا {_fa(_mins[_t])} دقیقه. نیازمند لول {_fa(BAND_LEVEL[_t])}.",
            int(PRICE[_rar] * 0.25), eff=_e, lvl=BAND_LEVEL[_t]))

# ---- 2) Scrolls and journals: XP / blade bond / Kidō, five tiers each (15 items) --------------------------------------
_XP = [300, 3000, 12000, 40000, 100000]
_BOND = [25, 50, 90, 150, 250]
_KCAP = [12, 30, 50, 75, 99]
SCROLLS = []
for _t in range(5):
    _rar = RARITIES[_t]
    SCROLLS.append(_item(f"it_p7{26 + _t:03d}", "book", "book", _rar, f"{BAND_EN[_t]} Field Notes", f"یادداشت‌های میدانی {BAND_FA[_t]}",
                         f"Instant XP: {_XP[_t]:,}. Needs level {BAND_LEVEL[_t]}.", f"تجربه‌ی فوری: {_fa(format(_XP[_t], ','))}. نیازمند لول {_fa(BAND_LEVEL[_t])}.",
                         int(PRICE[_rar] * 0.5), eff={"type": "xp", "amount": _XP[_t]}, lvl=BAND_LEVEL[_t]))
for _t in range(5):
    _rar = RARITIES[_t]
    SCROLLS.append(_item(f"it_p7{31 + _t:03d}", "book", "book", _rar, f"{BAND_EN[_t]} Blade Diary", f"دفتر تیغه‌ی {BAND_FA[_t]}",
                         f"+{_BOND[_t]} bond with your blade. Needs level {BAND_LEVEL[_t]}.", f"+{_fa(_BOND[_t])} پیوند با تیغه‌ات. نیازمند لول {_fa(BAND_LEVEL[_t])}.",
                         int(PRICE[_rar] * 0.5), eff={"type": "bond", "amount": _BOND[_t]}, lvl=BAND_LEVEL[_t]))
for _t in range(5):
    _rar = RARITIES[_t]
    _br = "had" if _t % 2 == 0 else "bak"
    _bn = ("Hadō", "هادو") if _br == "had" else ("Bakudō", "باکودو")
    SCROLLS.append(_item(f"it_p7{36 + _t:03d}", "book", "book", _rar, f"{BAND_EN[_t]} {_bn[0]} Primer", f"مقدمه‌ی {_bn[1]} {BAND_FA[_t]}",
                         f"Teaches an unknown {_bn[0]} (up to No. {_KCAP[_t]}). Needs level {BAND_LEVEL[_t]}.",
                         f"یک {_bn[1]} ناشناخته می‌آموزد (تا شماره {_fa(_KCAP[_t])}). نیازمند لول {_fa(BAND_LEVEL[_t])}.",
                         int(PRICE[_rar] * 0.5), eff={"type": "kido_book", "branch": _br, "cap": _KCAP[_t]}, lvl=BAND_LEVEL[_t]))

# ---- 3) Rings and necklaces for the high levels (25 items): five themes x five bands ---------------------------------
ACC_LEVEL = [60, 90, 130, 180, 240]
_ACC_BONUS = [40, 55, 72, 92, 115]
_ACC_BONUS2 = [16, 22, 29, 37, 46]
_ACC_PRICE_K = [0.8, 1.0, 1.2, 1.5, 1.8]
_ACC_ADJ = [("Hardened", "آبدیده"), ("Resonant", "پرطنین"), ("Ascendant", "اوج‌گیرنده"), ("Sovereign", "فرمانروا"), ("Transcendent", "فراگذر")]
# stat, second stat, subtype, name en, name fa, stat names (fa)
_THEMES = [("zanjutsu", "reiatsu", "ring", "Sword-Saint Band", "باند شمشیر‌قدیس"),
           ("kido", "reiatsu", "necklace", "Incantation Pendant", "آویز وردخوان"),
           ("hakuda", "zanjutsu", "ring", "Iron Fist Ring", "حلقه‌ی مشت آهنین"),
           ("hoho", "hakuda", "necklace", "Shunpo Talisman", "طلسم شونپو"),
           ("reiatsu", "kido", "ring", "Spirit Pressure Seal", "مهر فشار روحی")]
_STAT_FA = {"zanjutsu": "زنجوتسو", "kido": "کیدو", "hakuda": "هاکودا", "hoho": "هوهو", "reiatsu": "ریاتسو"}
ACCESSORIES7 = []
_n = 0
for _s1, _s2, _sub, _en, _fa_n in _THEMES:
    for _t in range(5):
        _n += 1
        _b1, _b2 = _ACC_BONUS[_t], _ACC_BONUS2[_t]
        _x = _item(f"ac_p7{_n:02d}", "accessory", _sub, "Legendary", f"{_ACC_ADJ[_t][0]} {_en}", f"{_fa_n} {_ACC_ADJ[_t][1]}",
                   f"+{_b1} {_s1}, +{_b2} {_s2}. Needs level {ACC_LEVEL[_t]}.",
                   f"+{_fa(_b1)} {_STAT_FA[_s1]}، +{_fa(_b2)} {_STAT_FA[_s2]}. نیازمند لول {_fa(ACC_LEVEL[_t])}.",
                   int(PRICE["Legendary"] * 0.7 * _ACC_PRICE_K[_t]), stats={"stat": _s1, "bonus": _b1, "stat2": _s2, "bonus2": _b2},
                   slot="accessory", lvl=ACC_LEVEL[_t], stack=1)
        _x["acc_group"] = "pack7"
        _x["special"] = False
        ACCESSORIES7.append(_x)

# ---- 4) Relics (35 items) ---------------------------------------------------------------------------------------------
# a) place relics: extra XP, but only while you fight in that place (a reason to visit every place)
_LOC_RELICS = [  # (location id, en, fa, rarity index 2..4)
    ("junrinan", "Junrinan Well-Rope", "طناب چاه جونرینان", 2), ("shinigami_academy", "Academy Gate Bell", "زنگ دروازه‌ی آکادمی", 2),
    ("karakura_high", "Rooftop Lunchbox", "جعبه‌ی ناهار پشت‌بام", 2), ("kurosaki_clinic", "Clinic Night Ledger", "دفتر شب کلینیک", 2),
    ("urahara_shop", "Shop Counter Fan", "بادبزن پیشخوان مغازه", 3), ("inuzuri", "Inuzuri Scrap Charm", "طلسم قراضه‌ی اینوزوری", 3),
    ("zaraki_district", "Zaraki Scarred Banner", "پرچم زخمی زاراکی", 3), ("kuchiki_manor", "Manor Garden Lantern", "فانوس باغ عمارت", 3),
    ("urahara_training", "Training Pit Weight", "وزنه‌ی گودال تمرین", 3), ("hueco_mundo", "Bleached Dune Glass", "شیشه‌ی تپه‌ی سفید", 3),
    ("bount_mansion", "Bount Doll Key", "کلید عروسک بونت", 3), ("sokyoku_hill", "Sōkyoku Hill Ash", "خاکستر تپه‌ی سوکیوکو", 3),
    ("las_noches", "Las Noches Sand Hourglass", "ساعت شنی لاس‌نوچس", 4), ("fake_karakura", "Fake Town Street Sign", "تابلوی خیابان شهر ساختگی", 4),
    ("dangai", "Dangai Precipice Compass", "قطب‌نمای پرتگاه دنگای", 4), ("wandenreich", "Wandenreich Cross Banner", "پرچم صلیب وندن‌رایش", 4),
    ("royal_palace", "Royal Palace Seal Wax", "موم مهر کاخ سلطنتی", 4), ("muken", "Muken Prisoner's Shackle", "بند اسیر موکن", 4),
    ("soul_king", "Soul King Thread", "رشته‌ی شاه ارواح", 4), ("valley_screams", "Valley Echo Shell", "صدف پژواک دره", 4),
]
_LOC_V = {2: 0.10, 3: 0.15, 4: 0.20}
_PR = [120, 400, 1500, 6000, 30000]
RELICS7 = []
for _i, (_loc, _en, _fa_n, _r) in enumerate(_LOC_RELICS, 1):
    RELICS7.append(_item(f"it_r7{_i:03d}", "relic", "relic", (RARITIES + ["Mythic"])[_r], _en, _fa_n,
                         "An old power that answers when attuned: extra XP, but only in its own place.",
                         "قدرتی کهن که با هم‌سازی بیدار می‌شود: تجربه‌ی بیشتر، فقط در همان مکان.",
                         _PR[_r], eff={"type": "relic", "kind": "xp_loc", "loc": _loc, "v": _LOC_V[_r]}))
# b) role relics: kinds the old set had few of (coin, calm, stab, hunt, regen), three colours each
_ROLE = {  # kind: (names Rare/Epic/Legendary en, fa, values)
    "coin": ([("Pawnbroker's Abacus", "چرتکه‌ی گروفروش"), ("Soul Bazaar Purse", "کیسه‌ی بازار ارواح"), ("Golden Hell Butterfly", "پروانه‌ی جهنمی زرین")], [0.08, 0.11, 0.15]),
    "calm": ([("Quiet Wind Chime", "زنگوله‌ی باد آرام"), ("Sekkiseki Paperweight", "وزنه‌ی کاغذ سکی‌سکی"), ("Seireitei Peace Scroll", "طومار صلح سیرایتی")], [0.25, 0.35, 0.50]),
    "stab": ([("Watchman's Lantern", "فانوس نگهبان"), ("Barrier Corner Stone", "سنگ گوشه‌ی سد"), ("Gotei Banner Pole", "میله‌ی پرچم گوتی")], [0.03, 0.045, 0.06]),
    "hunt": ([("Hollow Tracker's Whistle", "سوت ردیاب هالو"), ("Gillian Bone Compass", "قطب‌نمای استخوان گیلیان"), ("Vasto Hunter's Fang", "نیش شکارچی واستو")], [0.06, 0.08, 0.11]),
    "regen": ([("Fourth Division Bandage Roll", "رول باند گروهان چهار"), ("Healer's Jade Needle", "سوزن یشم درمانگر"), ("Orihime's Hairpin Echo", "پژواک گل‌سر اوریهیمه")], [0.004, 0.006, 0.009]),
}
_k = len(RELICS7)
for _kind, (_names, _vals) in _ROLE.items():
    for _c in range(3):
        _k += 1
        _r = 2 + _c
        RELICS7.append(_item(f"it_r7{_k:03d}", "relic", "relic", RARITIES[_r], _names[_c][0], _names[_c][1],
                             "An old power that answers when attuned.", "قدرتی کهن که با هم‌سازی بیدار می‌شود.",
                             _PR[_r], eff={"type": "relic", "kind": _kind, "loc": None, "v": _vals[_c]}))

PACK7_ITEMS = ELIXIRS + SCROLLS + ACCESSORIES7 + RELICS7

# ---- 5) World bosses (boss_105..) -----------------------------------------------------------------------------------------
# (name en, name fa, trait, level, epithet fa, epithet en): they fill the holes in the level list, so the boss picker has
# a real choice at every level. Only traits the engine already knows.
_EXTRA7 = [
    ("Hanataro Yamada", "هاناتارو یامادا", "regen", 10, "دست‌هایش نرم است و کیفش پایان ندارد؛ زخم را زودتر از تو می‌بندد.", "His hands are gentle and his kit has no bottom; he closes a wound before you feel it."),
    ("Ganju Shiba", "گانجو شیبا", "burn", 14, "با یک گراز و یک غرور بزرگ‌تر از قدش آمده.", "He arrives with a boar and a pride taller than himself."),
    ("Kukaku Shiba", "کوکاکو شیبا", "burn", 19, "آسمان را با آتش‌بازی خط می‌اندازد؛ و نشانه‌اش تو هستی.", "She scores the sky with fireworks, and you are the target."),
    ("Yumichika Ayasegawa", "یومیچیکا آیاسه‌گاوا", "illusion", 23, "زیبایی برایش سلاح است و پنهان‌کاری، قوی‌ترین حرکتش.", "Beauty is his weapon and concealment his strongest move."),
    ("Tessai Tsukabishi", "تسای تسوکابیشی", "armor", 28, "دیوارهایش را نمی‌شود دید؛ فقط با سر به آن‌ها می‌خوری.", "You cannot see his walls, only run into them."),
    ("Tetsuzaemon Iba", "تتسوزائمون ایبا", "bleed", 30, "معاونی که شمشیر را مثل پتک می‌زند و فرمان را مثل قانون.", "A lieutenant who swings the blade like a hammer and obeys orders like law."),
    ("Isane Kotetsu", "ایسانه کوتتسو", "regen", 32, "بلندقد و مهربان؛ تیغه‌اش زخم می‌دهد و دستش زخم می‌بندد.", "Tall and kind; her blade wounds and her hand mends."),
    ("Loly Aivirrne", "لولی آیویرن", "enrage", 33, "کینه‌ای که یک دختر را به خشمی کوچک اما تیز تبدیل کرده.", "A grudge that turned a girl into a small, sharp fury."),
    ("Love Aikawa", "لاو آیکاوا", "armor", 37, "غولی که خندان است و زره‌اش از اعتمادبه‌نفس.", "A smiling giant whose armor is pure confidence."),
    ("Yachiru Kusajishi", "یاچیرو کوساجیشی", "enrage", 38, "کوچک و صورتی‌موی است و آن‌قدر بی‌خیال که ترسناک می‌شود.", "Small and pink-haired, so carefree it becomes frightening."),
    ("Rose Otoribashi", "رز اوتوریباشی", "dodge", 41, "ریتم می‌زند و تو هر بار یک ضرب عقب‌تری.", "He keeps a rhythm and you are always one beat behind."),
    ("Mashiro Kuna", "ماشیرو کونا", "enrage", 45, "از کودکی‌اش بلندتر داد می‌زند و از ماسکش تندتر می‌رسد.", "She shouts louder than a child and arrives faster than her mask."),
    ("Lisa Yadomaru", "لیسا یادومارو", "bleed", 50, "نیزه‌اش ساکت است؛ فقط کتابش را می‌خواند و می‌کُشد.", "Her spear is silent; she reads her book and kills."),
    ("Hachigen Ushoda", "هاچیگن اوشودا", "regen", 55, "سدهایش جان می‌دهند و نگه می‌دارند.", "His barriers give life and hold it."),
    ("Liltotto Lamperd", "لیلتوتو لمپرد", "decay", 61, "گرسنه‌ای که هر چه بخورد، کم می‌آورد.", "A glutton who is never full."),
    ("Candice Catnipp", "کندیس کتنیپ", "burn", 67, "آذرخش را با خنده پرتاب می‌کند و بعد دنبال بعدی‌اش می‌گردد.", "She throws lightning with a laugh and looks for the next target."),
    ("Giselle Gewelle", "ژیزل گوله", "poison", 73, "مرده‌ها را به صف می‌کند و سربازهایش خنده‌شان می‌گیرد.", "She lines up the dead, and her soldiers seem to smile."),
    ("Bazz-B", "بز-بی", "burn", 76, "انگشت‌هایش جرقه می‌زنند و صبرش از جرقه‌ها هم کوتاه‌تر است.", "His fingers spark and his patience is shorter than the sparks."),
    ("Mask de Masculine", "ماسک د ماسکولین", "dodge", 81, "پشت ماسک می‌چرخد و هیچ‌وقت همان‌جا نیست که فکر می‌کنی.", "He spins behind his mask and is never where you aim."),
    ("As Nödt", "آس نوت", "decay", 89, "ترس را کاشته و منتظر است تا میوه بدهد.", "He plants fear and waits for it to bear fruit."),
    ("Ōetsu Nimaiya", "اوئتسو نیمایا", "burn", 112, "آتش اوست که تیغه‌ها را می‌سازد؛ و اکنون خود شعله است.", "It is his fire that forges blades, and now he is the flame."),
]


def build_extra7(start):
    out = []
    for j, (en, fa, trait, lvl, e_fa, e_en) in enumerate(_EXTRA7):
        bid = f"boss_{start + j:02d}"
        out.append({"_id": bid, "boss_id": bid, "name_en": en, "name_fa": fa, "level": lvl,
                    "hp": int((2.2 * lvl + 15) * 120 * (1 + lvl / 60)), "attack": 20 + lvl * 7, "defense": 2 + lvl * 1.1,
                    "trait": trait, "epi_fa": e_fa, "epi_en": e_en})
    return out


# ---- 6) Daily themes: one small bonus per weekday (Tehran time), shown beside the happy-hour line ------------------------
# weekday (Mon=0) -> (icon, name fa, name en, multipliers). Only drop / coin / xp; Thursday and Friday already have the XP
# weekend bonus, so they get no XP here. Live switch: `set daily_theme_on 0`.
DAILY_THEMES = {
    0: ("🏹", "روز شکارچی", "Hunter's Monday", {"drop": 1.20}),
    1: ("🏮", "روز بازار", "Bazaar Tuesday", {"coin": 1.25}),
    2: ("📚", "روز آکادمی", "Academy Wednesday", {"xp": 1.15}),
    3: ("🌙", "پنجشنبه‌ی گنج", "Treasure Thursday", {"drop": 1.10, "coin": 1.10}),
    4: ("🎐", "جمعه‌ی آرام", "Calm Friday", {"coin": 1.15}),
    5: ("💎", "شنبه‌ی غنیمت", "Loot Saturday", {"drop": 1.25}),
    6: ("🥋", "یکشنبه‌ی تمرین", "Training Sunday", {"xp": 1.20, "coin": 1.10}),
}


def daily_theme(tm_wday: int):
    """(icon, fa, en, mods) of a weekday (Mon=0)."""
    return DAILY_THEMES[int(tm_wday) % 7]


# ---- 7) Event texts (names and descriptions of the 7 new events; the rules live in data_world / data_war) ----------------
EVENT_TEXT = {
    "hunting_season": ("فصل شکار", "Hunting Season",
                       "فصل شکار هالوهاست. نخبه‌ها را بزن و به باس‌ها ضربه بزن؛ غنیمت بیشتری می‌ریزد.",
                       "The Hollow hunting season is open. Strike elites and bosses for richer loot."),
    "soul_olympics": ("المپیک ارواح", "Soul Olympics",
                      "مسابقه‌ی دوستانه‌ی تیم سرخ و تیم سفید. دوئل ببر و کلید بیاور؛ تجربه و سکه‌ی بیشتر می‌گیری.",
                      "A friendly Red vs White contest. Win duels and bring keys for extra XP and coins."),
    "dungeon_surge": ("هجوم دانجن‌ها", "Dungeon Surge",
                      "دانجن‌ها از قدرت پر شده‌اند. هر دانجن کامل امتیاز زیادی دارد و غنیمت‌ها بیشتر است.",
                      "The dungeons overflow with power. Every full clear scores big and the loot is richer."),
    "bankai_trial": ("آزمون بانکای", "Bankai Trial",
                     "رزمایش بزرگ دسته‌ها. به باس‌ها ضربه بزن، نخبه‌ها را شکست بده و در دوئل بدرخش.",
                     "A grand drill of the divisions. Hit bosses, beat elites and shine in duels."),
    "wanderers_road": ("جاده‌ی سرگردان", "Wanderer's Road",
                       "جشن مسافران. کاوش کن، کلید جمع کن و هر جا که می‌روی سکه و غنیمت بیشتری ببر.",
                       "A festival of travelers. Explore, gather keys and earn more coins and loot wherever you go."),
    "fullbring_rush": ("هجوم فول‌برینگ", "Fullbring Rush",
                       "اکسکیوشن از هر طرف می‌تازد. نخبه‌ها و دوئل‌ها امتیاز بیشتری دارند و تجربه بالا می‌رود.",
                       "Xcution charges from every side. Elites and duels score higher and XP climbs."),
    "arrancar_raid": ("یورش آرانکارها", "Arrancar Raid",
                      "آرانکارها از هوئکو موندو سرازیر شده‌اند. دانجن‌ها و نخبه‌ها را پاک کن و باس‌ها را بزن.",
                      "Arrancar pour out of Hueco Mundo. Clear dungeons and elites and strike the bosses."),
}

from data_dec08 import EVENT_TEXT8  # noqa: E402
EVENT_TEXT.update(EVENT_TEXT8)
