export type Lang = 'en' | 'fa';
export type StatKey = 'zanjutsu' | 'kido' | 'hakuda' | 'hoho' | 'reiatsu';
export type RaceKey = 'shinigami' | 'quincy' | 'hollow' | 'arrancar' | 'fullbringer' | 'human' | 'visored';
export type ElementKey = 'fire' | 'ice' | 'lightning' | 'earth' | 'water' | 'poison' | 'shadow' | 'light';
export type Rarity = 'Common' | 'Uncommon' | 'Rare' | 'Epic' | 'Legendary' | 'Mythic';
export type WorldRealm = 'soul_society' | 'hueco_mundo' | 'human_world';

export const STATS: StatKey[] = ['zanjutsu', 'kido', 'hakuda', 'hoho', 'reiatsu'];

export const STAT_ICON: Record<StatKey, string> = {
  zanjutsu: '⚔️',
  kido: '🔮',
  hakuda: '🛡️',
  hoho: '💨',
  reiatsu: '✨',
};

export const STAT_LABEL: Record<StatKey, { en: string; fa: string }> = {
  zanjutsu: { en: 'Zanjutsu', fa: 'زنجوتسو' },
  kido: { en: 'Kidō', fa: 'کیدو' },
  hakuda: { en: 'Hakuda', fa: 'هاکودا' },
  hoho: { en: 'Hohō', fa: 'هوهو' },
  reiatsu: { en: 'Reiatsu', fa: 'ریاتسو' },
};

export const LEVEL_GATES = [1, 15, 35, 60, 90];

export interface RaceDef {
  key: RaceKey;
  name_fa: string;
  name_en: string;
  desc_fa: string;
  desc_en: string;
  stats: Record<StatKey, number>;
  home: string;
  mods: Partial<Record<'dmg' | 'def' | 'hp' | 'kido' | 'crit' | 'pierce' | 'xp', number>>;
  evo: Array<{ fa: string; en: string; desc_en: string; desc_fa: string }>;
  locked: boolean;
}

export const RACES: Record<RaceKey, RaceDef> = {
  shinigami: {
    key: 'shinigami',
    name_fa: 'شینیگامی',
    name_en: 'Shinigami',
    desc_fa: 'نگهبان ارواح · +۵٪ کیدو، جنگجوی متعادل',
    desc_en: 'Guardian of souls · +5% Kidō, balanced fighter',
    stats: { zanjutsu: 8, kido: 9, hakuda: 5, hoho: 10, reiatsu: 8 },
    home: 'soul_society',
    mods: { kido: 1.05 },
    evo: [
      { fa: 'دانشجوی آکادمی', en: 'Academy Student', desc_en: 'The start of the Shinigami road', desc_fa: 'شروع راه شینیگامی' },
      { fa: 'افسر بی‌کرسی', en: 'Unseated Officer', desc_en: '+5% damage', desc_fa: '+۵٪ آسیب' },
      { fa: 'افسر کرسی‌دار', en: 'Seated Officer', desc_en: '+10% Kidō power', desc_fa: '+۱۰٪ قدرت کیدو' },
      { fa: 'ستوان', en: 'Lieutenant', desc_en: '+10% HP, Shunpo cooldown 3t', desc_fa: '+۱۰٪ جان، شونپو هر ۳ نوبت' },
      { fa: 'کاپیتان', en: 'Captain', desc_en: 'Bankai +1 turn, +10% damage', desc_fa: 'بانکای ۱ نوبت بیشتر، +۱۰٪ آسیب' },
    ],
    locked: false,
  },
  quincy: {
    key: 'quincy',
    name_fa: 'کوئینسی',
    name_en: 'Quincy',
    desc_fa: 'شکارچی هالو · تیرها دفاع را می‌شکنند',
    desc_en: 'Hollow hunter · arrows pierce 10% defense, +12% dmg',
    stats: { zanjutsu: 4, kido: 3, hakuda: 9, hoho: 10, reiatsu: 14 },
    home: 'wandenreich',
    mods: { pierce: 0.1, dmg: 1.12, def: 1.03, hp: 1.09 },
    evo: [
      { fa: 'شاگرد کوئینسی', en: 'Quincy Apprentice', desc_en: 'The start of the Quincy road', desc_fa: 'شروع راه کوئینسی' },
      { fa: 'کوئینسی', en: 'Quincy', desc_en: '+5% arrow damage', desc_fa: '+۵٪ قدرت تیر' },
      { fa: 'اشترن‌ریتر', en: 'Sternritter', desc_en: '+10% critical chance', desc_fa: '+۱۰٪ شانس ضربه‌ی کاری' },
      { fa: 'اشترن‌ریتر نخبه', en: 'Elite Sternritter', desc_en: 'Blut power ×1.5', desc_fa: 'بلوت ×۱٫۵' },
      { fa: 'شوتس‌اشتافل', en: 'Schutzstaffel', desc_en: '+15% damage, +10% pierce', desc_fa: '+۱۵٪ آسیب، +۱۰٪ نفوذ' },
    ],
    locked: false,
  },
  hollow: {
    key: 'hollow',
    name_fa: 'هالو',
    name_en: 'Hollow',
    desc_fa: 'روحِ گرسنه · سرو و هاکودای بالا',
    desc_en: 'The hungry soul · Cero & high Hakuda',
    stats: { zanjutsu: 6, kido: 2, hakuda: 10, hoho: 9, reiatsu: 13 },
    home: 'hueco_mundo',
    mods: { dmg: 0.9, hp: 0.92 },
    evo: [
      { fa: 'هالو', en: 'Hollow', desc_en: 'The start of the Hollow road', desc_fa: 'شروع راه هالو' },
      { fa: 'گیلیان', en: 'Gillian', desc_en: '+15% HP', desc_fa: '+۱۵٪ جان' },
      { fa: 'آجوکاس', en: 'Adjuchas', desc_en: '+10% damage', desc_fa: '+۱۰٪ آسیب' },
      { fa: 'واستو لورد', en: 'Vasto Lorde', desc_en: 'Heals 3% HP every turn', desc_fa: 'هر نوبت ۳٪ جان برمی‌گردد' },
      { fa: 'آرانکار', en: 'Arrancar', desc_en: 'Resurrección lasts 1 more turn', desc_fa: 'رسورکسیون ۱ نوبت بیشتر' },
    ],
    locked: false,
  },
  arrancar: {
    key: 'arrancar',
    name_fa: 'آرانکار',
    name_en: 'Arrancar',
    desc_fa: 'هالوی بی‌ماسک · شمشیرزن سریع و سرو',
    desc_en: 'Unmasked Hollow · fast swordsman & Cero',
    stats: { zanjutsu: 10, kido: 2, hakuda: 8, hoho: 11, reiatsu: 9 },
    home: 'las_noches',
    mods: { dmg: 0.91, hp: 0.98 },
    evo: [
      { fa: 'نومروس', en: 'Números', desc_en: 'The start of the Arrancar road', desc_fa: 'شروع راه آرانکار' },
      { fa: 'فراسیون', en: 'Fracción', desc_en: '+10% damage', desc_fa: '+۱۰٪ آسیب' },
      { fa: 'پریوارون اسپادا', en: 'Privaron Espada', desc_en: 'Hierro: +10% defense', desc_fa: 'هیرو: +۱۰٪ دفاع' },
      { fa: 'اسپادا', en: 'Espada', desc_en: 'Gran Rey Cero: Cero ×1.3', desc_fa: 'گرن ری سرو: سرو ×۱٫۳' },
      { fa: 'سگوندا اتاپا', en: 'Segunda Etapa', desc_en: 'Resurrección +1 turn, +10% dmg', desc_fa: 'رسورکسیون ۱ نوبت بیشتر، +۱۰٪ آسیب' },
    ],
    locked: false,
  },
  fullbringer: {
    key: 'fullbringer',
    name_fa: 'فول‌برینگر',
    name_en: 'Fullbringer',
    desc_fa: 'روحِ اشیا · +۴٪ کریتیکال، +۱۲٪ جان',
    desc_en: 'Soul of objects · +4% crit chance, +12% HP',
    stats: { zanjutsu: 8, kido: 2, hakuda: 8, hoho: 10, reiatsu: 12 },
    home: 'karakura',
    mods: { crit: 0.04, hp: 1.12 },
    evo: [
      { fa: 'بیدارشده', en: 'Awakened', desc_en: 'The start of the Fullbringer road', desc_fa: 'شروع راه فول‌برینگر' },
      { fa: 'فول‌برینگر ماهر', en: 'Skilled Fullbringer', desc_en: '+5% critical chance', desc_fa: '+۵٪ شانس ضربه‌ی کاری' },
      { fa: 'براینگر', en: 'Bringer', desc_en: 'Bringer strike bleeds 60%', desc_fa: 'ضربه‌ی براینگر ۶۰٪ خونریزی' },
      { fa: 'استاد فول‌برینگ', en: 'Fullbring Master', desc_en: '+10% damage', desc_fa: '+۱۰٪ آسیب' },
      { fa: 'فول‌برینگ کامل', en: 'Complete Fullbring', desc_en: 'Release +1 turn, +10% HP', desc_fa: 'رهاسازی ۱ نوبت بیشتر، +۱۰٪ جان' },
    ],
    locked: false,
  },
  human: {
    key: 'human',
    name_fa: 'انسان / روح',
    name_en: 'Human / Soul',
    desc_fa: 'نشکن · +۱۰٪ تجربه، +۳٪ کریتیکال',
    desc_en: 'Unbreakable · +10% XP, +3% crit, +10% vs Hollows',
    stats: { zanjutsu: 9, kido: 3, hakuda: 8, hoho: 11, reiatsu: 9 },
    home: 'karakura',
    mods: { xp: 1.1, crit: 0.03, dmg: 1.06, def: 0.97, hp: 1.09 },
    evo: [
      { fa: 'روح سرگردان', en: 'Wandering Soul', desc_en: 'The start of the Human road', desc_fa: 'شروع راه انسان' },
      { fa: 'آگاه به ارواح', en: 'Spiritually Aware', desc_en: '+15% damage to Hollows', desc_fa: '+۱۵٪ آسیب به هالو' },
      { fa: 'مدیوم روحی', en: 'Spirit Medium', desc_en: 'Soul Strike ×1.8', desc_fa: 'ضربه‌ی روح ×۱٫۸' },
      { fa: 'انسان بیدار', en: 'Awakened Human', desc_en: '+15% HP', desc_fa: '+۱۵٪ جان' },
      { fa: 'نگهبان کاراکورا', en: 'Karakura Guardian', desc_en: 'Soul awakening +1 turn, +10% dmg', desc_fa: 'بیداری روح ۱ نوبت بیشتر، +۱۰٪ آسیب' },
    ],
    locked: false,
  },
  visored: {
    key: 'visored',
    name_fa: 'ویزورد',
    name_en: 'Visored',
    desc_fa: 'مرز میان دو جهان · +۱۵٪ آسیب و جان',
    desc_en: 'Border of two worlds · +15% dmg & HP',
    stats: { zanjutsu: 10, kido: 5, hakuda: 6, hoho: 10, reiatsu: 9 },
    home: 'karakura',
    mods: { dmg: 1.15, hp: 1.15 },
    evo: [
      { fa: 'هالوفیکیشن', en: 'Hollowfication', desc_en: 'Wild mask: 12% mask rage', desc_fa: 'ماسک وحشی: ۱۲٪ خشم ماسک' },
      { fa: 'حامل ماسک', en: 'Mask Bearer', desc_en: 'Mask rage 8%', desc_fa: 'خشم ماسک ۸٪' },
      { fa: 'ماسک مهارشده', en: 'Controlled Mask', desc_en: 'Mask rage 4%', desc_fa: 'خشم ماسک ۴٪' },
      { fa: 'استاد ماسک', en: 'Mask Master', desc_en: 'No mask rage, +2 mask turns', desc_fa: 'ماسک بدون خشم، ۲ نوبت بیشتر' },
      { fa: 'هالوفیکیشن کامل', en: 'Perfect Hollowfication', desc_en: '+10% dmg, Cero ×1.2', desc_fa: '+۱۰٪ آسیب، سرو ×۱٫۲' },
    ],
    locked: true,
  },
};

export interface RealmDef {
  id: WorldRealm;
  name_en: string;
  name_fa: string;
  subtitle_en: string;
  subtitle_fa: string;
  desc_en: string;
  desc_fa: string;
}

export const REALMS: Record<WorldRealm, RealmDef> = {
  soul_society: {
    id: 'soul_society',
    name_en: 'Soul Society',
    name_fa: 'سول‌سوسایتی',
    subtitle_en: 'Seireitei · Rukongai · Royal Palace',
    subtitle_fa: 'سیرایتی · روکونگای · کاخ سلطنتی',
    desc_en: 'Seat of the Gotei 13, spiritual academies, and ancient obsidian ramparts.',
    desc_fa: 'مقر گوتی ۱۳، آکادمی شینیگامی و دیوارهای باستانی سیرایتی.',
  },
  hueco_mundo: {
    id: 'hueco_mundo',
    name_en: 'Hueco Mundo',
    name_fa: 'هوئکو موندو',
    subtitle_en: 'Endless White Desert · Las Noches',
    subtitle_fa: 'بیابان سفید بی‌پایان · لاس‌نوچس',
    desc_en: 'Moonlit quartz wastes ruled by Menos, Adjuchas, and the Espada.',
    desc_fa: 'کویر مه‌آلود زیر ماه نقره‌ای؛ قلمرو منوس‌ها، آجوکاس و اسپادا.',
  },
  human_world: {
    id: 'human_world',
    name_en: 'Human World',
    name_fa: 'دنیای انسان‌ها',
    subtitle_en: 'Karakura Town · Shadow Rifts',
    subtitle_fa: 'کاراکورا تاون · شکاف‌های سایه',
    desc_en: 'High spiritual concentration ground where Hollows, Quincies, and Fullbringers collide.',
    desc_fa: 'کانون تمرکز ریاتسو؛ محل برخورد هالوها، کوئینسی‌ها و فول‌برینگرها.',
  },
};

export interface LocationDef {
  id: string;
  realm: WorldRealm;
  fa: string;
  en: string;
  desc_en: string;
  desc_fa: string;
  level: number;
  danger: 'Low' | 'Moderate' | 'High' | 'Extreme';
  danger_fa: 'کم' | 'متوسط' | 'زیاد' | 'بحرانی';
  enemies: Array<{ fa: string; en: string }>;
  race: RaceKey | null;
}

export const LOCATIONS: Record<string, LocationDef> = {
  soul_society: {
    id: 'soul_society',
    realm: 'soul_society',
    fa: 'دروازه‌ی سول‌سوسایتی',
    en: 'Soul Society Gate',
    desc_en: 'Outer spirit districts patrolled by wandering Plus souls and thugs.',
    desc_fa: 'نواحی بیرونی سول‌سوسایتی با ارواح سرگردان و راهزنان ریشی.',
    level: 1,
    danger: 'Low',
    danger_fa: 'کم',
    enemies: [
      { fa: 'پلاس گمشده', en: 'Lost Plus' },
      { fa: 'قلدر روکونگای', en: 'Rukongai Thug' },
      { fa: 'قاچاقچی ریشی', en: 'Reishi Smuggler' },
    ],
    race: null,
  },
  shinigami_academy: {
    id: 'shinigami_academy',
    realm: 'soul_society',
    fa: 'آکادمی شینئو',
    en: "Shin'ō Academy",
    desc_en: 'Training grounds for young Soul Reapers mastering Kidō and Zanjutsu.',
    desc_fa: 'میدان آموزش شینیگامی‌های تازه‌کار برای یادگیری کیدو و زنجوتسو.',
    level: 3,
    danger: 'Low',
    danger_fa: 'کم',
    enemies: [
      { fa: 'دانشجوی آکادمی شینئو', en: "Shin'ō Academy Cadet" },
      { fa: 'هالوی مصنوعی تمرینی', en: 'Artificial Training Hollow' },
      { fa: 'مربی کیدوی آکادمی', en: 'Academy Kidō Instructor' },
    ],
    race: null,
  },
  rukongai: {
    id: 'rukongai',
    realm: 'soul_society',
    fa: 'ناحیه‌ی ۸۰ روکونگای',
    en: 'Rukongai District 80',
    desc_en: 'Lawless outskirts where stray Hollows and exiled warriors prowl.',
    desc_fa: 'حاشیه‌ی بی‌قانون روکونگای؛ محل کمین هالوهای ولگرد و تبعیدی‌ها.',
    level: 5,
    danger: 'Moderate',
    danger_fa: 'متوسط',
    enemies: [
      { fa: 'هالوی ولگرد روکونگای', en: 'Rukongai Stray Hollow' },
      { fa: 'راهزن ناحیه‌های دور', en: 'Outer District Bandit' },
      { fa: 'شینیگامی تبعیدی', en: 'Exiled Shinigami' },
    ],
    race: null,
  },
  karakura: {
    id: 'karakura',
    realm: 'human_world',
    fa: 'کاراکورا تاون',
    en: 'Karakura Town',
    desc_en: 'Focal point of spiritual pressure in the living world.',
    desc_fa: 'نقطه‌ی کانونی فشار روحی در دنیای زندگان.',
    level: 8,
    danger: 'Moderate',
    danger_fa: 'متوسط',
    enemies: [
      { fa: 'نیمه‌هالو', en: 'Demi-Hollow' },
      { fa: 'جیباکورِی کینه‌جو', en: 'Vengeful Jibakurei' },
      { fa: 'کوئینسی رقیب', en: 'Rival Quincy' },
    ],
    race: null,
  },
  seireitei: {
    id: 'seireitei',
    realm: 'soul_society',
    fa: 'سیرایتی — مقر گوتی ۱۳',
    en: 'Seireitei — Gotei 13',
    desc_en: 'Fortified capital of the 13 Court Guard Squads.',
    desc_fa: 'پایتخت دژگونه‌ی ۱۳ جوخه‌ی گوتی.',
    level: 10,
    danger: 'Moderate',
    danger_fa: 'متوسط',
    enemies: [
      { fa: 'گشت اونمیتسوکیدو', en: 'Onmitsukidō Patroller' },
      { fa: 'شینیگامی جوخه‌ی ۱۱', en: '11th Division Brawler' },
      { fa: 'افسر بی‌کرسی گوته‌ی ۱۳', en: 'Unseated Gotei Officer' },
    ],
    race: null,
  },
  hueco_mundo: {
    id: 'hueco_mundo',
    realm: 'hueco_mundo',
    fa: 'بیابان هوئکو موندو',
    en: 'Hueco Mundo Desert',
    desc_en: 'Silent white dunes beneath the crescent moon where Menos roam.',
    desc_fa: 'تپه‌های شنی سفید زیر ماه هلالی؛ شکارگاه منوس‌ها و آجوکاس.',
    level: 20,
    danger: 'High',
    danger_fa: 'زیاد',
    enemies: [
      { fa: 'جیلیان (منوس گرانده)', en: 'Gillian (Menos Grande)' },
      { fa: 'آجوکاس شکارچی', en: 'Adjuchas Hunter' },
      { fa: 'هالوی کرم شنی', en: 'Sand-Worm Hollow' },
    ],
    race: 'hollow',
  },
  las_noches: {
    id: 'las_noches',
    realm: 'hueco_mundo',
    fa: 'قلعه‌ی لاس‌نوچس',
    en: 'Las Noches',
    desc_en: 'Obsidian citadel of the Espada and their Numeros legions.',
    desc_fa: 'دژ تاریک اسپادا و لشکر نومروس.',
    level: 35,
    danger: 'High',
    danger_fa: 'زیاد',
    enemies: [
      { fa: 'سرباز نومروس', en: 'Numeros Soldier' },
      { fa: 'جلاد اکسکیاس', en: 'Exequias Executioner' },
      { fa: 'اسپادای پریوارون', en: 'Privaron Espada' },
    ],
    race: 'hollow',
  },
  dangai: {
    id: 'dangai',
    realm: 'soul_society',
    fa: 'دنگای (جهان پرتگاه)',
    en: 'Dangai Precipice World',
    desc_en: 'Temporal corridor separating Soul Society from the Human World.',
    desc_fa: 'دالان زمانی میان سول‌سوسایتی و دنیای زندگان.',
    level: 45,
    danger: 'High',
    danger_fa: 'زیاد',
    enemies: [
      { fa: 'کوریو، جریان مهارکننده', en: 'Kōryū, the Restraining Current' },
      { fa: 'کوتوتسو، پاک‌کننده', en: 'Kōtotsu, the Cleaner' },
      { fa: 'روح گرفتار کوریو', en: 'Kōryū-Trapped Soul' },
    ],
    race: null,
  },
  wandenreich: {
    id: 'wandenreich',
    realm: 'human_world',
    fa: 'وندن‌رایش (امپراتوری سایه)',
    en: 'Wandenreich — Schatten Bereich',
    desc_en: 'Hidden shadow empire forged from condensed reishi.',
    desc_fa: 'امپراتوری پنهان در سایه‌ها ساخته‌شده از ریشی متراکم.',
    level: 55,
    danger: 'Extreme',
    danger_fa: 'بحرانی',
    enemies: [
      { fa: 'سولدات وندن‌رایش', en: 'Wandenreich Soldat' },
      { fa: 'شکارچی یاگدآرمه', en: 'Jagdarmee Hunter' },
      { fa: 'استرنریتر تازه‌کار', en: 'Novice Sternritter' },
    ],
    race: 'quincy',
  },
  royal_palace: {
    id: 'royal_palace',
    realm: 'soul_society',
    fa: 'کاخ سلطنتی (ریئوکیو)',
    en: 'Royal Palace (Reiōkyū)',
    desc_en: 'Floating sanctuaries guarded by Zero Division.',
    desc_fa: 'کاخ‌های معلق تحت حفاظت نیروی صفر.',
    level: 70,
    danger: 'Extreme',
    danger_fa: 'بحرانی',
    enemies: [
      { fa: 'نگهبان ریئوکیو', en: 'Reiōkyū Sentinel' },
      { fa: 'خدمتکار قصر کیرینجی', en: 'Kirinji Palace Attendant' },
      { fa: 'بافنده‌ی قصر شوتارا', en: "Shutara's Weaver" },
    ],
    race: null,
  },
  soul_king: {
    id: 'soul_king',
    realm: 'soul_society',
    fa: 'قلمرو شاه ارواح',
    en: 'Soul King Sanctum',
    desc_en: 'Apex of existence where primordial spiritual echoes collide.',
    desc_fa: 'اوج هستی؛ جایگاه پژواک‌های باستانی ریاتسو.',
    level: 90,
    danger: 'Extreme',
    danger_fa: 'بحرانی',
    enemies: [
      { fa: 'پرتو میمی‌هاگی', en: "Mimihagi's Gleam" },
      { fa: 'نگهبان قصر شاه ارواح', en: 'Soul King Palace Keeper' },
      { fa: 'پژواک پرنیدا', en: "Pernida's Echo" },
    ],
    race: null,
  },
};

export const BEATS: Partial<Record<ElementKey, ElementKey>> = {
  fire: 'ice',
  ice: 'lightning',
  lightning: 'earth',
  earth: 'water',
  water: 'fire',
};

export interface WeaponDef {
  id: string;
  name_en: string;
  name_fa: string;
  rarity: Rarity;
  element: ElementKey;
  weapon_type: string;
  attack: number;
  crit: number;
  level_req: number;
  base_price: number;
  skills: Array<{ id: string; p: number }>;
  race?: RaceKey;
}

export const STARTER_WEAPONS: Record<RaceKey, WeaponDef> = {
  shinigami: {
    id: 'rw_shinigami_00_0',
    name_en: 'Flame Asauchi',
    name_fa: 'آساؤچیِ شعله',
    rarity: 'Common',
    element: 'fire',
    weapon_type: 'elemental',
    attack: 30,
    crit: 0.02,
    level_req: 1,
    base_price: 120,
    skills: [{ id: 'burn', p: 10 }],
    race: 'shinigami',
  },
  quincy: {
    id: 'rw_quincy_00_0',
    name_en: 'Heilig Bogen Cross',
    name_fa: 'کمان هایلیگ',
    rarity: 'Common',
    element: 'light',
    weapon_type: 'ranged',
    attack: 30,
    crit: 0.02,
    level_req: 1,
    base_price: 120,
    skills: [{ id: 'pierce', p: 8 }],
    race: 'quincy',
  },
  hollow: {
    id: 'rw_hollow_00_0',
    name_en: 'Bone Claw',
    name_fa: 'چنگال استخوانی',
    rarity: 'Common',
    element: 'earth',
    weapon_type: 'melee',
    attack: 30,
    crit: 0.02,
    level_req: 1,
    base_price: 120,
    skills: [{ id: 'bleed', p: 12 }],
    race: 'hollow',
  },
  arrancar: {
    id: 'rw_arrancar_00_0',
    name_en: 'Sealed Blade: Panther',
    name_fa: 'تیغ مهرشده‌ی پلنگ',
    rarity: 'Common',
    element: 'earth',
    weapon_type: 'melee',
    attack: 30,
    crit: 0.02,
    level_req: 1,
    base_price: 120,
    skills: [{ id: 'bleed', p: 12 }],
    race: 'arrancar',
  },
  fullbringer: {
    id: 'rw_fullbringer_00_0',
    name_en: 'Cross of Scaffold',
    name_fa: 'صلیب داربست',
    rarity: 'Common',
    element: 'light',
    weapon_type: 'melee',
    attack: 30,
    crit: 0.02,
    level_req: 1,
    base_price: 120,
    skills: [{ id: 'surge', p: 10 }],
    race: 'fullbringer',
  },
  human: {
    id: 'rw_human_00_0',
    name_en: 'Spirit Keepsake',
    name_fa: 'یادگار روحی',
    rarity: 'Common',
    element: 'light',
    weapon_type: 'defensive',
    attack: 28,
    crit: 0.02,
    level_req: 1,
    base_price: 120,
    skills: [{ id: 'counter', p: 10 }],
    race: 'human',
  },
  visored: {
    id: 'rw_visored_00_0',
    name_en: 'Masked Asauchi',
    name_fa: 'آساؤچیِ ماسک',
    rarity: 'Common',
    element: 'shadow',
    weapon_type: 'melee',
    attack: 31,
    crit: 0.02,
    level_req: 1,
    base_price: 120,
    skills: [{ id: 'surge', p: 10 }],
    race: 'visored',
  },
};

export const EXTRA_WEAPONS: WeaponDef[] = [
  {
    id: 'wp_031',
    name_en: 'Tsukikage',
    name_fa: 'تسوکی‌کاگه',
    rarity: 'Uncommon',
    element: 'shadow',
    weapon_type: 'illusion',
    attack: 44,
    crit: 0.025,
    level_req: 5,
    base_price: 650,
    skills: [{ id: 'weaken', p: 12 }],
  },
  {
    id: 'wp_061',
    name_en: 'Akabane',
    name_fa: 'آکابانه',
    rarity: 'Rare',
    element: 'fire',
    weapon_type: 'elemental',
    attack: 68,
    crit: 0.03,
    level_req: 15,
    base_price: 1800,
    skills: [{ id: 'burn', p: 16 }],
  },
  {
    id: 'wp_085',
    name_en: 'Korikiri',
    name_fa: 'کوریکیری',
    rarity: 'Epic',
    element: 'ice',
    weapon_type: 'melee',
    attack: 98,
    crit: 0.04,
    level_req: 30,
    base_price: 6000,
    skills: [{ id: 'freeze', p: 14 }, { id: 'pierce', p: 12 }],
  },
  {
    id: 'wp_103',
    name_en: 'Raikokoro',
    name_fa: 'رای‌کوکورو',
    rarity: 'Legendary',
    element: 'lightning',
    weapon_type: 'speed',
    attack: 145,
    crit: 0.05,
    level_req: 50,
    base_price: 28000,
    skills: [{ id: 'double', p: 20 }, { id: 'shock', p: 16 }],
  },
  {
    id: 'wp_115',
    name_en: 'Hikariryu',
    name_fa: 'هیکاری‌ریو',
    rarity: 'Mythic',
    element: 'light',
    weapon_type: 'hybrid',
    attack: 215,
    crit: 0.07,
    level_req: 80,
    base_price: 120000,
    skills: [{ id: 'lifesteal', p: 20 }, { id: 'execute', p: 24 }],
  },
];

export const ALL_WEAPONS: Record<string, WeaponDef> = Object.fromEntries(
  [...Object.values(STARTER_WEAPONS), ...EXTRA_WEAPONS].map((w) => [w.id, w])
);

export interface ItemDef {
  id: string;
  name_en: string;
  name_fa: string;
  desc_en: string;
  desc_fa: string;
  category: 'potion' | 'material' | 'armor' | 'accessory' | 'artifact';
  rarity: Rarity;
  base_price: number;
  def?: number;
  statBonus?: { stat: StatKey; bonus: number };
  effect?: { type: 'heal_hp' | 'heal_re'; amount: number };
}

export const ITEMS: Record<string, ItemDef> = {
  pot_hp_small: {
    id: 'pot_hp_small',
    name_en: 'Healing Tonic',
    name_fa: 'معجون ترمیم',
    desc_en: 'Restores 35% max HP in combat.',
    desc_fa: '۳۵٪ جان را در نبرد بازمی‌گرداند.',
    category: 'potion',
    rarity: 'Common',
    base_price: 80,
    effect: { type: 'heal_hp', amount: 0.35 },
  },
  mat_reishi: {
    id: 'mat_reishi',
    name_en: 'Reishi Shard',
    name_fa: 'تکه‌ی ریشی',
    desc_en: 'Condensed spirit particles used to forge Zanpakutō.',
    desc_fa: 'ذرات متراکم ریشی برای تقویت زانپاکتو.',
    category: 'material',
    rarity: 'Common',
    base_price: 50,
  },
  mat_soul_steel: {
    id: 'mat_soul_steel',
    name_en: 'Asauchi Steel',
    name_fa: 'فولاد آساؤچی',
    desc_en: 'High-purity spirit iron for advanced blade awakening.',
    desc_fa: 'آهن روحی خالص برای بیداری پیشرفته‌ی تیغه.',
    category: 'material',
    rarity: 'Uncommon',
    base_price: 180,
  },
  arm_shihakusho: {
    id: 'arm_shihakusho',
    name_en: 'Reinforced Shihakushō',
    name_fa: 'شیهاکوشوی تقویت‌شده',
    desc_en: '+14 Defense · Classic Soul Reaper battle vestments.',
    desc_fa: '+۱۴ دفاع · جامه‌ی رزم استاندارد شینیگامی.',
    category: 'armor',
    rarity: 'Uncommon',
    base_price: 480,
    def: 14,
  },
  arm_captain_haori: {
    id: 'arm_captain_haori',
    name_en: 'Captain Haori Coat',
    name_fa: 'هائوری کاپیتان',
    desc_en: '+38 Defense · +6 Hakuda · Woven from spirit-thread.',
    desc_fa: '+۳۸ دفاع · +۶ هاکودا · بافته از نخ روحی.',
    category: 'armor',
    rarity: 'Epic',
    base_price: 4200,
    def: 38,
    statBonus: { stat: 'hakuda', bonus: 6 },
  },
  acc_gotei_seal: {
    id: 'acc_gotei_seal',
    name_en: 'Gotei Signet Ring',
    name_fa: 'انگشتر نشان گوتی',
    desc_en: '+8 Zanjutsu · +10 Defense · Mark of a seated officer.',
    desc_fa: '+۸ زنجوتسو · +۱۰ دفاع · نشان افسر کرسی‌دار.',
    category: 'accessory',
    rarity: 'Rare',
    base_price: 1600,
    def: 10,
    statBonus: { stat: 'zanjutsu', bonus: 8 },
  },
  art_hogyoku_shard: {
    id: 'art_hogyoku_shard',
    name_en: 'Hōgyoku Fragment',
    name_fa: 'تکه‌ی هوگیوکو',
    desc_en: '+18 Reiatsu · +25 Defense · Resonates with the boundary of soul.',
    desc_fa: '+۱۸ ریاتسو · +۲۵ دفاع · هم‌طنین با مرز روح.',
    category: 'artifact',
    rarity: 'Legendary',
    base_price: 18000,
    def: 25,
    statBonus: { stat: 'reiatsu', bonus: 18 },
  },
};

export interface GachaChar {
  id: string;
  name_en: string;
  name_fa: string;
  rarity: Rarity;
  role: 'attacker' | 'tank' | 'caster' | 'support';
  element: ElementKey;
}

const RAW_CHARS: Array<[string, string, Rarity, GachaChar['role']]> = [
  ['Kon', 'کن', 'Common', 'support'],
  ['Izuru Kira', 'ایزورو کیرا', 'Common', 'tank'],
  ['Shuhei Hisagi', 'شوهی هیساگی', 'Common', 'attacker'],
  ['Momo Hinamori', 'مومو هیناموری', 'Common', 'caster'],
  ['Isane Kotetsu', 'ایزانه کوتتسو', 'Common', 'support'],
  ['Ikkaku Madarame', 'ایککاکو مادارامه', 'Uncommon', 'attacker'],
  ['Yumichika Ayasegawa', 'یومیچیکا آیاسگاوا', 'Uncommon', 'attacker'],
  ['Rose Otoribashi', 'روز اوتوریباشی', 'Uncommon', 'caster'],
  ['Hiyori Sarugaki', 'هیوری ساروگاکی', 'Uncommon', 'attacker'],
  ['Yasutora Sado', 'یاسوتورا سادو', 'Uncommon', 'tank'],
  ['Orihime Inoue', 'اوریهیمه اینوئه', 'Uncommon', 'support'],
  ['Uryu Ishida', 'اوریو ایشیدا', 'Uncommon', 'caster'],
  ['Rukia Kuchiki', 'روکیا کوچیکی', 'Rare', 'caster'],
  ['Renji Abarai', 'رنجی آبارای', 'Rare', 'attacker'],
  ['Rangiku Matsumoto', 'رانگیکو ماتسوموتو', 'Rare', 'caster'],
  ['Soi Fon', 'سوی فون', 'Rare', 'attacker'],
  ['Sajin Komamura', 'ساجین کومامورا', 'Rare', 'tank'],
  ['Mayuri Kurotsuchi', 'مایوری کوروتسوچی', 'Rare', 'caster'],
  ['Shinji Hirako', 'شینجی هیراکو', 'Rare', 'attacker'],
  ['Grimmjow Jaegerjaquez', 'گریمجو', 'Rare', 'attacker'],
  ['Byakuya Kuchiki', 'بیاکویا کوچیکی', 'Epic', 'caster'],
  ['Toshiro Hitsugaya', 'توشیرو هیتسوگایا', 'Epic', 'caster'],
  ['Kenpachi Zaraki', 'کنپاچی زاراکی', 'Epic', 'attacker'],
  ['Yoruichi Shihoin', 'یورویچی شیهوئین', 'Epic', 'attacker'],
  ['Kisuke Urahara', 'کیسوکه اوراهارا', 'Epic', 'support'],
  ['Ulquiorra Cifer', 'اولکیورا', 'Epic', 'attacker'],
  ['Coyote Starrk', 'کویوت استارک', 'Epic', 'attacker'],
  ['Nelliel Tu Odelschwanck', 'نلیل', 'Epic', 'tank'],
  ['Tier Harribel', 'تیر هریبل', 'Epic', 'caster'],
  ['Kaname Tosen', 'کانامه توسن', 'Epic', 'tank'],
  ['Ichigo Kurosaki', 'ایچیگو کوروساکی', 'Legendary', 'attacker'],
  ['Shunsui Kyoraku', 'شونسویی کیوراکو', 'Legendary', 'caster'],
  ['Jushiro Ukitake', 'جوشیرو اوکیتاکه', 'Legendary', 'support'],
  ['Gin Ichimaru', 'گین ایچیمارو', 'Legendary', 'attacker'],
  ['Jugram Haschwalth', 'جوگرام هاشوالت', 'Legendary', 'tank'],
  ['Genryusai Yamamoto', 'گنریوسای یاماموتو', 'Mythic', 'attacker'],
  ['Sosuke Aizen', 'سوسکه آیزن', 'Mythic', 'caster'],
  ['Yhwach', 'یوهابخ', 'Mythic', 'caster'],
];

const ELEMENTS_LIST: ElementKey[] = ['fire', 'ice', 'lightning', 'earth', 'water', 'poison', 'shadow', 'light'];

export const CHARS: GachaChar[] = RAW_CHARS.map(([name_en, name_fa, rarity, role], idx) => ({
  id: `ch_${String(idx + 1).padStart(2, '0')}`,
  name_en,
  name_fa,
  rarity,
  role,
  element: ELEMENTS_LIST[idx % ELEMENTS_LIST.length],
}));

export const CHAR_BY_ID: Record<string, GachaChar> = Object.fromEntries(CHARS.map((c) => [c.id, c]));

export const GACHA_RATES: Record<Rarity, number> = {
  Common: 50.0,
  Uncommon: 25.0,
  Rare: 15.0,
  Epic: 7.0,
  Legendary: 2.5,
  Mythic: 0.5,
};

export const BASE_CHAR_PCT: Record<Rarity, number> = {
  Common: 1.0,
  Uncommon: 2.0,
  Rare: 3.0,
  Epic: 5.0,
  Legendary: 8.0,
  Mythic: 12.0,
};

export const STAR_AT = [1, 3, 6, 10];

export function charBonus(charId: string, copies: number): Partial<Record<'dmg' | 'def' | 'kido' | 'xp', number>> {
  const c = CHAR_BY_ID[charId];
  if (!c) return {};
  const level = Math.max(1, Math.min(10, copies));
  const star = STAR_AT.slice(1).filter((t) => copies >= t).length;
  const pct = BASE_CHAR_PCT[c.rarity] * (1 + 0.25 * star) * (1 + 0.05 * (level - 1));
  const key = c.role === 'attacker' ? 'dmg' : c.role === 'tank' ? 'def' : c.role === 'caster' ? 'kido' : 'xp';
  return { [key]: Math.round((pct / 100) * 10000) / 10000 };
}

export interface BossTemplate {
  id: string;
  name_en: string;
  name_fa: string;
  level: number;
  max_hp: number;
  attack: number;
  defense: number;
  trait: string | null;
  epi_en: string;
  epi_fa: string;
}

const BOSS_SEEDS: Array<[string, string, string | null, string, string]> = [
  ['Grand Fisher', 'گرند فیشر', null, 'The lure hangs from its own head. Don’t be fooled.', 'طعمه‌اش بالای سرِ خودش آویزان است؛ فریب نخور.'],
  ['Menos Grande', 'منوس گرانده', 'armor', 'Its shadow falls over you like a tower.', 'سایه‌اش مثل برجی روی تو افتاده است.'],
  ['Grimmjow', 'گریمجو', 'enrage', 'A panther that knows no cage.', 'پلنگی که قفس نمی‌شناسد.'],
  ['Ulquiorra', 'اولکیورا', 'dodge', 'Silent, cold and unafraid; to him everything is meaningless.', 'ساکت، سرد و بی‌ترس؛ همه‌چیز برایش بی‌معناست.'],
  ['Baraggan', 'باراگان', 'decay', 'A rotting king; whatever he touches withers.', 'پادشاهی پوسیده؛ هرچه لمس کند فرسوده می‌شود.'],
  ['Aizen', 'آیزن', 'illusion', 'Everything follows his plan, even your battle.', 'همه‌چیز طبق نقشه‌ی اوست؛ حتی نبرد تو.'],
  ['Yamamoto', 'یاماموتو', 'burn', 'A thousand-year flame; an old man who burns the world.', 'آتشی هزارساله؛ پیرمردی که جهان را می‌سوزاند.'],
  ['Yhwach', 'یوهابخ', 'dodge', 'The first father; the reiatsu of souls runs in his veins.', 'نخستین پدر؛ ریاتسوی ارواح در رگ‌هایش جاری است.'],
];

export const BOSSES: BossTemplate[] = BOSS_SEEDS.map(([name_en, name_fa, trait, epi_en, epi_fa], idx) => {
  const lvl = 5 + idx * 12;
  return {
    id: `boss_${String(idx + 1).padStart(2, '0')}`,
    name_en,
    name_fa,
    level: lvl,
    max_hp: Math.floor((2.2 * lvl + 15) * 120 * (1 + lvl / 60)),
    attack: 20 + lvl * 7,
    defense: Math.round(2 + lvl * 1.1),
    trait,
    epi_en,
    epi_fa,
  };
});

export const RACE_SIG: Record<RaceKey, 'shunpo' | 'hiren' | 'cero' | 'bring' | 'soul'> = {
  shinigami: 'shunpo',
  visored: 'cero',
  quincy: 'hiren',
  hollow: 'cero',
  arrancar: 'cero',
  fullbringer: 'bring',
  human: 'soul',
};

export const RELEASE_NAME: Record<RaceKey, { fa: string; en: string }> = {
  shinigami: { fa: 'بانکای', en: 'Bankai' },
  visored: { fa: 'بانکای', en: 'Bankai' },
  hollow: { fa: 'رسورکسیون', en: 'Resurrección' },
  arrancar: { fa: 'رسورکسیون', en: 'Resurrección' },
  quincy: { fa: 'فولشتندیگ', en: 'Vollständig' },
  fullbringer: { fa: 'فول‌برینگ کامل', en: 'Complete Fullbring' },
  human: { fa: 'بیداری کامل روح', en: 'Full Soul Awakening' },
};

export const SIG_LABEL: Record<string, { fa: string; en: string }> = {
  shunpo: { fa: 'شونپو', en: 'Shunpo' },
  hiren: { fa: 'هیرن‌کیاکو', en: 'Hirenkyaku' },
  cero: { fa: 'سرو', en: 'Cero' },
  bring: { fa: 'ضربه‌ی فول‌برینگ', en: 'Fullbring Strike' },
  soul: { fa: 'ضربه‌ی روح', en: 'Soul Strike' },
};

export const TYPE_MOVES: Record<string, { fa: string; en: string }> = {
  melee: { fa: 'زانپا', en: 'Zanpa' },
  elemental: { fa: 'گوکا', en: 'Gōka' },
  kido: { fa: 'شینپان', en: 'Shinpan' },
  illusion: { fa: 'گن‌ئی', en: "Gen'ei" },
  living: { fa: 'هوکو', en: 'Hōkō' },
  defensive: { fa: 'تپکی', en: 'Teppeki' },
  ranged: { fa: 'سنکو', en: 'Senkō' },
  speed: { fa: 'رانبو', en: 'Ranbu' },
  hybrid: { fa: 'کیوگکی', en: 'Kyōgeki' },
};

export const HADO_SPELLS: Array<{ num: number; en: string; fa: string; mult: number; pierce: number; burn?: boolean; stun?: number }> = [
  { num: 1, en: 'Shō', fa: 'شو', mult: 0.9, pierce: 0 },
  { num: 4, en: 'Byakurai', fa: 'بیاکورای', mult: 1.0, pierce: 0.5 },
  { num: 31, en: 'Shakkahō', fa: 'شاکاهو', mult: 1.15, pierce: 0, burn: true },
  { num: 63, en: 'Raikōhō', fa: 'رایکوهو', mult: 1.25, pierce: 0, stun: 0.35 },
  { num: 90, en: 'Kurohitsugi', fa: 'کورو‌هیتسوگی', mult: 1.6, pierce: 0.25 },
];

export const BAKUDO_SPELLS: Array<{ num: number; en: string; fa: string; shield: number; bind: number }> = [
  { num: 1, en: 'Sai', fa: 'سای', shield: 0.6, bind: 0.55 },
  { num: 39, en: 'Enkōsen', fa: 'انکوسن', shield: 1.8, bind: 0.0 },
  { num: 61, en: 'Rikujōkōrō', fa: 'ریکو‌جوکورو', shield: 1.0, bind: 0.85 },
  { num: 81, en: 'Dankū', fa: 'دانکو', shield: 2.5, bind: 0.0 },
];

export interface QuestDef {
  id: string;
  cat: 'main' | 'daily';
  goal: 'explore' | 'battle_win' | 'gacha_pull' | 'boss_hit' | 'daily_claim' | 'duel_win' | 'tower_clear';
  count: number;
  xp: number;
  coins: number;
  name_fa: string;
  name_en: string;
}

export const QUESTS: QuestDef[] = [
  { id: 'm_first', cat: 'main', goal: 'explore', count: 1, xp: 100, coins: 100, name_fa: 'نخستین قدم در جهان ارواح', name_en: 'First Step Into the Soul World' },
  { id: 'm_battle', cat: 'main', goal: 'battle_win', count: 3, xp: 200, coins: 200, name_fa: 'آزمون نخستین زخم', name_en: 'Trial of the First Wound' },
  { id: 'm_boss', cat: 'main', goal: 'boss_hit', count: 3, xp: 400, coins: 300, name_fa: 'رویارویی با غول', name_en: 'Face the Giant' },
  { id: 'm_tower', cat: 'main', goal: 'tower_clear', count: 2, xp: 350, coins: 300, name_fa: 'صعود از برج روح', name_en: 'Ascend the Soul Tower' },
  { id: 'd_explore', cat: 'daily', goal: 'explore', count: 3, xp: 150, coins: 120, name_fa: 'شکار شبانه', name_en: 'Night Hunt' },
  { id: 'd_battle', cat: 'daily', goal: 'battle_win', count: 3, xp: 200, coins: 150, name_fa: 'شکار روز', name_en: "Day's Hunt" },
  { id: 'd_gacha', cat: 'daily', goal: 'gacha_pull', count: 1, xp: 150, coins: 150, name_fa: 'یک فراخوان', name_en: 'A Single Summon' },
  { id: 'd_duel', cat: 'daily', goal: 'duel_win', count: 1, xp: 250, coins: 220, name_fa: 'دوئل روز', name_en: 'Duel of the Day' },
];

export interface AchievementDef {
  id: string;
  name_en: string;
  name_fa: string;
  desc_en: string;
  desc_fa: string;
  frameId: string;
  metric: 'wins' | 'level' | 'boss_hits' | 'tower' | 'rating' | 'bond';
  target: number;
}

export const ACHIEVEMENTS: AchievementDef[] = [
  { id: 'ach_first_blood', name_en: 'Blade Drawn', name_fa: 'تیغ از نیام', desc_en: 'Win 5 battles.', desc_fa: '۵ نبرد را پیروز شو.', frameId: 'steel', metric: 'wins', target: 5 },
  { id: 'ach_shikai_tier', name_en: 'Seated Spirit', name_fa: 'افسر کرسی‌دار', desc_en: 'Reach Level 20.', desc_fa: 'به سطح ۲۰ برس.', frameId: 'silver', metric: 'level', target: 20 },
  { id: 'ach_bankai_master', name_en: 'Bankai Resonance', name_fa: 'طنین بانکای', desc_en: 'Reach Zanpakutō Bond 100.', desc_fa: 'پیوند زانپاکتو را به ۱۰۰ برسان.', frameId: 'moss_jade', metric: 'bond', target: 100 },
  { id: 'ach_tower_climber', name_en: 'Spire Conqueror', name_fa: 'فاتح برج روح', desc_en: 'Clear Floor 5 in Soul Tower.', desc_fa: 'طبقه‌ی ۵ برج روح را فتح کن.', frameId: 'obsidian', metric: 'tower', target: 5 },
  { id: 'ach_pvp_gladiator', name_en: 'Gotei Duelist', name_fa: 'دوئلیست گوتی', desc_en: 'Reach 1300 PvP Rating.', desc_fa: 'به رتبه‌ی دوئل ۱۳۰۰ برس.', frameId: 'jade_champagne', metric: 'rating', target: 1300 },
  { id: 'ach_boss_slayer', name_en: 'Rift Warden', name_fa: 'شکارچی باس جهانی', desc_en: 'Strike the World Boss 5 times.', desc_fa: '۵ ضربه به باس جهانی بزن.', frameId: 'palladium_crown', metric: 'boss_hits', target: 5 },
];

export interface BountyDef {
  id: string;
  target_en: string;
  target_fa: string;
  locationId: string;
  minLevel: number;
  rewardCoins: number;
  rewardXp: number;
  difficulty: 'Moderate' | 'High' | 'Extreme';
}

export const BOUNTIES: BountyDef[] = [
  { id: 'bnt_1', target_en: 'Rukongai Rogue Hollow', target_fa: 'هالوی سرکش روکونگای', locationId: 'rukongai', minLevel: 5, rewardCoins: 450, rewardXp: 260, difficulty: 'Moderate' },
  { id: 'bnt_2', target_en: 'Menos Rift Marauder', target_fa: 'غارتگر شکاف منوس', locationId: 'hueco_mundo', minLevel: 15, rewardCoins: 1100, rewardXp: 640, difficulty: 'High' },
  { id: 'bnt_3', target_en: 'Wandenreich Shadow Scout', target_fa: 'دیده‌بان سایه‌ی وندن‌رایش', locationId: 'wandenreich', minLevel: 35, rewardCoins: 2400, rewardXp: 1450, difficulty: 'Extreme' },
];

export interface WorldEventDef {
  id: string;
  title_en: string;
  title_fa: string;
  desc_en: string;
  desc_fa: string;
  realm: WorldRealm;
  goal: number;
  progress: number;
  rewardCoins: number;
  rewardXp: number;
  status: 'active' | 'upcoming' | 'completed';
  endsInMin: number;
}

export const WORLD_EVENTS_SEED: WorldEventDef[] = [
  {
    id: 'evt_garganta',
    title_en: 'Garganta Dimensional Fracture',
    title_fa: 'شکاف ابعادی گارگانتا',
    desc_en: 'Menos forces are pouring into Hueco Mundo. Strike enemies or the World Boss to seal the rift.',
    desc_fa: 'نیروهای منوس به هوئکو موندو سرازیر شده‌اند. برای بستن شکاف نبرد کن.',
    realm: 'hueco_mundo',
    goal: 500,
    progress: 312,
    rewardCoins: 1200,
    rewardXp: 800,
    status: 'active',
    endsInMin: 95,
  },
  {
    id: 'evt_siege',
    title_en: 'Siege of Seireitei Walls',
    title_fa: 'محاصره‌ی دیوارهای سیرایتی',
    desc_en: 'Defend the White Road and earn extra Soul Tower and Gotei division honors.',
    desc_fa: 'از جاده‌ی سفید دفاع کن و افتخارات جوخه‌ی گوتی به دست آور.',
    realm: 'soul_society',
    goal: 400,
    progress: 400,
    rewardCoins: 900,
    rewardXp: 650,
    status: 'completed',
    endsInMin: 0,
  },
  {
    id: 'evt_wanden',
    title_en: 'Wandenreich Blood Moon Alert',
    title_fa: 'هشدار ماه خونین وندن‌رایش',
    desc_en: 'Schatten Bereich prepares a night incursion over Karakura Town.',
    desc_fa: 'شاتن‌برایش خود را برای یورش شبانه به کاراکورا آماده می‌کند.',
    realm: 'human_world',
    goal: 750,
    progress: 0,
    rewardCoins: 2000,
    rewardXp: 1400,
    status: 'upcoming',
    endsInMin: 240,
  },
];

export type HallOfFameCategory =
  | 'strongest'
  | 'pvp_legends'
  | 'bankai_masters'
  | 'hollow_sovereigns'
  | 'boss_slayers'
  | 'expedition_legends'
  | 'guild_legends'
  | 'ancient_souls'
  | 'seasonal_champions'
  | 'eternal_champions';

export interface HallRecord {
  id: string;
  category: HallOfFameCategory;
  season: number;
  name: string;
  title_en: string;
  title_fa: string;
  race: RaceKey;
  guild: string;
  rank: number;
  statLabel_en: string;
  statLabel_fa: string;
  statValue: string;
  achievedAt: string;
  userId?: string;
}

export const HALL_CATEGORIES: Array<{ id: HallOfFameCategory; label_en: string; label_fa: string }> = [
  { id: 'strongest', label_en: 'Strongest Souls', label_fa: 'نیرومندترین ارواح' },
  { id: 'pvp_legends', label_en: 'PvP Legends', label_fa: 'اسطوره‌های دوئل' },
  { id: 'bankai_masters', label_en: 'Bankai Masters', label_fa: 'استادان بانکای' },
  { id: 'hollow_sovereigns', label_en: 'Hollow Sovereigns', label_fa: 'فرمانروایان هالو' },
  { id: 'boss_slayers', label_en: 'World Boss Slayers', label_fa: 'شکارچیان باس جهانی' },
  { id: 'expedition_legends', label_en: 'Expedition Legends', label_fa: 'قهرمانان کاوش' },
  { id: 'guild_legends', label_en: 'Guild Legends', label_fa: 'اسطوره‌های جوخه' },
  { id: 'ancient_souls', label_en: 'Ancient Souls', label_fa: 'ارواح باستانی' },
  { id: 'seasonal_champions', label_en: 'Seasonal Champions', label_fa: 'قهرمانان فصل' },
  { id: 'eternal_champions', label_en: 'Eternal Champions', label_fa: 'قهرمانان جاودان' },
];
