"""Dec 8 pack: three end-game dungeons, six world bosses, three world events. Pure data."""
# id: (fa, en, level, stages, boss, enemies, key cost multiplier)
DUNGEONS8 = {
    "mirror_labyrinth": ("هزارتوی ماه آینه‌ای", "Labyrinth of the Mirror Moon", 120, 9,
        ("آیزنی که هرگز ندیده‌ای", "The Aizen You Never Saw"),
        [("بازتاب خیانت‌کار خودت", "Your Treacherous Reflection"), ("کاپیتان دروغین", "False Captain"), ("ماه شکسته‌ی توهم", "Broken Illusion Moon")], 18),
    "hell_ninth_gate": ("دروازه‌ی نهم دوزخ", "The Ninth Gate of Hell", 160, 10,
        ("زنجیردار بی‌انتها", "The Endless Chainbearer"),
        [("کاپیتان مدفون در دوزخ", "Hell-Buried Captain"), ("کوشاناده‌ی زره‌پوش", "Armored Kushanada"), ("روح زنجیرشده", "Chained Soul")], 24),
    "wahrwelt": ("واروِلت، جهانِ بازنویسی‌شده", "Wahrwelt, the Rewritten World", 200, 10,
        ("یوهابخ همه‌بین", "Yhwach the Almighty"),
        [("سایه‌ی آینده‌ی دزدیده‌شده", "Stolen Future Shade"), ("شوتس‌اشتافل بازسازی‌شده", "Reborn Schutzstaffel"), ("چشم همه‌بین", "Almighty Eye")], 30),
    "sokyoku_ashes": ("خاکستر سوکیوکو", "Ashes of the Sokyoku", 75, 7, ("ققنوس اعدام", "The Execution Phoenix"),
        [("جلاد خاکستری", "Ashen Executioner"), ("شعله‌ی سرگردان", "Wandering Flame"), ("نگهبان سوخته", "Burnt Warden")], 10),
    "silent_garganta": ("گارگانتای خاموش", "The Silent Garganta", 145, 9, ("بلعنده‌ی فضای میان", "Devourer of the Between"),
        [("منوس بی‌صدا", "Voiceless Menos"), ("شکارچی خلأ", "Void Stalker"), ("ماسک شناور", "Drifting Mask")], 22),
    "first_gotei": ("شب اولین گوتی", "Night of the First Gotei", 180, 10, ("اولین فرمانده کل", "The First Head Captain"),
        [("کاپیتان بنیان‌گذار", "Founding Captain"), ("تیغ بی‌رحم", "Merciless Blade"), ("قاتل سیرایتی", "Seireitei Killer")], 26),
}
# (en, fa, trait, level, epithet fa, epithet en)
BOSSES8 = [
    ("Mimihagi Unbound", "میمی‌هاگی رهاشده", "regen", 95, "دست راستی که خدا را نگه می‌داشت، حالا آزاد است.", "The right hand that held a god is loose."),
    ("Hell-Fallen Yamamoto", "یاماموتوی دوزخی", "burn", 130, "شعله‌ای که حتی دوزخ نتوانست خاموشش کند.", "A flame even Hell could not put out."),
    ("Hell-Fallen Unohana", "اونوهانای دوزخی", "bleed", 145, "اولین کنپاچی دوباره لبخند می‌زند.", "The first Kenpachi smiles again."),
    ("Gerard, the Colossal Miracle", "جرارد، معجزه‌ی غول‌پیکر", "enrage", 160, "هر زخم او را بزرگ‌تر می‌کند.", "Every wound makes him larger."),
    ("Chrysalis Sovereign Aizen", "آیزن، فرمانروای پیله", "illusion", 180, "از کی فکر کردی داری می‌جنگی؟", "Since when did you think you were fighting?"),
    ("The Soul King's Corpse", "پیکر بیدار شاه ارواح", "armor", 200, "جهان روی شانه‌ی چیزی بود که بیدار شده.", "The world rested on what has now woken."),
    ("Ashen Phoenix Sokyoku", "ققنوس خاکستر سوکیوکو", "regen", 75, "هر بار که می‌میرد، داغ‌تر برمی‌گردد.", "Each death returns it hotter."),
    ("Devourer of Garganta", "بلعنده‌ی گارگانتا", "decay", 115, "میان دو جهان فقط دهان اوست.", "Between worlds there is only its mouth."),
    ("The Faceless Espada Zero", "اسپادای صفر بی‌چهره", "dodge", 138, "شماره‌ای که از تاریخ پاک شد.", "The number erased from history."),
    ("Founder Yamamoto", "یاماموتوی بنیان‌گذار", "burn", 170, "پیش از قانون، فقط شمشیرش بود.", "Before law there was only his blade."),
    ("The Eye That Rewrites", "چشم بازنویس", "illusion", 195, "ضربه‌ات را پیش از زدن دیده است.", "It saw your strike before you swung."),
    ("Primordial Hollow King", "پادشاه ازلی هالوها", "enrage", 220, "نخستین گرسنگی جهان.", "The first hunger of the world."),
]


def _ev(pts, mods, win, lose):
    return {"icon": "🌑", "pts": pts, "locs": None, "mods": dict(zip(("enemy", "drop", "xp", "coin"), mods)),
            "mod_locs": None, "core": 1.5, "win": dict(zip(("threat", "stability"), win)),
            "lose": dict(zip(("threat", "stability"), lose))}


EVENTS8 = {
    "king_fall": _ev({"boss_hit": 3, "elite_win": 2, "pve_win": 1, "key": 1}, (1.30, 1.30, 1.25, 1.0), (-10.0, 15.0), (10.0, -15.0)),
    "hell_open": _ev({"dungeon_clear": 6, "elite_win": 3, "pve_win": 1, "key": 2}, (1.35, 1.50, 1.15, 1.0), (-18.0, 5.0), (14.0, -8.0)),
    "mirror_night": _ev({"explore": 2, "pve_win": 2, "elite_win": 3, "key": 1}, (1.15, 1.35, 1.30, 1.20), (-8.0, 8.0), (6.0, -8.0)),
    "sokyoku_day": _ev({"boss_hit": 4, "dungeon_clear": 3, "key": 1}, (1.25, 1.30, 1.30, 1.10), (-9.0, 10.0), (8.0, -10.0)),
    "garganta_storm": _ev({"elite_win": 4, "explore": 2, "pve_win": 1}, (1.40, 1.55, 1.15, 1.0), (-16.0, 4.0), (12.0, -6.0)),
    "gotei_war": _ev({"pve_win": 2, "boss_hit": 3, "dungeon_clear": 4}, (1.20, 1.20, 1.40, 1.25), (-8.0, 12.0), (7.0, -9.0)),
}
EVENT_TEXT8 = {
    "king_fall": ("سقوط شاه ارواح", "Fall of the Soul King", "آسمان ترک خورده و سه جهان می‌لرزد. باس‌ها را بزنید تا جهان فرو نریزد.", "The sky cracks and three worlds shake. Strike the bosses."),
    "hell_open": ("گشوده‌شدن دروازه‌ی دوزخ", "Hell's Gate Opens", "زنجیرها بیرون خزیده‌اند. دانجن‌ها را پاک کنید و دروازه را ببندید.", "Chains crawl out. Clear dungeons and shut the gate."),
    "mirror_night": ("شب ماه آینه‌ای", "Night of the Mirror Moon", "هیچ‌چیز آن‌طور که می‌بینی نیست. کاوش و شکار پاداش بیشتری دارد.", "Nothing is as it seems. Exploring and hunting pay more."),
    "sokyoku_day": ("روز اعدام سوکیوکو", "Day of the Sokyoku", "شعله‌ی اعدام بیدار شده. باس‌ها را بزنید.", "The execution flame wakes. Strike the bosses."),
    "garganta_storm": ("طوفان گارگانتا", "Garganta Storm", "آسمان پاره شده و نخبه‌ها می‌ریزند.", "The sky tears and elites pour in."),
    "gotei_war": ("جنگ اولین گوتی", "War of the First Gotei", "روزهای بی‌قانون برگشته‌اند.", "The lawless days return."),
}
WAR8 = {  # id: (side a, side b, races a, races b, story fa, story en)
    "king_fall": ("aizen", "gotei", ("quincy", "hollow", "arrancar"), ("shinigami", "visored"), "بر سر پیکر شاه ارواح جنگ است.", "War over the body of the Soul King."),
    "hell_open": ("aizen", "gotei", ("hollow", "arrancar"), ("shinigami", "visored"), "دوزخ لشکرش را فرستاده؛ گوتی ۱۳ راه را می‌بندد.", "Hell sends its host and the Gotei 13 bar the way."),
    "mirror_night": ("aizen", "gotei", ("arrancar", "hollow"), ("shinigami", "visored"), "زیر ماه دروغین، دوست و دشمن یکی دیده می‌شوند.", "Under a false moon, friend and foe look alike."),
    "sokyoku_day": ("aizen", "gotei", ("hollow", "arrancar"), ("shinigami", "visored"), "بر تپه‌ی سوکیوکو جنگ است.", "War on Sokyoku Hill."),
    "garganta_storm": ("aizen", "gotei", ("arrancar", "hollow"), ("shinigami", "visored"), "گارگانتاها باز شده‌اند.", "The Garganta stand open."),
    "gotei_war": ("aizen", "gotei", ("quincy", "hollow"), ("shinigami", "visored"), "گوتی کهن به میدان برگشته.", "The old Gotei takes the field."),
}
