"""Dec 14 content, part 2: 130 new items for everybody + the admin-only Hitsugaya, Rangiku and Urahara sets (pure data, no I/O).

Every item is shaped like the ones in data_items (same keys, same effect types), so the bag, the shop, equip and the buff engine need
no change. The 130 ordinary items are tradeable and join the shared drop pool; the three Hitsugaya sets are stronger and the
Rangiku / Urahara sets a little weaker, and all of those are untradeable gifts (they never drop and never enter the shop).
"""

STAT_FA = {"zanjutsu": "زنجوتسو", "kido": "کیدو", "hakuda": "هاکودا", "hoho": "هوهو", "reiatsu": "ریاتسو"}
BUFF_FA = {"dmg": "آسیب", "def": "دفاع", "crit": "شانس کریتیکال", "drop": "نرخ دراپ", "xp": "تجربه"}
BUFF_EN = {"dmg": "damage", "def": "defense", "crit": "crit chance", "drop": "drop rate", "xp": "XP"}
RELIC_FA = {"dmg": "آسیب", "def": "دفاع", "crit": "شانس کریتیکال", "xp": "تجربه", "drop": "دراپ", "hunt": "شکار", "regen": "بازسازی", "coin": "سکه"}
RELIC_EN = {"dmg": "damage", "def": "defense", "crit": "crit chance", "xp": "XP", "drop": "drops", "hunt": "hunting", "regen": "regeneration", "coin": "coins"}

# price per rarity (base) for each category
PRICE = {"potion": {"Common": 32, "Uncommon": 100, "Rare": 380, "Epic": 1500, "Legendary": 7000, "Mythic": 30000},
         "charm": {"Common": 40, "Uncommon": 130, "Rare": 520, "Epic": 2000, "Legendary": 9000, "Mythic": 40000},
         "book": {"Common": 60, "Uncommon": 190, "Rare": 700, "Epic": 2600, "Legendary": 11000},
         "relic": {"Common": 120, "Uncommon": 400, "Rare": 1500, "Epic": 6000, "Legendary": 26000, "Mythic": 90000},
         "accessory": {"Common": 90, "Uncommon": 320, "Rare": 1300, "Epic": 5000, "Legendary": 28000, "Mythic": 120000},
         "cosmetic": {"Common": 60, "Uncommon": 250, "Rare": 1100, "Epic": 3500, "Legendary": 12000, "Mythic": 40000}}
LEVEL = {"Common": 1, "Uncommon": 5, "Rare": 15, "Epic": 30, "Legendary": 60, "Mythic": 90}

# ---- 24 potions: (rarity, en, fa, stat, pct, minutes)
POTIONS = [
    ("Common", "Soul Candy Lemon Drop", "آب‌نبات لیمویی روح", "dmg", 0.06, 30),
    ("Common", "Reishi Cooling Tonic", "تونیک خنک ریشی", "def", 0.06, 40),
    ("Common", "Rukongai Radish Tea", "چای ترب روکونگای", "xp", 0.10, 30),
    ("Common", "Lucky Lantern Oil", "روغن فانوس خوش‌شانس", "drop", 0.08, 30),
    ("Common", "Academy Canteen Broth", "آب‌گوشت کافه‌ی آکادمی", "crit", 0.02, 30),
    ("Uncommon", "Ninth Seat Sake", "ساکه‌ی کرسی نهم", "dmg", 0.08, 45),
    ("Uncommon", "Hakuda Liniment", "مرهم هاکودا", "def", 0.08, 50),
    ("Uncommon", "Scholar's Plum Wine", "شراب آلوی دانشمند", "xp", 0.12, 45),
    ("Uncommon", "Gambler's Mint", "نعنای قمارباز", "drop", 0.10, 45),
    ("Uncommon", "Eagle-Eye Drops", "قطره‌ی چشم عقاب", "crit", 0.03, 45),
    ("Rare", "Eleventh Division Bitter Brew", "دم‌کرده‌ی تلخ گروه یازدهم", "dmg", 0.10, 60),
    ("Rare", "Fourth Division Iron Syrup", "شربت آهن گروه چهارم", "def", 0.10, 60),
    ("Rare", "Captain's Study Tea", "چای مطالعه‌ی کاپیتان", "xp", 0.15, 60),
    ("Rare", "Urahara's Fortune Fizz", "نوشابه‌ی بخت اوراهارا", "drop", 0.12, 60),
    ("Rare", "Sharpshooter's Calm", "آرامش تیرانداز", "crit", 0.05, 60),
    ("Epic", "Kenpachi's Battle Broth", "آب‌گوشت نبرد کنپاچی", "dmg", 0.13, 75),
    ("Epic", "Seireitei Wall Elixir", "اکسیر دیوار سیرایتی", "def", 0.14, 75),
    ("Epic", "Soul King's Lecture Draught", "جرعه‌ی درس شاه ارواح", "xp", 0.20, 75),
    ("Epic", "Black Cat's Luck Tonic", "تونیک شانس گربه‌ی سیاه", "drop", 0.16, 75),
    ("Epic", "Hawk-Eye Elixir", "اکسیر چشم شاهین", "crit", 0.07, 75),
    ("Legendary", "Hōgyoku-Spark Elixir", "اکسیر جرقه‌ی هوگیوکو", "dmg", 0.18, 90),
    ("Legendary", "Hierro Nectar", "شهد هیه‌رو", "def", 0.18, 90),
    ("Legendary", "Elixir of the Eternal Student", "اکسیر دانش‌آموز ابدی", "xp", 0.28, 90),
    ("Legendary", "Fortune-Teller's Draught", "جرعه‌ی فال‌گیر", "drop", 0.22, 90),
]

# ---- 20 charms: (rarity, en, fa, kind, value, minutes) kind = buff stat or "konpaku"
CHARMS = [
    ("Common", "Kon Plush Keychain", "جاکلیدی عروسک کن", "dmg", 0.06, 45),
    ("Common", "Paper Crane Charm", "طلسم درنای کاغذی", "def", 0.06, 50),
    ("Common", "Academy Honour Pin", "سنجاق افتخار آکادمی", "xp", 0.10, 40),
    ("Common", "Clover Hell Butterfly", "پروانه‌ی جهنمی شبدری", "drop", 0.08, 40),
    ("Uncommon", "Sōkyoku Hill Amulet", "آویز تپه‌ی سوکیوکو", "dmg", 0.09, 60),
    ("Uncommon", "Sekkiseki Bead", "مهره‌ی سکی‌سکی", "def", 0.09, 60),
    ("Uncommon", "Library Card of Wisdom", "کارت کتابخانه‌ی خرد", "xp", 0.14, 60),
    ("Uncommon", "Stray Cat Bell", "زنگوله‌ی گربه‌ی ولگرد", "drop", 0.11, 60),
    ("Rare", "Ninth Division Press Badge", "نشان خبرنگار گروه نهم", "xp", 0.18, 75),
    ("Rare", "Konpaku Thread", "نخ کونپاکو", "konpaku", 1, 90),
    ("Rare", "Zanpakutō Cord Knot", "گره‌ی بند زانپاکتو", "dmg", 0.11, 75),
    ("Rare", "Shihōin Guard Token", "نشان نگهبان شیهوئین", "def", 0.11, 75),
    ("Epic", "Visored Warehouse Key", "کلید انبار ویزوردها", "crit", 0.08, 90),
    ("Epic", "Twin Konpaku Thread", "نخ دوقلوی کونپاکو", "konpaku", 1, 120),
    ("Epic", "Shunkō Wind Sash", "کمربند باد شونکو", "dmg", 0.15, 90),
    ("Epic", "Kuchiki Clan Seal", "مهر خاندان کوچیکی", "def", 0.15, 90),
    ("Legendary", "Royal Guard Whistle", "سوت نگهبان سلطنتی", "dmg", 0.20, 120),
    ("Legendary", "Shinigami Ancestral Talisman", "طلسم نیاکان شینیگامی", "def", 0.20, 120),
    ("Legendary", "Soul King's Blessing Scroll", "طومار برکت شاه ارواح", "xp", 0.30, 120),
    ("Legendary", "Last Konpaku Seal", "مهر آخرین کونپاکو", "konpaku", 1, 150),
]

# ---- 12 books: (rarity, en, fa, xp)
BOOKS = [
    ("Common", "Primer of Spirit Particles", "مبانی ذرات روحی", 220),
    ("Common", "Rukongai Survival Notes", "یادداشت‌های بقا در روکونگای", 260),
    ("Uncommon", "Notes on Reiatsu Control", "یادداشت‌های مهار ریاتسو", 520),
    ("Uncommon", "Hakuda Drill Manual", "دفترچه‌ی تمرین هاکودا", 600),
    ("Rare", "Shunpō Footwork Treatise", "رساله‌ی گام‌های شونپو", 1100),
    ("Rare", "Kidō Corps Handbook", "کتابچه‌ی سپاه کیدو", 1250),
    ("Epic", "Captain's Battle Journal", "دفتر خاطرات نبرد کاپیتان", 2400),
    ("Epic", "Twelfth Division Research Digest", "گزیده‌ی تحقیقات گروه دوازدهم", 2800),
    ("Legendary", "Yamamoto's Collected Lessons", "مجموعه‌ی درس‌های یاماموتو", 5200),
    ("Legendary", "Soul King Palace Archives", "بایگانی کاخ شاه ارواح", 6500),
    ("Legendary", "Hōgyoku Theory, Volume Zero", "نظریه‌ی هوگیوکو، جلد صفر", 8000),
    ("Epic", "Visored Mask Journals", "دفترهای ماسک ویزورد", 3000),
]

# ---- 28 relics: (rarity, en, fa, kind, value)
RELICS = [
    ("Common", "Old Training Sandbag", "کیسه‌ی شن تمرین کهنه", "dmg", 0.01),
    ("Common", "Spare Division Badge", "نشان یدکی گروه", "def", 0.01),
    ("Common", "Hell Butterfly Feather", "پر پروانه‌ی جهنمی", "xp", 0.03),
    ("Common", "Hollow Hunter's Pouch", "کیسه‌ی شکارچی هالو", "hunt", 0.03),
    ("Uncommon", "Tenth Seat Armband", "بازوبند کرسی دهم", "dmg", 0.015),
    ("Uncommon", "Kidō Corps Epaulet", "سردوشی سپاه کیدو", "def", 0.015),
    ("Uncommon", "Archive Index Card", "کارت فهرست بایگانی", "xp", 0.045),
    ("Uncommon", "Lucky Coin of Rukongai", "سکه‌ی شانس روکونگای", "drop", 0.04),
    ("Uncommon", "Fourth Division Salve Jar", "شیشه‌ی مرهم گروه چهارم", "regen", 0.003),
    ("Rare", "Third Seat Sword Guard", "تسوبای کرسی سوم", "dmg", 0.02),
    ("Rare", "Shōkei Shield Fragment", "تکه‌ی سپر شوکی", "def", 0.022),
    ("Rare", "Sharpshooter's Monocle", "تک‌عینک تیرانداز", "crit", 0.009),
    ("Rare", "Researcher's Field Notes", "یادداشت‌های میدانی پژوهشگر", "xp", 0.06),
    ("Rare", "Scavenger's Compass", "قطب‌نمای لاشخور", "hunt", 0.06),
    ("Rare", "Wandering Merchant's Scale", "ترازوی بازرگان دوره‌گرد", "drop", 0.06),
    ("Epic", "Lieutenant's Badge Replica", "نسخه‌ی بدلی نشان معاون", "dmg", 0.03),
    ("Epic", "Garrison Wall Brick", "آجر دیوار پادگان", "def", 0.032),
    ("Epic", "Eagle-Eye Feather", "پر چشم عقاب", "crit", 0.013),
    ("Epic", "Seireitei Scholar's Inkwell", "دوات دانشمند سیرایتی", "xp", 0.08),
    ("Epic", "Hollow Fang Trophy", "غنیمت نیش هالو", "hunt", 0.08),
    ("Epic", "Merchant Guild Seal", "مهر اتحادیه‌ی بازرگانان", "coin", 0.09),
    ("Epic", "Sōten Kisshun Dewdrop", "قطره‌ی شبنم سوتن کیشون", "regen", 0.006),
    ("Legendary", "Captain's Haori Clasp", "سگک هائوری کاپیتان", "dmg", 0.045),
    ("Legendary", "Dankū Shard", "تکه‌ی دانکو", "def", 0.045),
    ("Legendary", "Kenpachi's Eyepatch Strap", "بند چشم‌بند کنپاچی", "crit", 0.02),
    ("Legendary", "Library of the Soul King Index", "فهرست کتابخانه‌ی شاه ارواح", "xp", 0.11),
    ("Legendary", "Great Hunt Horn", "شاخ شکار بزرگ", "hunt", 0.11),
    ("Legendary", "Gold-Weave Hell Butterfly", "پروانه‌ی جهنمی زرین‌بافت", "drop", 0.12),
]

# ---- 36 accessories: (rarity, en, fa, subtype, stat, bonus, stat2, bonus2)
ACCESSORIES = [
    ("Uncommon", "Seated Officer's Ring", "انگشتر افسر کرسی‌دار", "ring", "zanjutsu", 10, None, 0),
    ("Uncommon", "Shunpō Training Anklet Chain", "زنجیر مچ‌پای شونپو", "necklace", "hoho", 11, None, 0),
    ("Uncommon", "Kidō Initiate Pendant", "آویز تازه‌کار کیدو", "necklace", "kido", 10, None, 0),
    ("Uncommon", "Brawler's Knuckle Ring", "انگشتر مشت‌زن", "ring", "hakuda", 11, None, 0),
    ("Uncommon", "Spiritual Pressure Band", "حلقه‌ی فشار روحی", "ring", "reiatsu", 10, None, 0),
    ("Uncommon", "Bronze Division Seal", "مهر برنزی گروه", "ring", "zanjutsu", 12, None, 0),
    ("Rare", "Silver Tassel Necklace", "گردنبند منگوله‌ی نقره‌ای", "necklace", "kido", 13, "hoho", 4),
    ("Rare", "Fifth Seat Signet", "انگشتر کرسی پنجم", "ring", "zanjutsu", 14, "hakuda", 4),
    ("Rare", "Wind-Walker's Pendant", "آویز باد‌گذر", "necklace", "hoho", 14, "kido", 4),
    ("Rare", "Iron-Fist Band", "حلقه‌ی مشت آهنین", "ring", "hakuda", 14, "zanjutsu", 4),
    ("Rare", "Reishi Spring Ring", "انگشتر چشمه‌ی ریشی", "ring", "reiatsu", 13, "kido", 4),
    ("Rare", "Patrol Commander Medal", "مدال فرمانده گشت", "necklace", "zanjutsu", 13, "hoho", 5),
    ("Epic", "Lieutenant's Seal Ring", "انگشتر مهر معاون", "ring", "zanjutsu", 19, "hakuda", 7),
    ("Epic", "Kidō Corps Commander's Pendant", "آویز فرمانده سپاه کیدو", "necklace", "kido", 20, "reiatsu", 7),
    ("Epic", "Onmitsukidō Tail Charm", "طلسم دم اونمیتسوکیدو", "necklace", "hoho", 21, "hakuda", 7),
    ("Epic", "Bankai Candidate Band", "حلقه‌ی نامزد بانکای", "ring", "reiatsu", 20, "zanjutsu", 7),
    ("Epic", "Visored Mask Fragment Ring", "انگشتر تکه‌ی ماسک ویزورد", "ring", "zanjutsu", 21, "reiatsu", 7),
    ("Epic", "Garganta Glass Pendant", "آویز شیشه‌ی گارگانتا", "necklace", "kido", 21, "hoho", 7),
    ("Epic", "Hollow-Hide Wristguard Chain", "زنجیر مچ‌بند پوست هالو", "necklace", "hakuda", 22, "reiatsu", 7),
    ("Epic", "Seireitei Archive Signet", "انگشتر مهر بایگانی سیرایتی", "ring", "kido", 22, "zanjutsu", 7),
    ("Legendary", "Captain's Oath Ring", "انگشتر پیمان کاپیتان", "ring", "zanjutsu", 30, "hakuda", 12),
    ("Legendary", "Soul Society Founder's Pendant", "آویز بنیان‌گذار سول‌سوسایتی", "necklace", "reiatsu", 32, "kido", 12),
    ("Legendary", "Sokyoku Flame Ring", "انگشتر شعله‌ی سوکیوکو", "ring", "kido", 31, "zanjutsu", 12),
    ("Legendary", "Shadow-Step Choker", "گردنبند گام سایه", "necklace", "hoho", 33, "hakuda", 12),
    ("Legendary", "Espada Tenth Rank Collar", "طوق رتبه‌ی دهم اسپادا", "necklace", "reiatsu", 34, "zanjutsu", 13),
    ("Legendary", "Quincy Spirit Weave Ring", "انگشتر بافت روحی کوئینسی", "ring", "kido", 34, "reiatsu", 13),
    ("Legendary", "Gotei Guard Medallion", "مدالیون نگهبان گوتی", "necklace", "zanjutsu", 35, "hoho", 13),
    ("Legendary", "Reiōkyū Palace Ring", "انگشتر کاخ ریوکیو", "ring", "hakuda", 36, "kido", 13),
    ("Legendary", "Nameless Bankai Pendant", "آویز بانکای بی‌نام", "necklace", "reiatsu", 37, "zanjutsu", 14),
    ("Legendary", "Silent Garganta Ring", "انگشتر گارگانتای خاموش", "ring", "hoho", 36, "reiatsu", 14),
    ("Legendary", "Throne of Ash Signet", "انگشتر مهر تخت خاکستر", "ring", "zanjutsu", 38, "kido", 14),
    ("Legendary", "Frozen Seireitei Locket", "قاب‌گردنبند سیرایتی یخ‌زده", "necklace", "kido", 38, "hakuda", 14),
    ("Epic", "Karakura Guardian Ring", "انگشتر نگهبان کاراکورا", "ring", "hakuda", 22, "hoho", 7),
    ("Epic", "Urahara Shop Employee Pin", "سنجاق کارمند مغازه‌ی اوراهارا", "necklace", "hoho", 20, "reiatsu", 7),
    ("Rare", "Rukongai Elder's Charm", "طلسم بزرگ روکونگای", "necklace", "reiatsu", 14, "hoho", 4),
    ("Legendary", "Hell Butterfly Queen's Brooch", "سنجاق ملکه‌ی پروانه‌های جهنم", "necklace", "kido", 39, "reiatsu", 14),
    ("Legendary", "Soul King's Palace Gate Ring", "انگشتر دروازه‌ی کاخ شاه ارواح", "ring", "reiatsu", 40, "kido", 15),
]

# ---- 10 cosmetics: (rarity, en, fa, slot, icon, fame)
COSMETICS = [
    ("Common", "Paper Lantern Trail", "رد فانوس کاغذی", "trail", "🏮", 1),
    ("Uncommon", "Cherry Petal Aura", "هاله‌ی گلبرگ گیلاس", "aura", "🌸", 2),
    ("Uncommon", "Seireitei Dawn Banner", "درفش سپیده‌ی سیرایتی", "banner", "🌅", 2),
    ("Rare", "Hell Butterfly Trail", "رد پروانه‌ی جهنمی", "trail", "🦋", 3),
    ("Rare", "Silver Moon Aura", "هاله‌ی ماه نقره‌ای", "aura", "🌙", 3),
    ("Epic", "Shunpō Afterimage Trail", "رد تصویر ماندگار شونپو", "trail", "💨", 4),
    ("Epic", "Captain's Banner of Valor", "درفش دلاوری کاپیتان", "banner", "🚩", 4),
    ("Legendary", "Bankai Flare Aura", "هاله‌ی شعله‌ی بانکای", "aura", "🔥", 5),
    ("Legendary", "Soul King's Halo", "هاله‌ی نور شاه ارواح", "aura", "🪽", 6),
    ("Legendary", "Reiōkyū Starfall Trail", "رد بارش ستاره‌ی ریوکیو", "trail", "🌠", 6),
]

# ---- admin-only sets. Row: (kind, rarity, en, fa, spec) ; spec depends on kind:
#   ring / necklace -> (stat, bonus, stat2, bonus2) ; relic -> (kind, value) ; charm / potion -> (stat, pct, minutes) ; cosmetic -> (slot, icon, fame)
TOSHIRO_SETS = {
    "toshiro_shikai": ("ست شیکای هیورین‌مارو", "Hyōrinmaru Shikai Set", [
        ("ring", "Mythic", "Hyōrinmaru Hilt Ring", "انگشتر دسته‌ی هیورین‌مارو", ("zanjutsu", 50, "kido", 18)),
        ("necklace", "Mythic", "Frozen Heavens Pendant", "آویز آسمان‌های یخ‌زده", ("kido", 52, "zanjutsu", 17)),
        ("relic", "Mythic", "Ice Dragon Scale", "فلس اژدهای یخ", ("def", 0.07)),
        ("charm", "Mythic", "Dragon's Breath Charm", "طلسم نفس اژدها", ("dmg", 0.22, 120)),
        ("cosmetic", "Mythic", "Heavenly Frost Trail", "رد یخ آسمانی", ("trail", "❄️", 8)),
    ]),
    "toshiro_daiguren": ("ست بانکای دایگورن", "Daiguren Bankai Set", [
        ("necklace", "Mythic", "Daiguren Frost Crown Chain", "زنجیر تاج یخ دایگورن", ("kido", 54, "hakuda", 18)),
        ("ring", "Mythic", "Ice Flower Ring", "انگشتر گل یخی", ("reiatsu", 50, "zanjutsu", 18)),
        ("relic", "Mythic", "Absolute Zero Core", "هسته‌ی صفر مطلق", ("dmg", 0.07)),
        ("potion", "Mythic", "Ice Lotus Elixir", "اکسیر نیلوفر یخی", ("def", 0.22, 120)),
        ("cosmetic", "Mythic", "Ice Wings Aura", "هاله‌ی بال‌های یخی", ("aura", "🧊", 8)),
    ]),
    "toshiro_captain": ("ست کاپیتان دهمین گروه", "Tenth Division Captain Set", [
        ("necklace", "Legendary", "Tenth Division Captain's Haori Pin", "سنجاق هائوری کاپیتان دهم", ("hoho", 44, "kido", 16)),
        ("ring", "Legendary", "Captain's Teal Signet", "انگشتر مهر فیروزه‌ای کاپیتان", ("zanjutsu", 44, "kido", 16)),
        ("relic", "Legendary", "Stack of Unsigned Paperwork", "پشته‌ی کاغذبازی امضا نشده", ("xp", 0.14)),
        ("charm", "Legendary", "Ten-Second Patience Charm", "طلسم صبر ده‌ثانیه‌ای", ("def", 0.22, 120)),
        ("cosmetic", "Legendary", "Captain's Armband Banner", "درفش بازوبند کاپیتان", ("banner", "🍉", 6)),
    ]),
}

RANGIKU_SET = ("ست رانگیکو ماتسوموتو (هاینکو)", "Rangiku Matsumoto (Haineko) Set", [
    ("ring", "Legendary", "Haineko Ash Tassel Ring", "انگشتر منگوله‌ی خاکستر هاینکو", ("zanjutsu", 28, "kido", 10)),
    ("necklace", "Legendary", "Rangiku's Silk Scarf of Ash", "شال ابریشمی خاکستر رانگیکو", ("kido", 30, "hoho", 10)),
    ("potion", "Epic", "Rangiku's Late-Afternoon Sake", "ساکه‌ی بعدازظهر دیر رانگیکو", ("xp", 0.22, 90)),
    ("relic", "Epic", "Pink Ash Hourglass", "ساعت شنی خاکستر صورتی", ("regen", 0.006)),
    ("cosmetic", "Epic", "Pink Ash Veil Aura", "هاله‌ی پرده‌ی خاکستر صورتی", ("aura", "🌸", 5)),
    ("charm", "Epic", "Late-Again Excuse Note", "یادداشت بهانه‌ی باز هم دیر", ("crit", 0.08, 90)),
])

URAHARA_SET = ("ست کیسوکه اوراهارا", "Kisuke Urahara Set", [
    ("ring", "Legendary", "Benihime Tassel Ring", "انگشتر منگوله‌ی بنیهیمه", ("reiatsu", 28, "kido", 11)),
    ("necklace", "Legendary", "Striped Hat of Many Secrets", "کلاه راه‌راه رازهای فراوان", ("hoho", 30, "kido", 10)),
    ("relic", "Legendary", "Urahara's Pocket Gadget", "ابزار جیبی اوراهارا", ("drop", 0.10)),
    ("relic", "Epic", "Shop Ledger of Small Debts", "دفتر حساب بدهی‌های کوچک", ("coin", 0.10)),
    ("charm", "Epic", "Gigai Soul Candy Case", "جعبه‌ی آب‌نبات روح گیگای", ("konpaku", 1, 90)),
    ("cosmetic", "Epic", "Cane-Gun Fan Banner", "درفش بادبزن عصا-تفنگ", ("banner", "🎩", 5)),
])


# ---------------------------------------------------------------------- builders
def _pct(v: float) -> str:
    return f"{v * 100:g}"


def _item(iid, cat, subtype, rar, en, fa, d_en, d_fa, stats, effect, slot, lvl, price, tradeable, stack):
    return {"_id": iid, "item_id": iid, "category": cat, "subtype": subtype, "name_en": en, "name_fa": fa, "desc_en": d_en, "desc_fa": d_fa,
            "rarity": rar, "stats": stats, "effect": effect, "slot": slot, "level_req": lvl, "base_price": int(price),
            "sell_price": int(price * 0.4), "tradeable": tradeable, "stack_max": stack}


def _buff_text(stat, pct, minutes):
    return (f"+{_pct(pct)}% {BUFF_EN[stat]} for {minutes} min.", f"+{_pct(pct)}٪ {BUFF_FA[stat]} تا {minutes} دقیقه.")


def make_potion(iid, rar, en, fa, spec, tradeable=True, price=None):
    stat, pct, minutes = spec
    d_en, d_fa = _buff_text(stat, pct, minutes)
    return _item(iid, "potion", "potion", rar, en, fa, d_en, d_fa, {}, {"type": "buff", "stat": stat, "pct": pct, "minutes": minutes}, None,
                 LEVEL[rar], price or PRICE["potion"][rar], tradeable, 99)


def make_charm(iid, rar, en, fa, spec, tradeable=True, price=None):
    kind, val, minutes = spec
    if kind == "konpaku":
        d_en, d_fa = (f"Duel charm: one extra Konpaku life for {minutes} minutes.", f"طلسم دوئل: {minutes} دقیقه یک جان کونپاکوی اضافه.")
        eff = {"type": "konpaku", "minutes": minutes}
    else:
        d_en, d_fa = _buff_text(kind, val, minutes)
        eff = {"type": "buff", "stat": kind, "pct": val, "minutes": minutes}
    return _item(iid, "charm", "charm", rar, en, fa, d_en, d_fa, {}, eff, None, LEVEL[rar], price or PRICE["charm"][rar], tradeable, 99)


def make_book(iid, rar, en, fa, xp):
    return _item(iid, "book", "book", rar, en, fa, f"Grants {xp} XP.", f"{xp} تجربه می‌دهد.", {}, {"type": "xp", "amount": xp}, None,
                 LEVEL[rar], PRICE["book"][rar], True, 99)


def make_relic(iid, rar, en, fa, spec, tradeable=True, price=None):
    kind, v = spec
    d_en = f"An old power that answers when attuned: +{_pct(v)}% {RELIC_EN[kind]}."
    d_fa = f"قدرتی کهن که با هم‌سازی بیدار می‌شود: +{_pct(v)}٪ {RELIC_FA[kind]}."
    return _item(iid, "relic", "relic", rar, en, fa, d_en, d_fa, {}, {"type": "relic", "kind": kind, "v": v}, None, LEVEL[rar],
                 price or PRICE["relic"][rar], tradeable, 1)


def make_accessory(iid, rar, en, fa, subtype, stat, bonus, stat2, bonus2, tradeable=True, price=None):
    stats = {"stat": stat, "bonus": bonus}
    d_en, d_fa = f"+{bonus} {stat}", f"+{bonus} {STAT_FA[stat]}"
    if stat2:
        stats.update({"stat2": stat2, "bonus2": bonus2})
        d_en += f", +{bonus2} {stat2}"
        d_fa += f"، +{bonus2} {STAT_FA[stat2]}"
    return _item(iid, "accessory", subtype, rar, en, fa, d_en + ".", d_fa + ".", stats, None, "accessory", LEVEL[rar],
                 price or PRICE["accessory"][rar], tradeable, 1)


def make_cosmetic(iid, rar, en, fa, slot, icon, fame, tradeable=True, price=None):
    return _item(iid, "cosmetic", "cosmetic", rar, en, fa, "Worn beside your name for the world to see.", "کنار نامت می‌درخشد تا جهان ببیند.", {},
                 {"type": "cosmetic", "slot": slot, "icon": icon, "fame": fame}, None, 1, price or PRICE["cosmetic"][rar], tradeable, 1)


def build_general() -> list:
    """The 130 ordinary new items."""
    out = []
    for n, (rar, en, fa, *spec) in enumerate(POTIONS, 1):
        out.append(make_potion(f"it_n14_p{n:02d}", rar, en, fa, tuple(spec)))
    for n, (rar, en, fa, *spec) in enumerate(CHARMS, 1):
        out.append(make_charm(f"it_n14_c{n:02d}", rar, en, fa, tuple(spec)))
    for n, (rar, en, fa, xp) in enumerate(BOOKS, 1):
        out.append(make_book(f"it_n14_b{n:02d}", rar, en, fa, xp))
    for n, (rar, en, fa, kind, v) in enumerate(RELICS, 1):
        out.append(make_relic(f"it_n14_r{n:02d}", rar, en, fa, (kind, v)))
    for n, (rar, en, fa, sub, s1, b1, s2, b2) in enumerate(ACCESSORIES, 1):
        out.append(make_accessory(f"it_n14_a{n:02d}", rar, en, fa, sub, s1, b1, s2, b2))
    for n, (rar, en, fa, slot, icon, fame) in enumerate(COSMETICS, 1):
        out.append(make_cosmetic(f"it_n14_s{n:02d}", rar, en, fa, slot, icon, fame))
    return out


def build_set(prefix: str, rows: list) -> list:
    """One admin set: untradeable, never dropped, never sold."""
    out = []
    for n, (kind, rar, en, fa, spec) in enumerate(rows, 1):
        iid = f"{prefix}_{n:02d}"
        if kind in ("ring", "necklace"):
            out.append(make_accessory(iid, rar, en, fa, kind, spec[0], spec[1], spec[2], spec[3], tradeable=False))
        elif kind == "relic":
            out.append(make_relic(iid, rar, en, fa, spec, tradeable=False))
        elif kind == "charm":
            out.append(make_charm(iid, rar, en, fa, spec, tradeable=False))
        elif kind == "potion":
            out.append(make_potion(iid, rar, en, fa, spec, tradeable=False))
        elif kind == "cosmetic":
            out.append(make_cosmetic(iid, rar, en, fa, spec[0], spec[1], spec[2], tradeable=False))
        else:
            raise ValueError(kind)
        out[-1]["level_req"] = 1  # a gift is usable the moment it arrives
    return out


def build_toshiro() -> dict:
    return {sid: build_set(f"it_t14_{sid.split('_', 1)[1][:3]}", rows) for sid, (_, _, rows) in TOSHIRO_SETS.items()}


def build_rangiku() -> list:
    return build_set("it_g14_rangiku", RANGIKU_SET[2])


def build_urahara() -> list:
    return build_set("it_g14_urahara", URAHARA_SET[2])
