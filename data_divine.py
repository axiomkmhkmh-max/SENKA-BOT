"""Divine-tier catalogue. Items are deliberately excluded from every random drop pool.
Each core item family has twenty individually named, non-tradeable endgame pieces."""
from __future__ import annotations

CATEGORIES = (
    ("material", "مواد الهی", "Divine materials"),
    ("potion", "اکسیرهای الهی", "Divine elixirs"),
    ("armor", "زره‌های الهی", "Divine armor"),
    ("ring", "انگشترهای الهی", "Divine rings"),
    ("necklace", "گردنبندهای الهی", "Divine necklaces"),
    ("kido_card", "کارت‌های کیدو الهی", "Divine Kidō cards"),
    ("book", "کتاب‌های الهی", "Divine tomes"),
    ("evolution", "هسته‌های تکامل الهی", "Divine evolution cores"),
    ("cosmetic", "آثار ظاهری الهی", "Divine cosmetics"),
    ("relic", "یادگارهای الهی", "Divine relics"),
    ("egg", "تخم‌های روح الهی", "Divine spirit eggs"),
    ("key", "کلیدهای الهی", "Divine keys"),
    ("charm", "طلسم‌های الهی", "Divine charms"),
)
NAMES = {
    "material": [("Soul-King Fragment", "خرده‌ی شاه ارواح"), ("Three-World Ash", "خاکستر سه جهان"), ("Primordial Reishi", "ریشی نخستین"), ("Royal Bone", "استخوان سلطنتی"), ("Still-Silver Thread", "رشته‌ی نقره‌ی خاموش")],
    "potion": [("Ichor of the Sealed Throne", "ایکور تخت مهرشده"), ("Urahara's First Elixir", "نخستین اکسیر اوراهارا"), ("Royal Reiatsu Draught", "جرعه‌ی ریاتسوی سلطنتی"), ("Still-Life Tonic", "نوشداروی حیات خاموش"), ("Hōgyoku Distillate", "عصاره‌ی هوگیوکو")],
    "armor": [("Mantle of the First Gotei", "ردای گوتی نخستین"), ("Soul King's Aegis", "سپر شاه ارواح"), ("Wahrwelt Sovereign Plate", "زره فرمانروای واهرولت"), ("Muken's Last Shroud", "کفن واپسین موکن"), ("Royal Guard Vestment", "جامه‌ی گارد سلطنتی")],
     "ring": [("Almighty Signet", "انگشتر آل‌مایتی"), ("Irazusando Loop", "حلقه‌ی ایرازوساندو"), ("Three Realms Seal", "مهر سه قلمرو"), ("Reio Tear Ring", "انگشتر اشک ریو"), ("Kyoka Unseen Seal", "مهر نادیدنی کیوکا")],
    "necklace": [("Three Realms Pendant", "آویز سه قلمرو"), ("Soul Kings Chain", "زنجیر شاه ارواح"), ("Hogyoku Rosary", "تسبیح هوگیوکو"), ("Muken Reliquary", "آویز موکن"), ("Royal Reiatsu Torque", "گردنبند ریاتسوی سلطنتی")],
    "kido_card": [("Hadō of the Final Boundary", "کارت هادوی مرز نهایی"), ("Bakudō: Eternal Stillness", "باکودو: سکون ابدی"), ("Royal Kōjutsu", "کوجوتسوی سلطنتی"), ("Black Coffin: Zero Verse", "تابوت سیاه: آیه‌ی صفر"), ("Hadō of the Severed Sky", "هادوی آسمان شکافته")],
    "book": [("The Royal Institute Codex", "رمزنامه‌ی مؤسسه‌ی سلطنتی"), ("Forbidden Kidō Sutra", "سوترای کیدوی ممنوعه"), ("Book of Reishi Equilibrium", "کتاب تعادل ریشی"), ("Muken's Black Archive", "بایگانی سیاه موکن"), ("The Unwritten Zanpakutō", "زانپاکتوی نانوشته")],
    "evolution": [("Core of the Boundless Hollow", "هسته‌ی هالوی بی‌کران"), ("Vasto Sovereign Heart", "قلب فرمانروای واستو"), ("Royal Quincy Crest", "نشان کوئینسی سلطنتی"), ("Hōgyoku Seed", "بذر هوگیوکو"), ("First Blade Essence", "جوهره‌ی تیغه‌ی نخستین")],
    "cosmetic": [("Crown of the Silent Palace", "تاج کاخ خاموش"), ("Ashen Royal Aura", "هاله‌ی سلطنتی خاکستری"), ("Garganta of White Stars", "گارگانتای ستارگان سپید"), ("First Gotei Standard", "پرچم گوتی نخستین"), ("Reio's Eclipse Trail", "رد خسوف ریو")],
    "relic": [("Heart of the Soul King", "قلب پادشاه ارواح"), ("The Almighty's Blind Spot", "نقطه‌ی کور آل‌مایتی"), ("Balance of Three Worlds", "تعادل سه جهان"), ("Throne Beyond Time", "تخت فراتر از زمان"), ("The First Sin", "نخستین گناه")],
    "egg": [("Primordial Mod Soul Egg", "تخم مودسول نخستین"), ("Royal Phoenix Egg", "تخم ققنوس سلطنتی"), ("Vasto Spirit Egg", "تخم روح واستو"), ("Twin-Reishi Egg", "تخم ریشی دوقلو"), ("Heavenly Beast Egg", "تخم جانور آسمانی")],
    "key": [("Key of the Zero Division", "کلید لشکر صفر"), ("Muken's Last Key", "آخرین کلید موکن"), ("Wahrwelt Gate Key", "کلید دروازه‌ی واهرولت"), ("Hell's Ninth Seal Key", "کلید مهر نهم جهنم"), ("Key of the First Gotei", "کلید گوتی نخستین")],
    "charm": [("Charm of Absolute Resolve", "طلسم اراده‌ی مطلق"), ("Hollow King's Fang", "نیش پادشاه هالو"), ("Quincy Star Medallion", "مدال ستاره‌ی کوئینسی"), ("Zanpakutō Soul Knot", "گره روح زانپاکتو"), ("Urahara's Impossible Token", "نشان ناممکن اوراهارا")],
}
SUFFIX = [("of the First Dawn", "سپیده‌ی نخست"), ("of the Three Realms", "سه قلمرو"), ("of Stillness", "سکون"), ("of the Final Cycle", "چرخه‌ی واپسین")]

def _make(category: str, index: int) -> dict:
    en, fa = NAMES[category][index % len(NAMES[category])]
    se, sf = SUFFIX[index // len(NAMES[category])]
    n = index + 1
    en = en if index < len(NAMES[category]) else f"{en} {se}"
    fa = fa if index < len(NAMES[category]) else f"{fa} {sf}"
    power = 1 + index
    stats = {}
    effect = {}
    slot = None
    subtype = category
    if category == "material":
        kind = ("reishi", "spirit", "hard")[index % 3]
        effect = {"type": "mat", "kind": ("reishi", "thread", "ore")[index % 3], "group": kind}
    elif category == "potion":
        stat = ("dmg", "def", "crit")[index % 3]
        effect = {"type": "buff", "stat": stat, "pct": round(.18 + .01 * (index % 8), 3), "minutes": 60}
    elif category == "armor":
        slot, stats = "armor", {"def": 220 + 18 * index}
    elif category in ("ring", "necklace"):
        slot, subtype = "accessory", category
        stats = {"stat": ("zanjutsu", "kido", "hakuda", "hoho", "reiatsu")[index % 5], "bonus": 90 + 8 * index}
    elif category == "kido_card":
        effect = {"type": "kido", "branch": "had" if index % 2 == 0 else "bak", "num": (index % 99) + 1}
    elif category == "book":
        effect = {"type": "buff", "stat": ("dmg", "def", "crit")[index % 3], "pct": .20 + .01 * (index % 6), "minutes": 90}
    elif category == "evolution":
        effect = {"type": "evo", "kind": ("hollow", "shinigami", "quincy", "arrancar", "fullbringer")[index % 5]}
    elif category == "cosmetic":
        effect = {"type": "cosmetic", "slot": ("aura", "trail", "banner")[index % 3], "icon": ("✧", "◇", "♜")[index % 3], "fame": 100 + 10 * index}
    elif category == "relic":
        effect = {"type": "relic", "kind": ("dmg", "def", "crit", "regen", "drop")[index % 5], "loc": None, "v": round(.12 + .01 * (index % 8), 3)}
    elif category == "egg":
        effect = {"type": "pet", "tier": 5}
    elif category == "key":
        effect = {"type": "key", "dungeon": ("soulking_heart", "beyond_reioukyuu", "wahrwelt", "hell_ninth_gate", "first_gotei")[index % 5], "diff": "legendary"}
    elif category == "charm":
        effect = {"type": "buff", "stat": ("dmg", "def", "crit")[index % 3], "pct": .22 + .01 * (index % 5), "minutes": 90}
    power_names = [
        ("Royal Pressure", "فشار سلطنتی"), ("Soul Equilibrium", "تعادل ارواح"),
        ("Fate Fracture", "شکافت سرنوشت"), ("Unbroken Cycle", "چرخه‌ی نشکسته"),
        ("Reishi Dominion", "سلطه‌ی ریشی"),
    ]
    pn_en, pn_fa = power_names[index % len(power_names)]
    desc_fa = f"رده‌ی الهی؛ {pn_fa}. اثر پایه: {effect.get('stat', effect.get('kind', 'قدرت ویژه'))}. این اثر فقط در چارچوب سیستم مربوط به همین نوع آیتم اعمال می‌شود."
    desc_en = f"Divine tier; {pn_en}. Base effect: {effect.get('stat', effect.get('kind', 'unique power'))}. This effect is resolved by the item's native system."
    return {
        "_id": f"it_div_{category}_{n:02d}", "item_id": f"it_div_{category}_{n:02d}",
        "category": "accessory" if category in ("ring", "necklace") else category, "subtype": subtype,
        "name_en": f"{en} · Divine", "name_fa": f"{fa} · الهی",
        "desc_en": desc_en, "desc_fa": desc_fa, "rarity": "Divine",
        "stats": stats, "effect": effect, "slot": slot, "level_req": 250 + index * 2,
        "base_price": 5_000_000 + index * 500_000, "sell_price": 0,
        "tradeable": False, "stack_max": 1 if slot or category in ("relic", "cosmetic") else 99,
        "special": True, "divine_power": {"id": f"div_{category}_{n:02d}", "name_en": pn_en, "name_fa": pn_fa,
            "rank": n, "cooldown": max(3, 10 - index // 3), "value": round(.10 + index * .005, 3)}
    }

DIVINE_ITEMS = [_make(cat, i) for cat, *_ in CATEGORIES for i in range(20)]
DIVINE_BY_ID = {x["_id"]: x for x in DIVINE_ITEMS}
DIVINE_BY_CATEGORY = {cat: [x for x in DIVINE_ITEMS if x["subtype"] == cat or x["category"] == cat] for cat, *_ in CATEGORIES}
assert len(DIVINE_ITEMS) == 260
assert len(DIVINE_BY_ID) == len(DIVINE_ITEMS)
assert all(sum((x["subtype"] == cat) if cat in ("ring", "necklace") else (x["category"] == cat) for x in DIVINE_ITEMS) == 20 for cat, *_ in CATEGORIES)
