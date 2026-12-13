"""Mega pack: 30 dungeons, 40 world events, 150 usable items. install() adds them to the live catalogs;
main.py calls it before the handlers are imported. Ids are fixed: only append, never reorder."""

# level|fa|en|boss fa|boss en|theme fa|theme en
_DUNGEONS = """
9|چاه زمزمه‌ها|Well of Whispers|نگهبان ته چاه|Keeper Below|زمزمه|Whisper
18|باغ مه‌گرفته|Misted Orchard|باغبان بی‌صورت|Faceless Gardener|مه|Mist
24|کارگاه فانوس شکسته|Broken Lantern Works|فانوس‌بان دیوانه|Mad Lampwright|فانوس|Lantern
33|پل استخوان|Bone Bridge|غول زیر پل|Bridge Colossus|استخوان|Bone
36|کتابخانه‌ی غرق‌شده|Drowned Library|کتابدار اعماق|Deep Librarian|جوهر|Ink
41|معدن بلور خاموش|Silent Crystal Mine|قلب بلورین|Crystal Heart|بلور|Crystal
47|بازار نیمه‌شب|Midnight Bazaar|دلال سایه‌ها|Broker of Shades|سایه|Shade
53|برج ساعت زنگ‌زده|Rusted Clocktower|ساعت‌ساز ابدی|Eternal Clockmaker|چرخ‌دنده|Cog
57|تالار آینه‌ی نمک|Salt Mirror Hall|ملکه‌ی نمک|Salt Queen|نمک|Salt
62|جنگل ریشه‌های سیاه|Blackroot Wood|مادر ریشه‌ها|Root Mother|ریشه|Root
68|دژ باد سرخ|Red Wind Keep|سردار توفان|Storm Marshal|توفان|Gale
73|سرداب شمع‌های مرده|Crypt of Dead Candles|کشیش خاکستر|Ash Cleric|موم|Wax
82|گذرگاه رعد|Thunder Pass|قوچ صاعقه|Lightning Ram|رعد|Thunder
88|کویر شیشه‌ای|Glass Desert|عقرب شیشه‌ای|Glass Scorpion|شیشه|Glass
94|معبد طبل‌ها|Temple of Drums|طبال جنگ|War Drummer|طبل|Drum
102|لنگرگاه ارواح|Harbor of Spirits|ناخدای بی‌کشتی|Shipless Captain|موج|Tide
108|کوره‌ی ستاره|Star Forge|آهنگر ستارگان|Star Smith|اخگر|Ember
115|تار عنکبوت ماه|Moonweb Hollow|بافنده‌ی ماه|Moon Weaver|تار|Silk
123|قلعه‌ی زنجیر معلق|Hanging Chain Citadel|زندانبان معلق|Hanging Jailer|زنجیر|Chain
130|مرداب خواب|Marsh of Sleep|وزغ رؤیاخوار|Dream Toad|رؤیا|Dream
136|کلیسای پرهای سیاه|Black Feather Chapel|کلاغ‌شاه|Raven King|پر|Feather
148|رصدخانه‌ی وارونه|Upturned Observatory|ستاره‌خوار|Star Eater|اختر|Astral
155|دره‌ی ناقوس‌ها|Valley of Bells|ناقوس‌بان کهن|Ancient Bellkeeper|ناقوس|Bell
168|شهر بی‌صدا|The Mute City|داور سکوت|Judge of Silence|سکوت|Hush
175|آتشفشان یخی|Frozen Volcano|اژدهای دوسرشت|Twinborn Wyrm|یخ‌آتش|Frostfire
185|هزارتوی نخ سرنوشت|Fate Thread Maze|ریسنده‌ی تقدیر|Fate Spinner|تقدیر|Fate
195|تاج‌وتخت خالی|The Empty Throne|شاه غایب|Absent King|تاج|Crown
205|دریای ستارگان مرده|Sea of Dead Stars|نهنگ خلأ|Void Whale|خلأ|Void
215|دروازه‌ی سپیده‌ی آخر|Gate of the Last Dawn|نگهبان سپیده|Dawn Warden|سپیده|Dawn
230|ریشه‌ی جهان|Root of the World|نخستین خفته|The First Sleeper|ازل|Origin
"""

# en|fa|description fa|description en   (five play styles repeat in order)
_EVENTS = """
Lantern Night|شب فانوس‌ها|فانوس‌ها ارواح سرگردان را بیدار کرده‌اند.|Lanterns wake the drifting spirits.
Iron Harvest|برداشت آهنین|وقت جمع‌کردن غنیمت است.|Time to gather the spoils.
Crimson Rain|باران سرخ|دشمنان زیر باران وحشی‌ترند.|Foes grow wild in the rain.
Silent Bell|ناقوس خاموش|دانجن‌ها دهان باز کرده‌اند.|The dungeons open wide.
Duelists' Moon|ماه دوئل‌بازها|شب مبارزه‌ی تن‌به‌تن است.|A night for duels.
Ash Carnival|کارناوال خاکستر|بازار پر از سکه است.|The market spills coins.
Frost Vigil|شب‌بیداری یخ|مرزها را نگه دارید.|Hold the borders.
Thunder Hunt|شکار رعد|نخبه‌ها همه‌جا هستند.|Elites are everywhere.
Deep Descent|فرود ژرف|پاداش در اعماق است.|The reward lies deep.
Arena Fever|تب میدان|میدان‌ها شلوغ شده‌اند.|The arenas are packed.
Blue Fireflies|شب‌تاب‌های آبی|کاوش امشب پربار است.|Exploring pays tonight.
Golden Tide|مد طلایی|سکه بیشتر می‌بارد.|Coins pour in.
Hunter's Oath|سوگند شکارچی|شکار، تجربه‌ی بیشتری دارد.|The hunt teaches more.
Broken Seals|مهرهای شکسته|کلیدها ارزشمند شده‌اند.|Keys are precious now.
Banner War|جنگ پرچم‌ها|برای جبهه‌ات بجنگ.|Fight for your side.
Meteor Shards|شهاب‌سنگ|تکه‌های آسمان می‌افتند.|Pieces of sky fall.
Howling Gate|دروازه‌ی زوزه|غول‌ها پشت دروازه‌اند.|Giants wait at the gate.
Scholar's Week|هفته‌ی دانش‌پژوه|هر نبرد درسی است.|Each battle is a lesson.
Black Snow|برف سیاه|سرما دشمن را سخت می‌کند.|The cold hardens foes.
Champion's Call|فراخوان قهرمان|قهرمانان به میدان!|Champions, step up!
Spirit Fair|جشنواره‌ی ارواح|جهان جشن گرفته است.|The world celebrates.
Rift Fever|تب شکاف|شکاف‌ها باز شده‌اند.|Rifts tear open.
Old Debts|حساب‌های قدیمی|دشمنان کهنه برگشته‌اند.|Old foes return.
Vault Breakers|گنج‌شکن‌ها|خزانه‌ها بی‌دفاع‌اند.|The vaults lie open.
Blade Moon|ماه تیغ|تیغ‌ها تشنه‌اند.|Blades are thirsty.
Pilgrim Road|راه زائران|سفر کن و بیاب.|Travel and discover.
Copper Festival|جشن مس|جیب‌ها پر می‌شود.|Pockets fill up.
Nightmare Bloom|شکوفه‌ی کابوس|گل‌های کابوس باز شده‌اند.|Nightmare flowers open.
Titan Stir|جنبش غول‌ها|زمین می‌لرزد.|The ground shakes.
Dawn Parade|رژه‌ی سپیده|صبح پیروزی نزدیک است.|Victory's morning nears.
Ghost Caravan|کاروان اشباح|کاروان را دنبال کن.|Follow the caravan.
Storm Forge|کوره‌ی توفان|توفان غنیمت می‌سازد.|The storm forges loot.
Red Lotus|نیلوفر سرخ|خطر و پاداش دوچندان.|More danger, more reward.
Hollow Echoes|پژواک تهی|صداها از زیر زمین می‌آیند.|Voices rise from below.
Twin Suns|دو خورشید|گرما همه را بی‌تاب کرده.|The heat drives all mad.
Merchant Moon|ماه بازرگان|داد و ستد رونق دارد.|Trade is booming.
Wild Surge|خیزش وحشی|طبیعت طغیان کرده.|The wild rebels.
Star Trial|آزمون ستاره|لیاقتت را نشان بده.|Prove your worth.
Last Watch|آخرین نگهبانی|تا سپیده دوام بیاور.|Last until dawn.
World's Breath|دم جهان|جهان نفس تازه می‌کشد.|The world breathes anew.
"""

# icon, points, (enemy, drop, xp, coin), win (threat, stability), lose
_STYLES = [
    ("🏮", {"explore": 3, "pve_win": 1, "key": 2}, (1.00, 1.25, 1.15, 1.20), (0.0, 10.0), (3.0, -6.0)),
    ("⚔️", {"pve_win": 2, "elite_win": 3, "key": 1}, (1.20, 1.30, 1.20, 1.00), (-9.0, 5.0), (7.0, -5.0)),
    ("🐉", {"boss_hit": 3, "elite_win": 2, "pve_win": 1, "key": 1}, (1.25, 1.20, 1.35, 1.05), (-10.0, 8.0), (8.0, -8.0)),
    ("🗝️", {"dungeon_clear": 6, "pve_win": 1, "key": 3}, (1.15, 1.40, 1.20, 1.00), (-8.0, 6.0), (6.0, -6.0)),
    ("🤺", {"pvp_win": 4, "pve_win": 1, "key": 1}, (1.00, 1.10, 1.25, 1.30), (-4.0, 10.0), (3.0, -6.0)),
]

# (group, effect, rarity, price, names as en|fa)
_ITEMS = [
 ("potion", {"type": "buff", "stat": "dmg", "pct": 0.06, "minutes": 45}, "Uncommon", 400, "Ember Draught|جرعه‌ی اخگر,Wolf Pepper|فلفل گرگ,Red Flint|چخماق سرخ,War Plum|آلوی جنگ,Spark Tonic|شربت جرقه,Tiger Balm Seal|مرهم ببر,Iron Ginger|زنجبیل آهنین,Battle Incense|عود نبرد,Crimson Tea Leaf|برگ چای ارغوانی,Horn Powder|گرد شاخ,Drumbeat Candy|نقل طبل,Falcon Feather Charm|طلسم پر شاهین,Sun Salt|نمک خورشید"),
 ("potion", {"type": "buff", "stat": "dmg", "pct": 0.12, "minutes": 60}, "Epic", 1800, "Comet Elixir|اکسیر دنباله‌دار,Dragon Marrow|مغز اژدها,Storm Heart|قلب توفان,Meteor Honey|عسل شهاب,Warlord's Cup|جام سردار,Scarlet Comet Oil|روغن ستاره‌ی سرخ,Lion Ember|اخگر شیر,Thunder Seed|دانه‌ی رعد,Blood Orange Star|نارنج ستاره,Giant's Spice|ادویه‌ی غول,Phoenix Pollen|گرده‌ی ققنوس,Obsidian Edge Oil|روغن تیغ ابسیدین"),
 ("potion", {"type": "buff", "stat": "def", "pct": 0.07, "minutes": 45}, "Uncommon", 400, "Turtle Broth|سوپ لاک‌پشت,Clay Ward|حرز گِلی,Moss Bandage|نوار خزه,River Stone|سنگ رودخانه,Oak Sap|شیره‌ی بلوط,Pearl Dust|گرد مروارید,Reed Armor Knot|گره‌ی زره نی,Quiet Lotus|نیلوفر آرام,Bark Tonic|دم‌کرده‌ی پوست درخت,Shell Amulet|طلسم صدف,Salt Ring Chalk|گچ حلقه‌ی نمک,Wool Charm|طلسم پشمی,Copper Ward|حرز مسی"),
 ("potion", {"type": "buff", "stat": "def", "pct": 0.13, "minutes": 75}, "Epic", 2000, "Mountain Heart|قلب کوه,Titan Resin|صمغ غول,Aegis Water|آب سپر,Glacier Milk|شیر یخچال,Bastion Seal|مهر دژ,Ancient Tortoise Shard|تکه‌ی سنگ‌پشت کهن,Iron Orchid|ارکیده‌ی آهنین,Sentinel Oil|روغن نگهبان,Granite Honey|عسل خارا,Moonsteel Filings|براده‌ی پولاد ماه,Deep Anchor Charm|طلسم لنگر ژرف,Wall Song Scroll|طومار سرود دیوار"),
 ("potion", {"type": "buff", "stat": "crit", "pct": 0.05, "minutes": 45}, "Rare", 900, "Owl Drop|قطره‌ی جغد,Needle Mint|نعنای سوزنی,Glass Eye Bead|مهره‌ی چشم شیشه‌ای,Cat Whisker Charm|طلسم سبیل گربه,Lucky Knot|گره‌ی بخت,Archer's Resin|صمغ کمانگیر,Silver Pin|سنجاق نقره,Focus Incense|عود تمرکز,Hawk Seed|دانه‌ی قوش,Sharp Frost Chip|خرده‌یخ تیز"),
 ("potion", {"type": "buff", "stat": "crit", "pct": 0.10, "minutes": 60}, "Legendary", 4500, "Fate Needle|سوزن تقدیر,Third Eye Nectar|شهد چشم سوم,Eclipse Lens|عدسی خسوف,Perfect Moment Sand|شن لحظه‌ی ناب,Serpent Sight|دید مار,Star Compass Dew|شبنم قطب‌نمای اختر,Kingfisher Plume|پر مرغ ماهی‌خوار,Zero Point Pearl|مروارید نقطه‌ی صفر,Oracle Ash|خاکستر پیشگو,Razor Moonbeam|پرتو تیغ ماه"),
 ("potion", {"type": "buff", "stat": "xp", "pct": 0.10, "minutes": 60}, "Rare", 1200, "Student's Ink|جوهر شاگرد,Memory Fig|انجیر حافظه,Teacher's Tea|چای استاد,Lesson Candle|شمع درس,Wisdom Walnut|گردوی خرد,Echo Quill|قلم پژواک,Scholar Incense|عود دانا,Bright Plum|آلوی روشن,Page Charm|طلسم برگه,Dawn Coffee|قهوه‌ی سپیده"),
 ("potion", {"type": "buff", "stat": "xp", "pct": 0.20, "minutes": 90}, "Legendary", 5000, "Sage Nectar|شهد فرزانه,Thousand Day Incense|عود هزار روز,Hourglass Wine|شربت ساعت شنی,Ancestor Lamp|چراغ نیاکان,Mind Lotus|نیلوفر ذهن,Comet Manuscript|دست‌نویس دنباله‌دار,Deep Memory Pearl|مروارید یاد ژرف,Master's Whisper|نجوای استاد,Infinite Scroll Oil|روغن طومار بی‌پایان,Rising Sun Fruit|میوه‌ی خورشید نو"),
 ("potion", {"type": "buff", "stat": "drop", "pct": 0.12, "minutes": 60}, "Epic", 2500, "Four Leaf Jade|یشم چهارپر,Magpie Feather|پر زاغ,Treasure Moth|شاپرک گنج,Miner's Lantern Oil|روغن فانوس معدن,Gold Sniffer Herb|گیاه زرجو,Fortune Coin|سکه‌ی اقبال,Scavenger's Map|نقشه‌ی گنج‌گرد,Glitter Clover|شبدر براق,Pirate Sugar|قند دزد دریایی,Rabbit Bell|زنگوله‌ی خرگوش,Vault Perfume|عطر خزانه,Wishing Pebble|ریگ آرزو,Comb of Plenty|شانه‌ی فراوانی,Lucky Koi Scale|پولک ماهی بخت,Rainbow Husk|پوسته‌ی رنگین‌کمان"),
 ("potion", {"type": "konpaku", "minutes": 75}, "Epic", 3000, "Second Breath|نفس دوم,Paper Double|همزاد کاغذی,Soul Knot|گره‌ی روح,Returning Lantern|فانوس بازگشت,Mercy Thread|نخ رحمت,Straw Guardian|نگهبان حصیری,Echo Heart|قلب پژواک,Last Ember|واپسین اخگر,Twin Bead|مهره‌ی دوقلو,Phoenix Down Pouch|کیسه‌ی پر ققنوس,Spare Shadow|سایه‌ی یدک,Life Seal|مهر جان,Stubborn Root|ریشه‌ی سرسخت,Dawn Promise|پیمان سپیده,Undying Wick|فتیله‌ی نامیرا"),
 ("potion", {"type": "reiatsu", "pct": 45}, "Rare", 800, "Azure Sip|جرعه‌ی لاجورد,Spirit Melon|هندوانه‌ی روح,Calm Spring Water|آب چشمه‌ی آرام,Blue Lotus Syrup|شربت نیلوفر آبی,Cloud Bun|نان ابر,Sky Mint|نعنای آسمان,Deep Well Flask|قمقمه‌ی چاه ژرف,Star Milk|شیر ستاره,Breeze Candy|نقل نسیم,Sapphire Jelly|ژله‌ی یاقوت کبود"),
 ("book", {"type": "xp", "amount": 1500}, "Epic", 4000, "Wanderer's Diary|دفتر رهگرد,Siege Chronicle|وقایع محاصره,Hunter's Notes|یادداشت شکارچی,Old Duel Records|سیاهه‌ی دوئل‌های کهن,Cartographer's Atlas|اطلس نقشه‌کش,Monster Almanac|سالنامه‌ی هیولاها,War Poet's Ledger|دفتر جنگ‌نگار,Lost Lecture|درس گمشده,Hermit's Tablet|لوح گوشه‌نشین,Star Charts|نقشه‌ی اختران"),
 ("book", {"type": "bond", "amount": 45}, "Epic", 4000, "Whetstone of Trust|سنگ تیزکن اعتماد,Sword Oath Tablet|لوح سوگند تیغ,Quiet Meditation Mat|زیرانداز مراقبه,Hilt Ribbon|روبان دسته‌ی تیغ,Camellia Blade Oil|روغن گل کاملیا,Inner Voice Shell|صدف ندای درون,Two Souls Knot|گره‌ی دو روح,Sheath Charm|طلسم غلاف,Night Vigil Candle|شمع شب‌زنده‌داری,Mirror of Resolve|آینه‌ی اراده"),
]

DIFF_NAMES = ["normal", "hard", "nightmare", "abyss", "legendary"]


def _rows(text):
    return [r.split("|") for r in text.strip().splitlines()]


def item_specs():
    out = []
    for cat, eff, rar, price, names in _ITEMS:
        for pair in names.split(","):
            en, fa = pair.split("|")
            out.append((cat, dict(eff), rar, price, en, fa))
    return out


def _describe(e):
    t = e["type"]
    if t == "buff":
        fa = {"dmg": "آسیب", "def": "دفاع", "crit": "شانس کریتیکال", "xp": "تجربه", "drop": "نرخ دراپ"}[e["stat"]]
        p = round(e["pct"] * 100)
        return f"+{p}% {e['stat']} for {e['minutes']} min.", f"+{p}٪ {fa} تا {e['minutes']} دقیقه."
    if t == "konpaku":
        return f"One extra duel life for {e['minutes']} min.", f"یک جان اضافه در دوئل تا {e['minutes']} دقیقه."
    if t == "reiatsu":
        return f"Restores {e['pct']}% reiatsu.", f"{e['pct']}٪ ریاتسو را برمی‌گرداند."
    if t == "xp":
        return f"Grants {e['amount']} XP.", f"{e['amount']} تجربه می‌دهد."
    return f"+{e['amount']} blade bond.", f"+{e['amount']} پیوند با تیغه."


def item_doc(iid, cat, eff, rar, price, en, fa, desc=None, **extra):
    d_en, d_fa = desc or _describe(eff)
    return {"_id": iid, "item_id": iid, "category": cat, "subtype": cat, "name_en": en, "name_fa": fa,
            "desc_en": d_en, "desc_fa": d_fa, "rarity": rar, "stats": {}, "effect": eff, "slot": None, "level_req": 1,
            "base_price": price, "sell_price": int(price * 0.4), "tradeable": True, "stack_max": 99, "p7": True, **extra}


def _add_dungeons():
    import data_crafting as C
    import data_items as I
    import data_races as R
    from data_weapons import PRICE, RARITIES
    for n, (lvl, fa, en, bfa, ben, tfa, ten) in enumerate(_rows(_DUNGEONS), 1):
        did, level = f"mp_{n:02d}", int(lvl)
        R.DUNGEONS[did] = {"fa": fa, "en": en, "level": level, "stages": min(10, 3 + level // 28)}
        R.DUNGEON_ENEMIES[did] = {"race": None, "boss": (bfa, ben), "enemies": [
            (f"پرسه‌گرد {tfa}", f"{ten} Prowler"), (f"شکارچی {tfa}", f"{ten} Stalker"), (f"نگهبان {tfa}", f"{ten} Warden")]}
        for ids in (I.DUNGEON_IDS, C.DUNGEON_IDS):
            if did not in ids:
                ids.append(did)
        C._KEY_COST_K[did] = max(1, level // 8)
        for i, diff in enumerate(DIFF_NAMES):
            rar = RARITIES[min(5, 1 + i)]
            iid = f"it_mk{n:02d}{i}"
            x = item_doc(iid, "key", {"type": "key", "dungeon": did, "diff": diff}, rar, max(5, int(PRICE[rar] / 3)),
                         f"{en} Key ({diff})", f"کلید {fa} ({R.DIFF_FA[diff]})",
                         desc=(f"Opens {en} on {diff}.", f"ورود به {fa} در سختی {R.DIFF_FA[diff]}."), tradeable=False)
            I.ITEMS.append(x)
            I.ALL[iid] = x
    ordered = sorted(R.DUNGEONS.items(), key=lambda kv: kv[1]["level"])
    R.DUNGEONS.clear()  # in place: other modules hold this same dict
    R.DUNGEONS.update(ordered)


def _add_events():
    import data_war as WR
    import data_world as W
    from i18n import LOCALES
    war_base = next(iter(WR.WARS.values()))
    for n, (en, fa, d_fa, d_en) in enumerate(_rows(_EVENTS)):
        kind = f"mpe_{n + 1:02d}"
        icon, pts, mods, win, lose = _STYLES[n % len(_STYLES)]
        W.EVENTS[kind] = {"icon": icon, "pts": dict(pts), "locs": None, "mod_locs": None, "core": 1.5,
                          "mods": dict(zip(("enemy", "drop", "xp", "coin"), mods)),
                          "win": dict(zip(("threat", "stability"), win)), "lose": dict(zip(("threat", "stability"), lose))}
        if kind not in W.EVENT_KINDS:
            W.EVENT_KINDS.append(kind)
        WR.WARS[kind] = war_base
        WR.WAR_STORY[kind] = (d_fa, d_en)
        LOCALES["fa"][f"ev_{kind}_name"], LOCALES["fa"][f"ev_{kind}_desc"] = fa, d_fa
        LOCALES["en"][f"ev_{kind}_name"], LOCALES["en"][f"ev_{kind}_desc"] = en, d_en


def _add_items():
    import data_items as I
    for n, (cat, eff, rar, price, en, fa) in enumerate(item_specs(), 1):
        iid = f"it_mp{n:03d}"
        x = item_doc(iid, cat, eff, rar, price, en, fa)
        I.ITEMS.append(x)
        I.ALL[iid] = x
        I.BY_RARITY[rar].append(iid)  # joins the normal random drops
        I._REST_POOL[rar].append(iid)


_done = False


def install():
    global _done
    if _done:
        return
    _add_items()
    _add_dungeons()
    _add_events()
    _done = True
