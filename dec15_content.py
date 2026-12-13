"""Dec 15 content: 26 dungeons and 36 world events (pure data; installed by dec15_patch)."""

# id|fa|en|level|stages|boss fa|boss en|enemy fa,en ; x3
_D = """
sewers|فاضلاب روکونگای|Rukongai Sewers|12|4|موش‌خوار لجنی|Sludge Ratking|موش روحی,Spirit Rat;لجن زنده,Living Sludge;دزد زیرزمینی,Tunnel Thief
bamboo|جنگل خیزران مه‌آلود|Misty Bamboo Grove|16|4|شکارچی خیزران|Bamboo Stalker|روباه روحی,Spirit Fox;هالوی نی‌زار,Reed Hollow;راهزن جنگل,Grove Bandit
hospital|بیمارستان متروک کاراکورا|Abandoned Karakura Clinic|22|4|پرستار بی‌چهره|The Faceless Nurse|روح بیمار,Ailing Spirit;هالوی سرنگ‌دار,Needle Hollow;سایه‌ی راهرو,Corridor Shade
school|دبیرستان نیمه‌شب|Midnight High School|28|5|ناظم شبح|The Ghost Warden|شاگرد گم‌شده,Lost Pupil;هالوی نیمکت,Desk Hollow;زنگ نفرین‌شده,Cursed Bell
sewing|کارگاه عروسک‌های ریروکا|Riruka's Toy Workshop|38|5|خرس دوخته‌ی غول|Giant Stitched Bear|عروسک سوزنی,Pin Doll;سرباز اسباب‌بازی,Toy Soldier;قیچی زنده,Living Scissors
well|چاه پوچ|The Hollow Well|45|5|مار تهِ چاه|Serpent of the Well|زالوی روح,Soul Leech;هالوی تاریکی,Gloom Hollow;پژواک غرق‌شده,Drowned Echo
forest_menos|جنگل منوس|Menos Forest|52|6|آجوکاس پیر|Elder Adjuchas|آجوکاس وحشی,Feral Adjuchas;جیلیان جوان,Young Gillian;هالوی شنی,Sand Hollow
central46|تالار شورای ۴۶|Chamber of Central 46|63|6|قاضی سایه|The Shadow Magistrate|نگهبان شورا,Council Guard;طومار اتهام,Writ of Charge;کاتب فاسد,Corrupt Clerk
senzai|برج توبه|Senzaikyū Tower|70|6|جلاد برج|The Tower Executioner|زندانبان,Jailer;سنگ روح‌بُر,Sekkiseki Golem;زنجیر زنده,Living Chain
muken|طبقه‌ی موکن|Muken Depths|78|7|زندانی بی‌نام|The Nameless Convict|سایه‌ی محکوم,Condemned Shade;مهر متحرک,Walking Seal;نگهبان ظلمت,Dark Warden
desert|بیابان شب ابدی|Eternal Night Desert|86|7|کرم شن غول‌پیکر|Colossal Sand Wyrm|عقرب استخوانی,Bone Scorpion;رونورو,Runuganga;هالوی تپه,Dune Hollow
tres|برج سه‌کولمیلو|Tres Cifras Tower|94|7|پریوارون طردشده|The Exiled Privaron|فراسیون خسته,Weary Fracción;نومروس,Numeros;ماسک سرگردان,Drifting Mask
schrift|دبیرخانه‌ی شریفت|Schrift Archive|102|8|کاتب حروف|The Letter Scribe|سرباز کوئینسی,Quincy Soldat;حرف زنده,Living Letter;صلیب نقره,Silver Cross
schatten|سایه‌شهر|Schatten City|112|8|فرمانده سایه|Shadow Marshal|سولدات سایه,Shade Soldat;یاغرمزه,Jagdarmee;تیرانداز بام,Roof Sniper
hell_bank|ساحل دوزخ|Shores of Hell|122|8|ارباب زنجیر دوزخ|Lord of Hell's Chains|توگابیتو,Togabito;کوشانادا,Kushanāda;اسکلت محکوم,Damned Bones
vizard_maze|هزارتوی درون|Inner Mask Maze|133|9|هالوی درونی مطلق|The Absolute Inner Hollow|خود وارونه,Inverted Self;ماسک خندان,Grinning Mask;برج کج,Tilted Spire
phoenix|آشیانه‌ی شاهین سوزان|Burning Hawk Roost|145|9|ققنوس سوکیوکو|Sōkyoku Phoenix|جوجه‌ی آتش,Fire Fledgling;نگهبان خاکستر,Ash Guard;شعله‌ی پرنده,Flying Flame
time_well|گرداب زمان|Vortex of Time|160|10|ساعت‌ساز ابدی|The Eternal Clockmaker|ثانیه‌ی گمشده,Lost Second;سایه‌ی دیروز,Shade of Yesterday;چرخ‌دنده‌ی روح,Soul Gear
zero_hot|چشمه‌ی داغ گروه صفر|Zero Division Springs|175|10|نگهبان چشمه|Keeper of the Springs|بخار زنده,Living Steam;شاگرد کیرینجی,Kirinji's Aide;ماهی روح,Spirit Koi
zero_loom|کارگاه بافنده‌ی سلطنتی|The Royal Loom|192|10|عنکبوت ابریشم روح|Soul Silk Spider|نخ برنده,Cutting Thread;سوزن‌دار,Needle Bearer;آدمک پارچه,Cloth Husk
zero_bell|معبد ناقوس نام‌ها|Shrine of Named Bells|212|10|راهب ناقوس|The Bell Monk|پژواک نام,Echo of a Name;تیغ بی‌صاحب,Ownerless Blade;نگهبان معبد,Shrine Guard
mimihagi|غار دست راست|Cave of the Right Hand|245|10|چشم خاموش|The Silent Eye|انگشت سیاه,Black Finger;سایه‌ی ساکن,Still Shade;پرستنده‌ی کهن,Ancient Devotee
almighty|کاخ آینده‌بین|Palace of the Almighty|275|10|سایه‌ی قادر مطلق|Shadow of the Almighty|آینده‌ی شکسته,Broken Future;چشم ناظر,Watching Eye;نگهبان اشوالت,Auswählen Guard
linchpin|ستون جهان‌ها|The Linchpin of Worlds|290|10|قلب ستون|Heart of the Linchpin|ترک جهان,World Fracture;نگهبان تعادل,Balance Warden;ذره‌ی آفرینش,Mote of Creation
dragon_grave|گورستان زانپاکتوها|Graveyard of Zanpakutō|200|10|تیغ فراموش‌شده|The Forgotten Blade|دسته‌ی زنگ‌زده,Rusted Hilt;روح شمشیر,Blade Spirit;غلاف خالی,Empty Sheath
harbor|بندر ارواح سرگردان|Harbor of Wandering Souls|33|5|ناخدای بی‌لنگر|The Anchorless Captain|ملوان شبح,Ghost Sailor;هالوی موج,Wave Hollow;فانوس‌دار,Lantern Keeper
"""

DUNGEONS15 = {}
for _line in _D.strip().splitlines():
    _i, _fa, _en, _lv, _st, _bfa, _ben, _foes = _line.split("|")
    DUNGEONS15["x5_" + _i] = (_fa, _en, int(_lv), int(_st), (_bfa, _ben), [tuple(x.split(",")) for x in _foes.split(";")], max(2, int(_lv) // 6))

# type: (desc fa, desc en, points, (enemy, drop, xp, coin), win(threat, stability), loss)
TYPES = {
    "D": ("دانجن پاک کنید؛ دراپ بیشتر است.", "Clear dungeons; richer drops.", {"dungeon_clear": 5, "elite_win": 2, "key": 1}, (1.2, 1.4, 1.15, 1.0), (-10.0, 8.0), (8.0, -7.0)),
    "B": ("باس‌ها را بزنید؛ تجربه بیشتر است.", "Hit bosses; richer XP.", {"boss_hit": 3, "elite_win": 2, "pve_win": 1}, (1.3, 1.2, 1.4, 1.0), (-12.0, 8.0), (10.0, -9.0)),
    "E": ("نخبه‌ها را بزنید؛ دراپ و تجربه.", "Beat elites; drops and XP.", {"elite_win": 4, "boss_hit": 2, "pve_win": 1}, (1.3, 1.35, 1.25, 1.0), (-11.0, 7.0), (9.0, -8.0)),
    "P": ("دوئل کنید؛ تجربه و سکه.", "Duel; XP and coins.", {"pvp_win": 4, "boss_hit": 1, "pve_win": 1}, (1.0, 1.0, 1.3, 1.25), (0.0, 12.0), (2.0, -6.0)),
    "X": ("کاوش کنید و کلید بیابید؛ سکه بیشتر است.", "Explore and find keys; more coins.", {"explore": 3, "key": 2, "pve_win": 1}, (1.0, 1.2, 1.1, 1.35), (0.0, 13.0), (2.0, -6.0)),
}

# id|icon|fa|en|type|war of|story fa|story en
_E = """
moon_fair|🎑|بازار ماه کامل|Full Moon Fair|X|soul_bazaar|زیر ماه کامل بازاری برپا شده.|A market opens under the full moon.
plum_snow|🌨️|برف شکوفه‌ی آلو|Plum Blossom Snow|X|blade_festival|برف و شکوفه با هم می‌بارند.|Snow and blossoms fall together.
bell_night|🔔|شب ناقوس‌ها|Night of Bells|X|wanderers_road|ناقوس‌ها بی‌دلیل می‌نوازند.|Bells ring on their own.
kite_day|🪁|روز بادبادک‌ها|Kite Day|X|sokyoku_day|آسمان پر از بادبادک است.|The sky fills with kites.
tea_week|🍵|هفته‌ی چای اوکیتاکه|Ukitake's Tea Week|X|mask_masquerade|اوکیتاکه همه را مهمان کرده.|Ukitake invites everyone.
candy_hunt|🍬|شکار آب‌نبات روح|Soul Candy Hunt|X|soul_olympics|آب‌نبات‌ها در شهر پخش شده‌اند.|Soul candies are scattered about.
cat_parade|🐈‍⬛|رژه‌ی گربه‌ی سیاه|Black Cat Parade|X|fullbring_rush|گربه‌ای همه را دنبال خود می‌کشد.|A cat leads the whole town.
chappy_day|🐰|روز چاپی|Chappy Day|X|soul_bazaar|روکیا جشن چاپی گرفته.|Rukia throws a Chappy party.
sword_cup|🏆|جام شمشیر|The Sword Cup|P|soul_olympics|میدان مبارزه باز شده.|The arena is open.
kenpachi_call|⚔️|فراخوان کنپاچی|Kenpachi's Challenge|P|shinigami_drill|کنپاچی حریف می‌خواهد.|Kenpachi wants an opponent.
rank_war|🎖️|نبرد کرسی‌ها|War of Seats|P|bankai_trial|کرسی‌ها دوباره تقسیم می‌شوند.|Seats are up for grabs.
hakuda_fest|👊|جشنواره‌ی هاکودا|Hakuda Festival|P|shinigami_drill|امروز مشت حرف می‌زند.|Today fists do the talking.
shadow_duel|🌓|دوئل سایه‌ها|Shadow Duels|P|mask_masquerade|سایه‌ها جدا می‌جنگند.|Shadows fight on their own.
rat_plague|🐀|طاعون موش‌های روح|Spirit Rat Plague|E|hunting_season|موش‌ها انبارها را گرفته‌اند.|Rats overrun the storehouses.
sand_storm|🏜️|طوفان شن هوئکو|Hueco Sandstorm|E|hollow_tide|شن همه‌جا را پوشانده.|Sand covers everything.
bone_tide|🦴|موج استخوان|Bone Tide|E|hollow_tide|استخوان‌ها راه می‌روند.|The bones are walking.
fraccion_raid|🐺|یورش فراسیون‌ها|Fracción Raid|E|arrancar_raid|فراسیون‌ها بی‌اجازه آمده‌اند.|Fracciones strike unbidden.
red_fog|🩸|مه سرخ|Crimson Fog|E|garganta|مهی سرخ دید را بسته.|A red fog blinds the city.
soldat_march|🪖|رژه‌ی سولدات‌ها|March of the Soldat|E|wandenreich|صدای پوتین از سایه می‌آید.|Boots echo from the shadows.
wild_reishi|🌪️|گردباد ریشی|Reishi Cyclone|E|reishi_storm|ریشی دور خود می‌پیچد.|Reishi spins out of control.
kasumi_hunt|🌫️|شکار در مه|Hunt in the Haze|E|hunting_season|شکارچی و شکار یکی شده‌اند.|Hunter and prey blur.
yamamoto_ember|🔥|اخگر پیر|The Old Ember|B|sokyoku_day|هوا ناگهان خشک و داغ شده.|The air turns dry and hot.
vasto_roar|🦁|غرش واستو لورد|Vasto Lorde Roar|B|garganta_storm|غرشی زمین را لرزاند.|A roar shakes the ground.
aizen_mirror|🪞|آینه‌ی آیزن|Aizen's Mirror|B|arrancar_raid|هیچ‌کس به چشمش اعتماد ندارد.|Nobody trusts their eyes.
barragan_rot|⏳|پوسیدگی باراگان|Barragan's Decay|B|winter_war|همه‌چیز زود پیر می‌شود.|Everything ages too fast.
yhwach_shadow|👁️|سایه‌ی یهواخ|Yhwach's Shadow|B|wandenreich|آینده تاریک دیده می‌شود.|The future looks dark.
ulquiorra_rain|🦇|باران اولکیورا|Ulquiorra's Rain|B|black_eclipse|زیر آسمان لاس نوچس باران می‌بارد.|Rain falls under Las Noches.
grimmjow_hunt|🐆|شکار گریمجو|Grimmjow's Hunt|B|arrancar_raid|پلنگ آبی دنبال دعواست.|The blue panther wants a fight.
nnoitra_blade|🌙|داس نویترا|Nnoitra's Crescent|B|garganta|هلالی از فولاد می‌چرخد.|A crescent of steel spins.
token_vault|🗝️|گنج‌خانه‌ی گشوده|The Open Vault|D|dungeon_surge|قفل‌ها یک‌شبه باز شدند.|The locks opened overnight.
deep_call|🕯️|ندای ژرفا|Call of the Deep|D|dangai|صدایی از زیر زمین می‌آید.|A voice calls from below.
ruin_rush|🏚️|هجوم به ویرانه‌ها|Ruin Rush|D|dungeon_surge|ویرانه‌های تازه پیدا شده‌اند.|New ruins have surfaced.
gate_storm|⛩️|طوفان دروازه‌ها|Gate Storm|D|hell_open|دروازه‌ها پی‌درپی باز می‌شوند.|Gates keep tearing open.
lost_archive|📜|بایگانی گمشده|The Lost Archive|D|king_fall|نقشه‌های قدیمی پیدا شده.|Old maps have turned up.
forge_night|⚒️|شب کوره‌ها|Night of Forges|D|bankai_trial|صدای چکش تا صبح می‌آید.|Hammers ring till dawn.
soul_drought|🍂|خشکسالی ارواح|Spirit Drought|D|dangai|گنج‌ها از دل خاک بیرون زده‌اند.|The dry earth bares its treasures.
"""

EVENTS15 = [tuple(line.split("|")) for line in _E.strip().splitlines()]
