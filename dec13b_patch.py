"""Dec 13 content pack B (installed by dec12_patch.install() right after dec13_patch, before the lite keys of dec12c).

  * 30 NEW dungeons (levels 10 .. 260, five difficulties each) with keys, key recipes and a boss of their own.
  * 40 NEW world events (name, description, war sides and story) that join the normal event rotation.
  * 154 NEW items:
      - 120 general items per difficulty ladder (12 dungeon-clear consumables + 8 accessories + 4 relics for each of the five difficulties):
        the consumables are dungeon specials (DG_SPECIAL, same rules as the older ones), the accessories and relics join the normal drop pools,
      - 34 EXCLUSIVE items in three sets (Hitsugaya, Matsumoto, Urahara). They are not tradeable and never drop.
  * A one-time gift: GIFT_ADMIN_ID gets the Hitsugaya set (everything of his that exists in the game + the new set) and the weaker
    Matsumoto and Urahara sets. Both the admin and the owner get a private message that lists what was given.

Everything is added in memory at start-up, the same way dec13_patch does it (no older id is renumbered). Each part is isolated: if one
cannot be installed the others still are. Data first, hooks last, so the pure parts are easy to test.
"""
import asyncio
import logging
import os
import time

log = logging.getLogger("senka.dec13b")

# ====================================================================================================== settings
# The user who receives the sets. The owner is read from OWNER_ID (config) and only gets the notice.
GIFT_ADMIN_ID = int(os.getenv("GIFT_ADMIN_ID", "8268866362") or 0)
OWNER_FALLBACK_ID = int(os.getenv("GIFT_OWNER_ID", "8766176697") or 0)   # the owner always gets the notice (plus OWNER_ID if it differs)
GIFT_VERSION = "v1"   # bump it to hand the sets out again (the marker is stored in `migrations`)

DIFFS = ["normal", "hard", "nightmare", "abyss", "legendary"]

# ====================================================================================================== dungeons
# id: (fa, en, level, stages, boss (fa, en))   -- the three foes of each dungeon come from FOES, rotated by position
DUNGEONS13B = {
    "rukongai_night_market": ("بازار شبانه‌ی روکونگای", "Rukongai Night Market", 10, 5, ("دزد سایه‌ها", "The Shadow Thief")),
    "academy_rooftop": ("بام آکادمی ارواح", "Spirit Academy Rooftop", 16, 5, ("استاد سخت‌گیر", "The Stern Instructor")),
    "karakura_arcade": ("سالن بازی کاراکورا", "Karakura Arcade", 22, 6, ("قهرمان بی‌شکست", "The Undefeated Champion")),
    "soul_cinder_kiln": ("کوره‌ی خاکستر روح", "Soul Cinder Kiln", 30, 6, ("کوره‌بان سوخته", "The Scorched Kilnkeeper")),
    "reishi_greenhouse": ("گلخانه‌ی ریشی", "Reishi Greenhouse", 38, 6, ("باغبان خاموش", "The Silent Gardener")),
    "moonlit_bridge": ("پل مهتاب", "Moonlit Bridge", 46, 7, ("نگهبان پل", "The Bridge Warden")),
    "hollow_orchard": ("باغ هالوها", "Hollow Orchard", 55, 7, ("میوه‌چین گرسنه", "The Hungry Harvester")),
    "tenth_barracks": ("پادگان یخ‌زده‌ی دسته‌ی دهم", "Frostbound Tenth Barracks", 64, 7, ("سروان سرمازده", "The Rimebitten Sergeant")),
    "gigai_factory": ("کارخانه‌ی گیگای", "Gigai Factory", 72, 7, ("سازنده‌ی بی‌چهره", "The Faceless Maker")),
    "sealed_library": ("کتابخانه‌ی مهروموم‌شده", "Sealed Library", 80, 8, ("کتابدار ممنوعه", "The Forbidden Librarian")),
    "shattered_clocktower": ("برج ساعت شکسته", "Shattered Clocktower", 92, 8, ("ساعت‌ساز زمان", "The Timewright")),
    "bone_cathedral": ("کلیسای استخوان", "Bone Cathedral", 100, 8, ("اسقف سفید", "The Pale Bishop")),
    "crimson_dunes": ("تپه‌های سرخ", "Crimson Dunes", 110, 8, ("کرم شنی غول‌پیکر", "The Dune Leviathan")),
    "glass_sanctum": ("حرم شیشه‌ای", "Glass Sanctum", 118, 9, ("پیکره‌ی شکسته", "The Shattered Effigy")),
    "ninth_vault": ("طاق دسته‌ی نهم", "Ninth Division Vault", 128, 9, ("نگهبان طاق", "The Vault Keeper")),
    "abyssal_tide": ("جزر و مد ورطه", "Abyssal Tide", 136, 9, ("کراکن تاریکی", "The Dark Kraken")),
    "vasto_coliseum": ("کولوسئوم واستو", "Vasto Coliseum", 146, 9, ("قهرمان استخوانی", "The Bone Champion")),
    "storm_garganta": ("گارگانتای توفان", "Storm Garganta", 155, 9, ("چشم طوفان", "The Eye of the Storm")),
    "quincy_orrery": ("ستاره‌نمای کوئینسی", "Quincy Orrery", 164, 9, ("اخترشناس نقره‌ای", "The Silver Astronomer")),
    "ember_archive": ("بایگانی اخگر", "Ember Archive", 172, 10, ("بایگانِ شعله‌ور", "The Burning Archivist")),
    "hollow_throne_room": ("تالار تخت هالو", "Hollow Throne Room", 180, 10, ("پادشاه ماسک‌دار", "The Masked King")),
    "dreamless_ward": ("بخش بی‌رؤیا", "Dreamless Ward", 188, 10, ("پزشک خواب‌ربا", "The Sleepstealing Physician")),
    "gotei_black_site": ("سیاه‌چال مخفی گوتی", "Gotei Black Site", 196, 10, ("بازجوی بی‌نام", "The Nameless Interrogator")),
    "starfall_plateau": ("فلات ستاره‌ریز", "Starfall Plateau", 204, 10, ("غول شهاب‌سنگی", "The Meteor Giant")),
    "moon_king_court": ("دربار شاه ماه", "Court of the Moon King", 212, 10, ("شاه ماه", "The Moon King")),
    "pale_sovereign_keep": ("دژ فرمانروای رنگ‌پریده", "Keep of the Pale Sovereign", 220, 10, ("فرمانروای رنگ‌پریده", "The Pale Sovereign")),
    "reiatsu_forge": ("کوره‌ی ریاتسو", "Reiatsu Forge", 228, 10, ("آهنگر خدایان", "The Godsmith")),
    "oblivion_stair": ("پلکان فراموشی", "Oblivion Stair", 238, 10, ("پله‌ی آخر", "The Last Step")),
    "first_dawn_gate": ("دروازه‌ی نخستین سپیده", "Gate of the First Dawn", 248, 10, ("نگهبان سپیده", "The Dawn Warden")),
    "nameless_hall": ("سرای بی‌نام", "The Nameless Hall", 260, 10, ("آن‌که نامی ندارد", "The One Without a Name")),
}

FOES = [("نگهبان سایه", "Shadow Guard"), ("هالوی گرسنه", "Starving Hollow"), ("شمشیرزن بی‌چهره", "Faceless Swordsman"),
        ("روح سرگردان", "Wandering Soul"), ("جنگجوی ماسک‌دار", "Masked Warrior"), ("تیرانداز نقره‌ای", "Silver Archer"),
        ("غول سنگی", "Stone Colossus"), ("افسونگر کیدو", "Kidō Adept"), ("گرگ ریاتسو", "Reiatsu Wolf"),
        ("سرباز زنگ‌زده", "Rusted Soldier"), ("شبح زندان", "Prison Wraith"), ("کاپیتان سقوط‌کرده", "Fallen Captain"),
        ("مرده‌ی خندان", "Grinning Corpse"), ("آتش‌افروز روحی", "Spirit Arsonist"), ("سایه‌ی تیغ", "Blade Shade"),
        ("عنکبوت ریشی", "Reishi Spider"), ("نگهبان یخ", "Frost Sentinel"), ("جادوگر شنی", "Sand Sorcerer"),
        ("گیلیان کوچک", "Lesser Gillian"), ("مجری قانون", "Law Enforcer"), ("حلقه‌ی نفرین‌شده", "Cursed Ring"),
        ("پرنده‌ی مه", "Mist Bird"), ("ناظر آینه", "Mirror Watcher"), ("غلام زنجیر", "Chain Thrall"),
        ("خفاش خون", "Blood Bat"), ("ماهی‌گیر ورطه", "Abyss Angler"), ("سرباز شکسته", "Broken Legionary"),
        ("راهب فراموش‌شده", "Forgotten Monk"), ("شکارچی ماه", "Moon Hunter"), ("بت زنده", "Living Idol"),
        ("طوفان‌زاد", "Stormborn"), ("نگهبان تاج", "Crown Guard"), ("خاکستریِ بی‌قرار", "Restless Ashen"),
        ("دیو آهنین", "Iron Fiend"), ("خدمتکار سپید", "Pale Servant"), ("پژواک جنگ", "War Echo")]


def foes_for(index: int) -> list:
    return [FOES[(index * 3 + k * 7) % len(FOES)] for k in range(3)]


def key_cost_k(level: int) -> int:
    """Same scale as the earlier packs (level 85 -> 14, 125 -> 20, 215 -> 34)."""
    return max(2, round(level * 0.16))


# ====================================================================================================== events
# preset: (points, (enemy, drop, xp, coin) multipliers, win (threat, stability), lose (threat, stability))
PRESETS = {
    "hunt": ({"pve_win": 2, "elite_win": 3, "explore": 1}, (1.20, 1.40, 1.15, 1.10), (-12.0, 6.0), (10.0, -6.0)),
    "dungeon": ({"dungeon_clear": 5, "key": 2, "boss_hit": 2}, (1.30, 1.55, 1.20, 1.00), (-14.0, 8.0), (12.0, -8.0)),
    "elite": ({"elite_win": 4, "pve_win": 1, "boss_hit": 2}, (1.35, 1.35, 1.25, 1.15), (-12.0, 8.0), (10.0, -8.0)),
    "explore": ({"explore": 3, "pve_win": 1, "key": 1}, (1.10, 1.30, 1.30, 1.20), (-10.0, 8.0), (8.0, -8.0)),
    "pvp": ({"pvp_win": 3, "pve_win": 1, "elite_win": 2}, (1.15, 1.25, 1.20, 1.30), (-8.0, 6.0), (8.0, -6.0)),
    "boss": ({"boss_hit": 4, "dungeon_clear": 3, "elite_win": 2}, (1.40, 1.60, 1.30, 1.10), (-16.0, 10.0), (14.0, -10.0)),
}
_ALL_BUT_HOLLOW = ("shinigami", "visored", "quincy", "fullbringer", "human")
WAR_SIDES = {
    "hollow": ("hollows", "gotei", ("hollow", "arrancar"), _ALL_BUT_HOLLOW),
    "aizen": ("aizen", "gotei", ("hollow", "arrancar"), ("shinigami", "visored")),
    "quincy": ("wandenreich", "gotei", ("quincy",), ("shinigami", "visored")),
    "xcution": ("xcution", "gotei", ("fullbringer",), ("shinigami",)),
    "ryoka": ("ryoka", "gotei", ("quincy", "fullbringer", "human"), ("shinigami",)),
    "bount": ("bount", "gotei", (), ("shinigami",)),
    "dark": ("darkones", "gotei", (), ("shinigami",)),
    "teams": ("red", "white", (), ()),
    "squads": ("div11", "div2", (), ()),
}

# id: (icon, preset, war, fa name, en name, fa description, en description, fa story, en story)
EVENTS13B = {
    "crimson_moon": ("🌕", "boss", "hollow", "ماه سرخ", "The Crimson Moon", "باس‌ها را بزنید؛ دراپ و تجربه بیشتر است.", "Hit the bosses; drops and XP pay more.",
                     "ماه سرخ شده و هالوها بی‌قرارند.", "The moon has turned red and the Hollows are restless."),
    "frozen_heavens": ("🧊", "elite", "aizen", "آسمان یخ‌زده", "Frozen Heavens", "نخبه‌ها را شکار کنید؛ تجربه و سکه بیشتر است.", "Hunt the elites; XP and coins pay more.",
                       "سرمایی بی‌پایان بر آسمان نشسته است.", "An endless cold has settled over the sky."),
    "ash_festival": ("🔥", "hunt", "teams", "جشن خاکستر", "Festival of Ash", "شکار کنید؛ هر پیروزی امتیاز دارد.", "Hunt; every win scores.",
                     "دو تیم در جشن خاکستر رقابت می‌کنند.", "Two teams compete in the Festival of Ash."),
    "soul_market_rush": ("🏮", "explore", "teams", "هجوم بازار ارواح", "Soul Market Rush", "کاوش کنید؛ تجربه و سکه بیشتر است.", "Explore; XP and coins pay more.",
                         "بازار ارواح شلوغ‌تر از همیشه است.", "The soul market is busier than ever."),
    "captains_gambit": ("♟️", "pvp", "squads", "حرکت کاپیتان‌ها", "The Captains' Gambit", "دوئل کنید و برنده شوید.", "Duel and win.",
                        "کاپیتان‌ها دسته‌هایشان را به میدان فرستاده‌اند.", "The captains have sent their squads to the field."),
    "hollow_carnival": ("🎪", "hunt", "hollow", "کارناوال هالو", "Hollow Carnival", "هالوها را شکار کنید؛ دراپ بیشتر است.", "Hunt Hollows; drops are richer.",
                        "هالوها شهر را به کارناوال تبدیل کرده‌اند.", "The Hollows have turned the town into a carnival."),
    "quincy_eclipse": ("🌑", "elite", "quincy", "کسوف کوئینسی", "Quincy Eclipse", "نخبه‌های وندن‌رایش را بزنید.", "Beat the Wandenreich elites.",
                       "خورشید پشت ستاره‌های نقره‌ای پنهان شده است.", "The sun hides behind silver stars."),
    "garganta_gale": ("🌪️", "dungeon", "hollow", "باد گارگانتا", "Garganta Gale", "دانجن پاک کنید؛ دراپ بیشتر است.", "Clear dungeons; drops are richer.",
                      "بادی از گارگانتا همه‌چیز را می‌روبد.", "A gale from the Garganta sweeps everything."),
    "spirit_tide": ("🌊", "explore", "ryoka", "جزر و مد روحی", "Spirit Tide", "کاوش کنید و کلید بیابید.", "Explore and find keys.",
                    "موجی از ریاتسو بر ساحل می‌خورد.", "A wave of reiatsu breaks on the shore."),
    "blade_dance": ("🗡️", "pvp", "squads", "رقص تیغه‌ها", "Dance of Blades", "دوئل کنید؛ هر برد امتیاز دارد.", "Duel; every win scores.",
                    "تیغه‌ها در تاریکی می‌رقصند.", "The blades dance in the dark."),
    "kido_storm": ("⚡", "elite", "ryoka", "طوفان کیدو", "Kidō Storm", "نخبه‌ها را با کیدو بزنید.", "Take down the elites with Kidō.",
                   "آسمان پر از طلسم‌های سوزان است.", "The sky is full of blazing spells."),
    "mask_tide": ("🎭", "hunt", "hollow", "جزر ماسک‌ها", "Tide of Masks", "ماسک‌داران را شکار کنید.", "Hunt the masked ones.",
                  "ماسک‌های سفید از هر سو می‌آیند.", "White masks come from every side."),
    "dungeon_carnival": ("🏰", "dungeon", "teams", "کارناوال دانجن‌ها", "Dungeon Carnival", "دانجن پاک کنید؛ هر کلید امتیاز دارد.", "Clear dungeons; every key scores.",
                         "دو تیم برای پاک‌کردن دانجن‌ها رقابت می‌کنند.", "Two teams race to clear the dungeons."),
    "reiatsu_surge": ("💥", "boss", "xcution", "موج ریاتسو", "Reiatsu Surge", "باس‌ها را بزنید.", "Hit the bosses.",
                      "ریاتسو از زمین فوران می‌کند.", "Reiatsu erupts from the ground."),
    "senkaimon_rush": ("🚪", "explore", "ryoka", "هجوم سنکایمون", "Senkaimon Rush", "کاوش کنید؛ کلید بیشتر پیدا می‌شود.", "Explore; keys are easier to find.",
                       "دروازه‌ی سنکایمون پیوسته باز است.", "The Senkaimon gate stays open."),
    "arrancar_uprising": ("🦴", "elite", "aizen", "قیام آراکنارها", "Arrancar Uprising", "نخبه‌های آراکنار را بزنید.", "Beat the Arrancar elites.",
                          "آراکنارها علیه گوتی برخاسته‌اند.", "The Arrancar have risen against the Gotei."),
    "shinigami_festival": ("🎐", "explore", "squads", "جشن شینیگامی", "Shinigami Festival", "کاوش کنید؛ تجربه بیشتر است.", "Explore; XP pays more.",
                           "دسته‌ها در جشن سالانه رقابت می‌کنند.", "The squads compete in the annual festival."),
    "bount_hunt": ("🩸", "hunt", "bount", "شکار بونت‌ها", "Bount Hunt", "شکار کنید و دراپ بگیرید.", "Hunt and collect drops.",
                   "بونت‌ها دوباره سر برآورده‌اند.", "The Bounts have returned."),
    "fullbring_fair": ("🃏", "pvp", "xcution", "نمایشگاه فول‌برینگ", "Fullbring Fair", "دوئل کنید؛ سکه بیشتر است.", "Duel; coins pay more.",
                       "اکسکیوشن مسابقه‌ی بزرگی برگزار کرده است.", "Xcution is holding a grand contest."),
    "hell_gate": ("⛓️", "boss", "dark", "دروازه‌ی جهنم", "Hell Gate", "باس‌های جهنم را بزنید.", "Hit the bosses of Hell.",
                  "دروازه‌ی جهنم لرزیده است.", "The gate of Hell has trembled."),
    "dark_dawn": ("🌘", "dungeon", "dark", "سپیده‌ی تاریک", "Dark Dawn", "دانجن‌های تاریک را پاک کنید.", "Clear the dark dungeons.",
                  "سپیده‌ای بی‌نور در راه است.", "A lightless dawn approaches."),
    "gotei_drill_week": ("🥋", "hunt", "squads", "هفته‌ی تمرین گوتی", "Gotei Drill Week", "شکار کنید؛ تجربه بیشتر است.", "Hunt; XP pays more.",
                         "هفته‌ی تمرین سخت دسته‌هاست.", "It is the squads' hard-drill week."),
    "vasto_awakening": ("🐉", "boss", "hollow", "بیداری واستو", "Vasto Awakening", "باس‌ها را بزنید؛ دراپ‌ها نادرترند.", "Hit the bosses; drops are rarer.",
                        "واستو لوردها بیدار شده‌اند.", "The Vasto Lordes have awakened."),
    "silent_snow": ("❄️", "explore", "aizen", "برف خاموش", "Silent Snow", "کاوش کنید؛ سکه بیشتر است.", "Explore; coins pay more.",
                    "برفی خاموش همه‌جا را پوشانده است.", "A silent snow covers everything."),
    "kenpachi_challenge": ("⚔️", "pvp", "squads", "چالش کنپاچی", "Kenpachi's Challenge", "دوئل کنید و برنده شوید.", "Duel and win.",
                           "کنپاچی همه را به نبرد دعوت کرده است.", "Kenpachi has challenged everyone to fight."),
    "royal_inspection": ("👑", "dungeon", "quincy", "بازرسی سلطنتی", "Royal Inspection", "دانجن‌ها را پاک کنید.", "Clear the dungeons.",
                         "نگهبانان سلطنتی همه‌چیز را بازرسی می‌کنند.", "The Royal Guard is inspecting everything."),
    "reishi_bloom": ("🌸", "explore", "ryoka", "شکوفه‌ی ریشی", "Reishi Bloom", "کاوش کنید؛ دراپ بیشتر است.", "Explore; drops are richer.",
                     "ریشی مثل شکوفه همه‌جا باز شده است.", "Reishi blooms everywhere like petals."),
    "night_of_blades": ("🌙", "elite", "dark", "شب تیغه‌ها", "Night of Blades", "نخبه‌ها را بزنید.", "Beat the elites.",
                        "در شب هزار تیغه از غلاف بیرون می‌آید.", "At night a thousand blades leave their sheaths."),
    "soul_regatta": ("⛵", "pvp", "teams", "مسابقه‌ی قایق ارواح", "Soul Regatta", "دوئل کنید؛ هر برد امتیاز دارد.", "Duel; every win scores.",
                     "دو تیم در رودخانه‌ی ارواح مسابقه می‌دهند.", "Two teams race on the river of souls."),
    "hollow_harvest": ("🌾", "hunt", "hollow", "خرمن هالو", "Hollow Harvest", "هالوها را بدروید؛ دراپ بیشتر است.", "Reap the Hollows; drops are richer.",
                       "فصل درو برای هالوهاست.", "It is harvest season for the Hollows."),
    "wandenreich_march": ("✝️", "dungeon", "quincy", "لشکرکشی وندن‌رایش", "Wandenreich March", "دانجن‌ها را پاک کنید.", "Clear the dungeons.",
                          "وندن‌رایش به راه افتاده است.", "The Wandenreich is on the march."),
    "bankai_dawn": ("🌅", "boss", "aizen", "سپیده‌ی بانکای", "Bankai Dawn", "باس‌ها را بزنید؛ تجربه بیشتر است.", "Hit the bosses; XP pays more.",
                    "بانکایی در آسمان طلوع می‌کند.", "A Bankai rises in the sky."),
    "spirit_circus": ("🎡", "explore", "teams", "سیرک ارواح", "Spirit Circus", "کاوش کنید.", "Explore.",
                      "سیرکی از ارواح به شهر آمده است.", "A circus of spirits has come to town."),
    "menos_stampede": ("🦏", "hunt", "hollow", "هجوم منوس", "Menos Stampede", "هالوهای بزرگ را شکار کنید.", "Hunt the big Hollows.",
                       "منوس‌ها دسته‌دسته می‌تازند.", "The Menos charge in herds."),
    "dangai_drift": ("🕳️", "dungeon", "bount", "رانش دانگای", "Dangai Drift", "دانجن‌ها را پاک کنید؛ کلید بیشتر است.", "Clear dungeons; keys pay more.",
                     "دانگای در حال رانش است.", "The Dangai is drifting."),
    "gillian_march": ("👣", "boss", "hollow", "رژه‌ی گیلیان", "Gillian March", "غول‌ها را بزنید.", "Hit the giants.",
                      "گیلیان‌ها در صف می‌آیند.", "The Gillians arrive in a line."),
    "lieutenants_meeting": ("📋", "elite", "squads", "نشست معاون‌ها", "Lieutenants' Meeting", "نخبه‌ها را بزنید.", "Beat the elites.",
                            "معاون‌ها برای نشستی بزرگ جمع شده‌اند.", "The lieutenants gather for a great meeting."),
    "twilight_pilgrimage": ("🕯️", "explore", "dark", "زیارت غروب", "Twilight Pilgrimage", "کاوش کنید.", "Explore.",
                            "زائران غروب به راه افتاده‌اند.", "Pilgrims of the dusk are on the road."),
    "forge_fire": ("⚒️", "dungeon", "xcution", "آتش کوره", "Forge Fire", "دانجن‌ها را پاک کنید.", "Clear the dungeons.",
                   "کوره‌ها بیدار شده‌اند.", "The forges are awake."),
    "mirror_storm": ("🪞", "pvp", "aizen", "طوفان آینه", "Mirror Storm", "دوئل کنید.", "Duel.",
                     "آینه‌ها در طوفان می‌شکنند.", "Mirrors shatter in the storm."),
    "last_snowfall": ("🌨️", "hunt", "aizen", "آخرین بارش برف", "The Last Snowfall", "شکار کنید؛ سکه بیشتر است.", "Hunt; coins pay more.",
                      "آخرین برف سال می‌بارد.", "The last snow of the year is falling."),
    "soul_king_vigil": ("🙏", "boss", "quincy", "شب‌زنده‌داری شاه ارواح", "Soul King's Vigil", "باس‌ها را بزنید.", "Hit the bosses.",
                        "همه برای شاه ارواح شب‌زنده‌داری می‌کنند.", "Everyone keeps vigil for the Soul King."),
    "reaper_olympiad": ("🏅", "pvp", "squads", "المپیاد شینیگامی", "Reaper Olympiad", "دوئل کنید؛ سکه بیشتر است.", "Duel; coins pay more.",
                        "المپیاد دسته‌ها آغاز شده است.", "The squads' Olympiad has begun."),
}


def event_def(key: str) -> dict:
    icon, preset, war, fa_n, en_n, fa_d, en_d, fa_s, en_s = EVENTS13B[key]
    pts, mods, win, lose = PRESETS[preset]
    return {"icon": icon, "pts": dict(pts), "mods": mods, "win": win, "lose": lose, "war": WAR_SIDES[war],
            "story": (fa_s, en_s), "name": (fa_n, en_n), "desc": (fa_d, en_d)}


# ====================================================================================================== items: general
DIFF_FA = {"normal": "عادی", "hard": "سخت", "nightmare": "کابوس", "abyss": "ورطه", "legendary": "افسانه‌ای"}
RARITY = ["Uncommon", "Rare", "Epic", "Legendary", "Legendary"]
PRICE = [500, 1800, 6000, 20000, 34000]
LEVEL_REQ = [5, 15, 30, 50, 70]
# per difficulty: buff strength by stat, minutes, instant xp, bond, konpaku minutes, accessory main / second stat, relic values
PCT = {"dmg": [0.06, 0.09, 0.12, 0.15, 0.18], "def": [0.08, 0.10, 0.12, 0.14, 0.16], "crit": [0.04, 0.06, 0.08, 0.10, 0.12]}
VARIANT = {"A": (1.0, 1.0), "B": (0.85, 1.25), "C": (0.7, 1.5)}   # (strength x, minutes x); 120 x 1.5 = 180 = buff_max_minutes
MINUTES = [45, 60, 75, 90, 120]
XP_AMOUNT = [400, 900, 1800, 3500, 6000]
BOND_AMOUNT = [20, 35, 55, 80, 120]
KONPAKU_MIN = [60, 75, 90, 105, 120]
ACC_MAIN = [10, 15, 21, 30, 42]
ACC_SECOND = [4, 6, 8, 12, 18]
# kept under the best non-Mythic relic of the same colour (Epic: drop .10, xp .08, coin .125, regen .006; Legendary: .13 / .11 / .15 / .009)
RELIC_V = {"drop": [0.05, 0.07, 0.09, 0.11, 0.13], "xp": [0.04, 0.05, 0.07, 0.09, 0.11], "coin": [0.05, 0.08, 0.11, 0.13, 0.15],
           "regen": [0.002, 0.003, 0.005, 0.007, 0.009]}
STAT_FA = {"dmg": "ضربه‌هایت سنگین‌تر", "def": "آسیب کمتر", "crit": "شانس کریتیکال بیشتر", "xp": "تجربه‌ی بیشتر", "drop": "دراپ بیشتر"}
STAT_EN = {"dmg": "your strikes hit harder", "def": "you take less damage", "crit": "a higher critical chance", "xp": "more XP", "drop": "better drops"}
SFA = {"zanjutsu": "زنجوتسو", "kido": "کیدو", "hakuda": "هاکودا", "hoho": "هوهو", "reiatsu": "ریاتسو"}

THEMES = {  # six places per difficulty, rotated over the 24 slots
    "normal": [("Rukongai", "روکونگای"), ("Karakura", "کاراکورا"), ("the Academy", "آکادمی"), ("the Riverbank", "ساحل رود"), ("Hakutōken", "هاکوتوکن"), ("the Dorm", "خوابگاه")],
    "hard": [("Seireitei", "سیرایتی"), ("the Gotei", "گوتی"), ("the Squad Barracks", "پادگان دسته"), ("the Kidō Corps", "سپاه کیدو"), ("Shirayuki Yard", "حیاط شیرایوکی"), ("the Captains' Hall", "تالار کاپیتان‌ها")],
    "nightmare": [("Hueco Mundo", "هوئکو موندو"), ("Las Noches", "لاس‌نوچس"), ("the Menos Forest", "جنگل منوس"), ("the Garganta", "گارگانتا"), ("the White Dunes", "تپه‌های سپید"), ("the Espada", "اسپادا")],
    "abyss": [("the Dangai", "دانگای"), ("the Precipice", "پرتگاه"), ("Wandenreich", "وندن‌رایش"), ("the Silbern", "سیلبرن"), ("the Void", "تهی"), ("the Abyss", "ورطه")],
    "legendary": [("the Soul King", "شاه ارواح"), ("the Royal Realm", "قلمرو سلطنتی"), ("Zero Division", "دسته‌ی صفر"), ("the Hōgyoku", "هوگیوکو"), ("the First Light", "نخستین نور"), ("Eternity", "ابدیت")],
}
# 12 dungeon specials: (kind, stat, variant, en, fa). Only dmg / def / crit buffs, like the older specials (test_dungeon_special).
CONSUMABLES = [
    ("buff", "dmg", "A", "Whetstone", "سنگ تیغ‌زنی"), ("buff", "dmg", "B", "Battle Incense", "بخور نبرد"), ("buff", "dmg", "C", "War Drum", "طبل جنگ"),
    ("buff", "def", "A", "Ward Talisman", "طلسم نگهبان"), ("buff", "def", "B", "Guardian Sash", "نوار نگهبان"), ("buff", "def", "C", "Bulwark Sigil", "نشان سپر"),
    ("buff", "crit", "A", "Focus Lens", "عدسی تمرکز"), ("buff", "crit", "B", "Hawk-Eye Charm", "طلسم چشم‌عقاب"), ("buff", "crit", "C", "Marksman's Seal", "مهر تیرانداز"),
    ("konpaku", None, "A", "Konpaku Seal", "مهر کونپاکو"), ("xp", None, "A", "Reiatsu Tome", "کتاب ریاتسو"), ("bond", None, "A", "Zanpakutō Offering", "پیشکش زانپاکتو"),
]
# 8 accessories: (stat, stat2, ring?, en, fa)
ACCESSORIES = [
    ("zanjutsu", None, True, "Blade-Edge Ring", "انگشتر لبه‌ی تیغ"), ("kido", None, False, "Kidō Pendant", "آویز کیدو"),
    ("hakuda", None, True, "Iron Fist Band", "حلقه‌ی مشت آهنین"), ("hoho", None, False, "Swift Step Anklet", "خلخال گام‌تند"),
    ("reiatsu", None, False, "Pressure Brooch", "سنجاق فشار"), ("zanjutsu", "kido", False, "Twin Moon Locket", "قاب دو ماه"),
    ("hoho", "hakuda", True, "Storm Gauntlet Chain", "زنجیر دستکش طوفان"), ("hakuda", "reiatsu", True, "Twin Fang Signet", "مهر دو نیش"),
]
# 4 relics: (kind, en, fa)
RELICS = [("drop", "Fortune Idol", "تندیس بخت"), ("xp", "Sage Idol", "تندیس خردمند"), ("coin", "Merchant Idol", "تندیس بازرگان"), ("regen", "Healing Idol", "تندیس شفا")]


def _pct(v: float) -> str:
    return f"{v * 100:g}"


def _base(iid, category, en, fa, d_en, d_fa, rar, price, effect=None, stats=None, slot=None, level=1, tradeable=True, stack=99, **extra):
    it = {"_id": iid, "item_id": iid, "category": category, "subtype": category, "name_en": en, "name_fa": fa, "desc_en": d_en, "desc_fa": d_fa,
          "rarity": rar, "stats": stats or {}, "effect": effect, "slot": slot, "level_req": level, "base_price": price,
          "sell_price": int(price * 0.4), "tradeable": tradeable, "stack_max": stack, "special": not tradeable}   # special = never in a random pool
    it.update(extra)
    return it


def consumable(iid, rar, price, eff, en, fa, tradeable=True) -> dict:
    t = eff["type"]
    if t == "buff":
        d_en = f"For {eff['minutes']} minutes: {STAT_EN[eff['stat']]} (+{_pct(eff['pct'])}%)."
        d_fa = f"{eff['minutes']} دقیقه: {STAT_FA[eff['stat']]} (+{_pct(eff['pct'])}٪)."
    elif t == "konpaku":
        d_en, d_fa = f"One extra Konpaku life in duels for {eff['minutes']} minutes.", f"{eff['minutes']} دقیقه یک جان کونپاکوی اضافه در دوئل."
    elif t == "xp":
        d_en, d_fa = f"{eff['amount']} instant XP.", f"{eff['amount']} تجربه‌ی فوری."
    else:
        d_en, d_fa = f"Grows your Zanpakutō's bond by {eff['amount']}.", f"پیوند زانپاکتوی تو را {eff['amount']} واحد رشد می‌دهد."
    return _base(iid, "dungeon", en, fa, d_en, d_fa, rar, price, effect=eff, tradeable=tradeable)


def accessory(iid, rar, price, en, fa, stat, main, stat2=None, second=0, ring=False, level=1, tradeable=True) -> dict:
    stats = {"stat": stat, "bonus": main}
    d_en, d_fa = [f"+{main} {stat}"], [f"+{main} {SFA[stat]}"]
    if stat2:
        stats["stat2"], stats["bonus2"] = stat2, second
        d_en.append(f"+{second} {stat2}")
        d_fa.append(f"+{second} {SFA[stat2]}")
    return _base(iid, "accessory", en, fa, ", ".join(d_en) + ".", "، ".join(d_fa) + ".", rar, price, stats=stats, slot="accessory", level=level,
                 tradeable=tradeable, stack=1, subtype="ring" if ring else "necklace", acc_group="people", special=not tradeable)


RELIC_FA = {"drop": "دراپ", "xp": "تجربه", "coin": "سکه", "regen": "بازیابی جان", "def": "دفاع", "dmg": "ضربه"}


def relic(iid, rar, price, kind, v, en, fa, tradeable=True) -> dict:
    d_en = f"Attune it for +{_pct(v)}% {kind}."
    d_fa = f"با هم‌سازی، +{_pct(v)}٪ {RELIC_FA[kind]}."
    return _base(iid, "relic", en, fa, d_en, d_fa, rar, price, effect={"type": "relic", "kind": kind, "loc": None, "v": v}, tradeable=tradeable)


def general_items() -> list:
    """120 items: (difficulty, item dict). 12 dungeon specials + 8 accessories + 4 relics for each of the five difficulties."""
    out = []
    for d, diff in enumerate(DIFFS):
        rar, price, themes = RARITY[d], PRICE[d], THEMES[diff]
        slot = 0
        for kind, stat, var, en, fa in CONSUMABLES:
            th_en, th_fa = themes[slot % 6]
            iid = f"it_g13_{d}_{slot:02d}"
            k_pct, k_min = VARIANT[var]
            if kind == "buff":
                eff = {"type": "buff", "stat": stat, "pct": round(PCT[stat][d] * k_pct, 3), "minutes": int(MINUTES[d] * k_min)}
            elif kind == "konpaku":
                eff = {"type": "konpaku", "minutes": KONPAKU_MIN[d]}
            elif kind == "xp":
                eff = {"type": "xp", "amount": XP_AMOUNT[d]}
            else:
                eff = {"type": "bond", "amount": BOND_AMOUNT[d]}
            out.append((diff, consumable(iid, rar, int(price * (1.0 + 0.1 * "ABC".index(var))), eff, f"{en} of {th_en}", f"{fa} {th_fa}")))
            slot += 1
        for stat, stat2, ring, en, fa in ACCESSORIES:
            th_en, th_fa = themes[slot % 6]
            iid = f"ac13_g{d}_{slot:02d}"
            out.append((diff, accessory(iid, rar, price * 3, f"{en} of {th_en}", f"{fa} {th_fa}", stat, ACC_MAIN[d], stat2, ACC_SECOND[d] if stat2 else 0,
                                        ring, LEVEL_REQ[d])))
            slot += 1
        for kind, en, fa in RELICS:
            th_en, th_fa = themes[slot % 6]
            iid = f"it_g13_{d}_{slot:02d}"
            out.append((diff, relic(iid, rar, price * 4, kind, RELIC_V[kind][d], f"{en} of {th_en}", f"{fa} {th_fa}")))
            slot += 1
    return out


# ====================================================================================================== items: exclusive sets
# Hitsugaya (strongest), then Matsumoto and Urahara (weaker). Not tradeable, never dropped.
def exclusive_items() -> dict:
    """{'hitsugaya': [(item, qty)], 'matsumoto': [...], 'urahara': [...]}  -- NEW items only."""
    A, C, R, X = accessory, consumable, relic, consumable
    h = [
        A("ac13_t01", "Mythic", 60000, "Hyōrinmaru Ice-Dragon Crest", "نشان اژدهای یخ هیورین‌مارو", "zanjutsu", 58, "kido", 30, False, 80, False),
        A("ac13_t02", "Mythic", 60000, "Daiguren Frozen Wings", "بال‌های یخ‌زده‌ی دایگورن", "kido", 56, "zanjutsu", 28, False, 80, False),
        A("ac13_t03", "Mythic", 56000, "Tenth Division Captain's Badge", "نشان کاپیتان دسته‌ی دهم", "zanjutsu", 50, "hoho", 26, True, 80, False),
        A("ac13_t04", "Mythic", 56000, "Heavenly Guardian's Ice Ring", "انگشتر یخ نگهبان آسمان", "reiatsu", 54, "kido", 24, True, 80, False),
        _base("it_t13_05", "charm", "Tenth Division Frost Charm", "طلسم یخ دسته‌ی دهم", "Duel charm: one extra Konpaku life for 180 minutes.",
              "طلسم دوئل: ۱۸۰ دقیقه یک جان کونپاکوی اضافه.", "Mythic", 30000, effect={"type": "konpaku", "minutes": 180}, tradeable=False),
        _base("it_t13_06", "charm", "Heavenly Guardian's Snowflake Charm", "طلسم دانه‌ی برف نگهبان آسمان", "Duel charm: one extra Konpaku life for 240 minutes.",
              "طلسم دوئل: ۲۴۰ دقیقه یک جان کونپاکوی اضافه.", "Mythic", 36000, effect={"type": "konpaku", "minutes": 240}, tradeable=False),
        R("it_t13_07", "Mythic", 70000, "def", 0.14, "Captain's Haori of the Tenth", "هائوری کاپیتان دسته‌ی دهم", False),
        R("it_t13_08", "Mythic", 70000, "dmg", 0.14, "Heart of the Frozen Heavens", "قلب آسمان یخ‌زده", False),
        R("it_t13_09", "Mythic", 70000, "xp", 0.18, "Prodigy's Seal", "مهر نابغه", False),
        X("it_t13_10", "Mythic", 20000, {"type": "buff", "stat": "def", "pct": 0.20, "minutes": 180}, "Hyōrinmaru Frost Elixir", "اکسیر یخ هیورین‌مارو", False),
        X("it_t13_11", "Mythic", 20000, {"type": "buff", "stat": "dmg", "pct": 0.22, "minutes": 180}, "Sennen Hyōro Draught", "جرعه‌ی هیورو هزارساله", False),
        X("it_t13_12", "Mythic", 20000, {"type": "buff", "stat": "crit", "pct": 0.15, "minutes": 180}, "Heavenly Guardian's Focus", "تمرکز نگهبان آسمان", False),
        X("it_t13_13", "Mythic", 20000, {"type": "buff", "stat": "xp", "pct": 0.30, "minutes": 180}, "Captain's Scroll of Ice", "طومار یخ کاپیتان", False),
        X("it_t13_14", "Mythic", 24000, {"type": "bond", "amount": 150}, "Daiguren Core", "هسته‌ی دایگورن", False),
    ]
    m = [
        A("ac13_m01", "Legendary", 22000, "Haineko Ash Locket", "قاب خاکستر هاینکو", "zanjutsu", 30, "hoho", 14, False, 50, False),
        A("ac13_m02", "Legendary", 22000, "Matsumoto's Lieutenant Badge", "نشان معاون ماتسوموتو", "hoho", 28, "zanjutsu", 12, True, 50, False),
        A("ac13_m03", "Epic", 9000, "Sake Gourd Charm Chain", "زنجیر کدوی ساکه", "reiatsu", 22, "hoho", 8, False, 30, False),
        _base("it_m13_04", "charm", "Cat Ash Charm", "طلسم خاکستر گربه", "Duel charm: one extra Konpaku life for 120 minutes.",
              "طلسم دوئل: ۱۲۰ دقیقه یک جان کونپاکوی اضافه.", "Legendary", 12000, effect={"type": "konpaku", "minutes": 120}, tradeable=False),
        R("it_m13_05", "Legendary", 24000, "drop", 0.13, "Ash Veil Relic", "یادگار پرده‌ی خاکستر", False),
        R("it_m13_06", "Legendary", 24000, "coin", 0.15, "Sake Fortune Idol", "تندیس بخت ساکه", False),
        X("it_m13_07", "Legendary", 9000, {"type": "buff", "stat": "dmg", "pct": 0.12, "minutes": 90}, "Haineko Ash Brew", "دم‌کرده‌ی خاکستر هاینکو", False),
        X("it_m13_08", "Legendary", 9000, {"type": "buff", "stat": "xp", "pct": 0.16, "minutes": 90}, "Lieutenant's Sake", "ساکه‌ی معاون", False),
        X("it_m13_09", "Legendary", 9000, {"type": "buff", "stat": "def", "pct": 0.10, "minutes": 90}, "Ashen Veil Mist", "مه‌ی پرده‌ی خاکستر", False),
        X("it_m13_10", "Legendary", 9000, {"type": "buff", "stat": "drop", "pct": 0.18, "minutes": 90}, "Lucky Cat Whisker", "سبیل گربه‌ی خوش‌شانس", False),
    ]
    u = [
        A("ac13_u01", "Legendary", 22000, "Benihime Tassel", "منگوله‌ی بنی‌هیمه", "kido", 32, "zanjutsu", 14, False, 50, False),
        A("ac13_u02", "Legendary", 22000, "Kisuke's Shop Key Ring", "حلقه‌ی کلید فروشگاه کیسوکه", "kido", 26, "hoho", 12, True, 50, False),
        A("ac13_u03", "Epic", 9000, "Hat-and-Clogs Pin", "سنجاق کلاه و گیوه", "reiatsu", 24, "kido", 10, False, 30, False),
        _base("it_u13_04", "charm", "Urahara Shop Voucher", "کوپن فروشگاه اوراهارا", "Duel charm: one extra Konpaku life for 120 minutes.",
              "طلسم دوئل: ۱۲۰ دقیقه یک جان کونپاکوی اضافه.", "Legendary", 12000, effect={"type": "konpaku", "minutes": 120}, tradeable=False),
        R("it_u13_05", "Legendary", 24000, "dmg", 0.045, "Hollowfication Research Notes", "یادداشت‌های پژوهش هالوفیکیشن", False),
        R("it_u13_06", "Legendary", 24000, "drop", 0.13, "Shop Ledger of Secrets", "دفتر اسرار فروشگاه", False),
        X("it_u13_07", "Legendary", 9000, {"type": "buff", "stat": "def", "pct": 0.12, "minutes": 90}, "Urahara's Gikongan Pack", "بسته‌ی گیکونگان اوراهارا", False),
        X("it_u13_08", "Legendary", 9000, {"type": "buff", "stat": "dmg", "pct": 0.12, "minutes": 90}, "Experimental Reiatsu Tonic", "نوشدارو ریاتسوی آزمایشی", False),
        X("it_u13_09", "Legendary", 9000, {"type": "buff", "stat": "xp", "pct": 0.16, "minutes": 90}, "Kisuke's Blueprint", "نقشه‌ی کیسوکه", False),
        X("it_u13_10", "Legendary", 10000, {"type": "bond", "amount": 70}, "Gigai Training Ration", "جیره‌ی تمرین گیگای", False),
    ]

    def qty(it):  # equipment and relics once; charms and consumables in a stack
        return 1 if it["category"] in ("accessory", "relic") else (5 if it["category"] == "charm" else 10)
    return {"hitsugaya": [(i, qty(i)) for i in h], "matsumoto": [(i, qty(i)) for i in m], "urahara": [(i, qty(i)) for i in u]}


# items that already exist in the game and belong to these characters (checked at gift time: a missing id is skipped)
EXISTING = {
    "hitsugaya": ["ac_160", "ac_225", "ac_226", "ac_475"],
    "matsumoto": ["ac_227", "ac_228", "ac_309"],
    "urahara": ["ac_279", "ac_280", "ac_281", "ac_358", "it_r040", "it_r041"],
}
SET_NAMES = {"hitsugaya": ("ست توشیرو هیتسوگایا", "Toshiro Hitsugaya set"), "matsumoto": ("آیتم‌های رانگیکو ماتسوموتو", "Rangiku Matsumoto items"),
             "urahara": ("آیتم‌های کیسوکه اوراهارا", "Kisuke Urahara items")}


# ====================================================================================================== installs
def _install_dungeons():
    import data_crafting as C
    import data_items as I
    import data_races as R
    import service_crafting as SCR
    from data_weapons import PRICE as WPRICE, RARITIES
    from dec13_patch import key_item, key_recipes

    new_recipes = []
    for n, (d, (fa, en, lvl, stages, boss)) in enumerate(DUNGEONS13B.items()):
        if d in R.DUNGEONS:
            continue
        R.DUNGEONS[d] = {"fa": fa, "en": en, "level": lvl, "stages": stages}
        R.DUNGEON_ENEMIES[d] = {"race": None, "boss": boss, "enemies": foes_for(n)}
        for lst in {id(I.DUNGEON_IDS): I.DUNGEON_IDS, id(C.DUNGEON_IDS): C.DUNGEON_IDS}.values():
            if d not in lst:
                lst.append(d)
        k = key_cost_k(lvl)
        C._KEY_COST_K[d] = k
        key_ids = {}
        for i in range(5):
            it = key_item(d, fa, en, i, WPRICE, RARITIES)
            it["_id"] = it["item_id"] = f"it_k13b_{d}_{i}"
            I.ALL[it["_id"]] = it
            I.ITEMS.append(it)
            key_ids[i] = it["_id"]
        new_recipes += key_recipes(d, C.DUNGEON_IDS.index(d), key_ids, k)
    SCR.RECIPES.extend(new_recipes)
    SCR.RECIPE_BY_ID.update({r["id"]: r for r in new_recipes})


def _register(it: dict, diff: str = None):
    """A dungeon special goes to DG_SPECIAL; a tradeable accessory or relic joins the normal drop pools of its colour; an exclusive item
    (special=True) is in no pool at all."""
    import data_items as I
    if it["_id"] in I.ALL:
        return
    I.ITEMS.append(it)
    I.ALL[it["_id"]] = it
    if it.get("special"):
        return
    if it["category"] == "dungeon":
        I.DG_SPECIAL[diff].append(it["_id"])
    else:
        I.BY_RARITY[it["rarity"]].append(it["_id"])
        (I._ACC_POOL if it["category"] == "accessory" else I._REST_POOL)[it["rarity"]].append(it["_id"])


def _install_items():
    for diff, it in general_items():
        _register(it, diff)
    for pack in exclusive_items().values():
        for it, _q in pack:
            _register(it)


def _install_events():
    import data_war as WR
    import data_world as W
    for k in EVENTS13B:
        if k in W.EVENTS:
            continue
        e = event_def(k)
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
        for modname, attr, i in (("locale_extras", "FA", 0), ("locale_extras", "EN", 1), ("locale_fa", "FA", 0), ("locale_en", "EN", 1)):
            try:
                d = getattr(__import__(modname), attr)
                d[f"ev_{k}_name"], d[f"ev_{k}_desc"] = e["name"][i], e["desc"][i]
            except Exception:
                pass


def install() -> bool:
    ok = True
    for name, fn in (("dungeons", _install_dungeons), ("items", _install_items), ("events", _install_events)):
        try:
            fn()
            log.info("dec13b: %s installed", name)
        except Exception:
            ok = False
            log.exception("dec13b: %s failed; the rest still installs", name)
    return ok


# ====================================================================================================== the gift
def gift_plan() -> dict:
    """{uid: {set: [(item id, qty)]}}. The admin gets the Hitsugaya set and the two weaker sets; only ids that exist are listed."""
    from data_items import ALL
    new = exclusive_items()
    plan = {}
    for st in ("hitsugaya", "matsumoto", "urahara"):
        rows = [(i, 1) for i in EXISTING[st] if i in ALL] + [(it["_id"], q) for it, q in new[st] if it["_id"] in ALL]
        plan[st] = rows
    return {GIFT_ADMIN_ID: plan}


def _recipients() -> list:
    from config import settings
    return list(dict.fromkeys(x for x in (GIFT_ADMIN_ID, OWNER_FALLBACK_ID, int(settings.owner_id or 0)) if x))


def notice_text(uid_name: str, given: dict, lang: str) -> str:
    from data_items import ALL
    fa = lang == "fa"
    head = (f"🎁 <b>هدیه‌ی ویژه به {uid_name} داده شد</b>" if fa else f"🎁 <b>A special gift was given to {uid_name}</b>")
    parts = [head]
    total = 0
    for st, rows in given.items():
        if not rows:
            continue
        parts.append("\n<b>" + SET_NAMES[st][0 if fa else 1] + "</b>")
        for iid, q in rows:
            it = ALL.get(iid) or {}
            parts.append(f"• {it.get('name_fa' if fa else 'name_en', iid)}" + (f" ×{q}" if q > 1 else ""))
            total += q
    parts.append("\n" + (f"جمعاً {total} آیتم به کوله‌ی بازیکن اضافه شد." if fa else f"{total} items in all were added to the bag."))
    return "\n".join(parts)


async def gift_once(bot) -> bool:
    """Hand the sets out once. Returns True when it is done (or was done before), False when the admin has no character yet."""
    from database import col
    from service_economy import inv_add
    from service_player import get_char
    plan = gift_plan()
    done = True
    for uid, sets in plan.items():
        marker = f"dec13b_gift_{GIFT_VERSION}_{uid}"
        if await col("migrations").find_one({"_id": marker}):
            continue
        if not await get_char(uid):
            done = False   # not registered yet: try again later
            continue
        try:
            await col("migrations").insert_one({"_id": marker, "at": int(time.time())})   # claim first: a restart can never give it twice
        except Exception:
            continue
        for rows in sets.values():
            for iid, q in rows:
                await inv_add(uid, iid, q, force=True, keep=True)
        log.info("dec13b: gift given to %s (%s items)", uid, sum(q for rows in sets.values() for _, q in rows))
        u = await col("users").find_one({"telegram_id": uid}, {"first_name": 1, "username": 1}) or {}
        who = ("@" + u["username"]) if u.get("username") else (u.get("first_name") or str(uid))
        for rcpt in _recipients():
            ru = await col("users").find_one({"telegram_id": rcpt}, {"lang": 1}) or {}
            lang = "fa" if (ru.get("lang") or "fa") == "fa" else "en"
            try:
                await bot.send_message(rcpt, notice_text(f"{who} (<code>{uid}</code>)", sets, lang))
            except Exception:
                log.warning("dec13b: could not message %s", rcpt)
    return done


async def gift_loop(bot, stop: asyncio.Event):
    """Background task: tries now, then every 5 minutes until the admin has a character and the gift is given."""
    await asyncio.sleep(12)
    while not stop.is_set():
        try:
            if await gift_once(bot):
                return
        except Exception:
            log.exception("dec13b: gift failed; will retry")
        try:
            await asyncio.wait_for(stop.wait(), timeout=300)
        except asyncio.TimeoutError:
            pass
