"""Divine tier (Dec 19): 180 items, 20 for each of nine kinds (potion, book, charm, egg, relic, cosmetic, material, ring, necklace).

"Divine" is a real colour ABOVE Mythic (rarity string "Divine"). Old code only knew six colours, so dec27_divine.install() first adds
"Divine" to the shared colour tables (names, icons, multipliers) and only then registers the items; data_wish got its own seventh entry.
Items are special=True (never in a random pool) and tradeable=False. Every effect type is one the bag already handles, so no new rules
are needed. They are far stronger than the ten Mythic items and come only from the hardest content (odds: dec27_divine.py).
Ids: it_d001..it_d140 (bag items) and ac_d01..ac_d40 (rings / necklaces); no old id moves. Pure data, no I/O.
"""

_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
RARITY = "Divine"
RARITY_FA = "الهی"
RARITY_ICON = "🌌"


def _fa(n):
    return str(n).translate(_FA_DIGITS)


def _pct(x):
    return f"{x * 100:g}"


# (en, fa): the name of item i of every kind is "<epithet> <noun>" (en) / "<noun> <epithet>" (fa)
EPITHETS = [
    ("Soul King's", "شاه ارواح"), ("Zero Division's", "گروهان صفر"), ("Sōkyoku's", "سوکیوکو"), ("Dangai's", "دنگای"),
    ("Muken's", "موکن"), ("Hōgyoku's", "هوگیوکو"), ("Royal Palace's", "کاخ سلطنتی"), ("Hueco Mundo's", "هوئکو موندو"),
    ("Seireitei's", "سیرایتی"), ("Quincy King's", "شاه کوئینسی"), ("Primordial", "ازلی"), ("Eternal", "جاودان"),
    ("Celestial", "سماوی"), ("Sacred", "مقدس"), ("Boundless", "بی‌کران"), ("Heavenly", "آسمانی"),
    ("Final", "نهایی"), ("Forgotten", "فراموش‌شده"), ("Unbroken", "نشکسته"), ("Last", "واپسین"),
]
NOUNS = {
    "potion": [("Elixir", "اکسیر"), ("Draught", "معجون")], "book": [("Grimoire", "طومار"), ("Codex", "کتاب")],
    "charm": [("Charm", "طلسم"), ("Talisman", "تعویذ")], "egg": [("Spirit Egg", "تخم روحی"), ("Royal Egg", "تخم سلطنتی")],
    "relic": [("Relic", "یادگار"), ("Seal", "مهر")], "cosmetic": [("Halo", "هاله"), ("Aura", "اورا")],
    "material": [("Reishi Crystal", "کریستال ریشی"), ("Reishi Shard", "پاره‌ی ریشی")],
    "ring": [("Ring", "حلقه"), ("Band", "باند")], "necklace": [("Pendant", "آویز"), ("Amulet", "گردنبند")],
}
WORDS = {"dmg": ("damage", "آسیب"), "def": ("defense", "دفاع"), "crit": ("crit chance", "شانس کریتیکال"), "xp": ("XP", "تجربه"),
         "drop": ("drop rate", "نرخ دراپ"), "hunt": ("hunting", "شکار"), "regen": ("regeneration", "بازسازی"),
         "coin": ("coins", "سکه"), "calm": ("calm", "آرامش"), "stab": ("stability", "پایداری")}
STAT_FA = {"zanjutsu": "زنجوتسو", "kido": "کیدو", "hakuda": "هاکودا", "hoho": "هوهو", "reiatsu": "ریاتسو"}
PRICE = {"potion": 60000, "book": 80000, "charm": 70000, "egg": 120000, "relic": 150000, "cosmetic": 120000, "material": 90000,
         "ring": 300000, "necklace": 300000}


def _name(kind, i):
    noun, ep = NOUNS[kind][i % 2], EPITHETS[i]
    return f"{ep[0]} {noun[0]}", f"{noun[1]} {ep[1]}"


def _item(iid, cat, sub, kind, i, d_en, d_fa, eff=None, stats=None, slot=None, lvl=1, stack=99):
    en, fa = _name(kind, i)
    price = PRICE[kind]
    return {"_id": iid, "item_id": iid, "category": cat, "subtype": sub, "name_en": en, "name_fa": fa,
            "desc_en": d_en + " Divine tier.", "desc_fa": d_fa + " رده‌ی الهی.", "rarity": RARITY, "stats": stats or {},
            "effect": eff, "slot": slot, "level_req": lvl, "base_price": price, "sell_price": int(price * 0.4), "tradeable": False,
            "stack_max": stack, "special": True, "divine": True, "tier_en": "Divine", "tier_fa": "الهی"}


_n = 0


def _next():
    global _n
    _n += 1
    return f"it_d{_n:03d}"


_BUFF = [("dmg", 0.25), ("def", 0.25), ("crit", 0.17), ("xp", 0.40), ("drop", 0.35)]


def _buff(kind, cat, i, minutes, scale, lvl, ni=None):
    stat, pct = _BUFF[i % 5]
    pct = round(pct * scale, 3)
    w = WORDS[stat]
    return _item(_next(), cat, cat, kind, i if ni is None else ni, f"+{_pct(pct)}% {w[0]} for {minutes} min. Needs level {lvl}.",
                 f"+{_fa(_pct(pct))}٪ {w[1]} تا {_fa(minutes)} دقیقه. نیازمند لول {_fa(lvl)}.",
                 eff={"type": "buff", "stat": stat, "pct": pct, "minutes": minutes}, lvl=lvl)


POTIONS = []
for _i in range(20):
    if _i < 2:
        POTIONS.append(_item(_next(), "potion", "potion", "potion", _i, "Restores 100% HP. Needs level 150.",
                             "۱۰۰٪ جان را بازمی‌گرداند. نیازمند لول ۱۵۰.", eff={"type": "hp", "pct": 100}, lvl=150))
    elif _i < 4:
        POTIONS.append(_item(_next(), "potion", "potion", "potion", _i, "Restores 100% reiatsu. Needs level 150.",
                             "۱۰۰٪ ریاتسو را بازمی‌گرداند. نیازمند لول ۱۵۰.", eff={"type": "reiatsu", "pct": 100}, lvl=150))
    else:
        POTIONS.append(_buff("potion", "potion", _i - 4, 180, 1.0, 150, ni=_i))

BOOKS = []
for _i in range(20):
    _k, _j = _i % 3, _i // 3
    if _k == 0:
        _a = 1_000_000 + 250_000 * _j
        BOOKS.append(_item(_next(), "book", "book", "book", _i, f"Instant XP: {_a:,}. Needs level 150.",
                           f"تجربه‌ی فوری: {_fa(format(_a, ','))}. نیازمند لول ۱۵۰.", eff={"type": "xp", "amount": _a}, lvl=150))
    elif _k == 1:
        _a = 400 + 40 * _j
        BOOKS.append(_item(_next(), "book", "book", "book", _i, f"+{_a} bond with your blade. Needs level 150.",
                           f"+{_fa(_a)} پیوند با تیغه‌ات. نیازمند لول ۱۵۰.", eff={"type": "bond", "amount": _a}, lvl=150))
    else:
        _br = "had" if _j % 2 == 0 else "bak"
        _bn = ("Hadō", "هادو") if _br == "had" else ("Bakudō", "باکودو")
        BOOKS.append(_item(_next(), "book", "book", "book", _i, f"Teaches an unknown {_bn[0]} (up to No. 99). Needs level 150.",
                           f"یک {_bn[1]} ناشناخته می‌آموزد (تا شماره ۹۹). نیازمند لول ۱۵۰.",
                           eff={"type": "kido_book", "branch": _br, "cap": 99}, lvl=150))

CHARMS = [_buff("charm", "charm", _i, 240, 1.2, 150) for _i in range(20)]

EGGS = [_item(_next(), "egg", "egg", "egg", _i, "Hatches a companion of the highest grade (★8).",
              "همراهی در بالاترین درجه (★۸) از آن بیرون می‌آید.", eff={"type": "pet", "tier": 7}) for _i in range(20)]

_REL = {"dmg": 0.10, "def": 0.10, "crit": 0.06, "xp": 0.22, "drop": 0.18, "hunt": 0.14, "regen": 0.012, "coin": 0.20, "calm": 0.60,
        "stab": 0.08}
RELICS = []
for _i in range(20):
    _kind = list(_REL)[_i % 10]
    _v = round(_REL[_kind] * (1.0 if _i < 10 else 1.3), 4)
    RELICS.append(_item(_next(), "relic", "relic", "relic", _i, f"An old power that answers when attuned: a huge boost to {WORDS[_kind][0]}.",
                        f"قدرتی کهن که با هم‌سازی بیدار می‌شود: افزایش عظیم {WORDS[_kind][1]}.",
                        eff={"type": "relic", "kind": _kind, "loc": None, "v": _v}, lvl=100))

_ICONS = ["🌌", "👑", "☄️", "🔱", "🌠", "⚜️", "🌕", "🔆", "💠", "🪽"]
COSMETICS = [_item(_next(), "cosmetic", "cosmetic", "cosmetic", _i, f"A halo that shines beside your name. Fame +{10 + _i}.",
                   f"هاله‌ای که کنار نامت می‌درخشد. شهرت +{_fa(10 + _i)}.",
                   eff={"type": "cosmetic", "slot": "aura", "icon": _ICONS[_i % 10], "fame": 10 + _i}, stack=1) for _i in range(20)]

MATERIALS = [_item(_next(), "material", "material", "material", _i, "Crafting material of the reishi group, of the highest grade.",
                   "ماده‌ی ساخت گروه ریشی، در بالاترین درجه.", eff={"type": "mat", "kind": "reishi", "group": "reishi"})
             for _i in range(20)]

_PAIRS = {"ring": [("zanjutsu", "reiatsu"), ("hakuda", "zanjutsu"), ("reiatsu", "kido"), ("hoho", "hakuda"), ("kido", "reiatsu")],
          "necklace": [("kido", "reiatsu"), ("hoho", "hakuda"), ("reiatsu", "zanjutsu"), ("hakuda", "hoho"), ("zanjutsu", "kido")]}
_m = 0


def _acc(kind, i):
    global _m
    _m += 1
    s1, s2 = _PAIRS[kind][i % 5]
    lvl = 250 + 10 * (i // 5)
    b1 = 135 + 18 * (i // 5) + 2 * (i % 5)
    b2 = int(b1 * 0.4)
    x = _item(f"ac_d{_m:02d}", "accessory", kind, kind, i, f"+{b1} {s1}, +{b2} {s2}. Needs level {lvl}.",
              f"+{_fa(b1)} {STAT_FA[s1]}، +{_fa(b2)} {STAT_FA[s2]}. نیازمند لول {_fa(lvl)}.",
              stats={"stat": s1, "bonus": b1, "stat2": s2, "bonus2": b2}, slot="accessory", lvl=lvl, stack=1)
    x["acc_group"] = "divine"
    return x


RINGS = [_acc("ring", _i) for _i in range(20)]
NECKLACES = [_acc("necklace", _i) for _i in range(20)]

DIVINE_BY_KIND = {"potion": POTIONS, "book": BOOKS, "charm": CHARMS, "egg": EGGS, "relic": RELICS, "cosmetic": COSMETICS,
                  "material": MATERIALS, "ring": RINGS, "necklace": NECKLACES}
DIVINE_ITEMS = [x for v in DIVINE_BY_KIND.values() for x in v]
DIVINE_ITEM_IDS = [x["_id"] for x in DIVINE_ITEMS]
