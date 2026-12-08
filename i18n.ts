import type { Lang } from './data.js';

const PERSIAN_DIGITS = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];

export function fmtNum(value: number | string, lang: Lang): string {
  const num = typeof value === 'number' ? value : Number(value);
  const formatted = Number.isFinite(num)
    ? num.toLocaleString(lang === 'fa' ? 'fa-IR' : 'en-US')
    : String(value);
  if (lang !== 'fa') return formatted;
  return formatted.replace(/\d/g, (d) => PERSIAN_DIGITS[Number(d)] ?? d);
}

export interface CopyDict {
  brandTitle: string;
  brandSubtitle: string;
  nav: {
    dashboard: string;
    world: string;
    battle: string;
    character: string;
    arsenal: string;
    guild: string;
    events: string;
    hall: string;
    leaderboard: string;
    studio: string;
    more: string;
  };
  auth: {
    previewBadge: string;
    telegramBadge: string;
    registerTitle: string;
    registerSubtitle: string;
    charNameLabel: string;
    charNamePlaceholder: string;
    raceLabel: string;
    genderLabel: string;
    male: string;
    female: string;
    unspec: string;
    beginJourney: string;
  };
  dashboard: {
    heroEyebrow: string;
    combatPower: string;
    pvpRating: string;
    zanpakutoBond: string;
    dailyTribute: string;
    dailyClaimed: string;
    exploreRealm: string;
    enterBattle: string;
    worldBossAlert: string;
    missionsHeading: string;
    activityHeading: string;
    wordCommandHint: string;
    sendCommand: string;
    claim: string;
    claimed: string;
    shikai: string;
    bankai: string;
    sealed: string;
    unlocked: string;
    guildLabel: string;
    noGuild: string;
  };
  world: {
    title: string;
    subtitle: string;
    realmsHeading: string;
    zonesHeading: string;
    travel: string;
    here: string;
    exploreCost: string;
    worldBossHeading: string;
    strikeBoss: string;
    riftsHeading: string;
    threat: string;
    stability: string;
    reishi: string;
    levelReq: string;
    danger: string;
  };
  battle: {
    title: string;
    modes: {
      wild: string;
      elite: string;
      tower: string;
      dungeon: string;
      duel: string;
    };
    startBattle: string;
    pickOpponent: string;
    towerFloor: string;
    turn: string;
    spiritGauge: string;
    actions: {
      atk: string;
      hvy: string;
      df: string;
      sig: string;
      chant: string;
      pot: string;
      flee: string;
    };
    hadoHeading: string;
    bakudoHeading: string;
    victory: string;
    defeat: string;
    playAgain: string;
    statsHeading: string;
    combatLog: string;
  };
  character: {
    profileTab: string;
    powersTab: string;
    achievementsTab: string;
    statPoints: string;
    allocate: string;
    evolutionPath: string;
    advanceStage: string;
    maxStage: string;
    jinzenTitle: string;
    jinzenBtn: string;
    kidoGrimoire: string;
    learnSpell: string;
    learned: string;
    framesHeading: string;
    equipFrame: string;
    activeFrame: string;
    lockedFrame: string;
    shareCard: string;
    copied: string;
  };
  arsenal: {
    bagTab: string;
    forgeTab: string;
    shopTab: string;
    summonTab: string;
    marketTab: string;
    equip: string;
    use: string;
    equipped: string;
    forgeBtn: string;
    forgeSuccess: string;
    forgeFail: string;
    buy: string;
    summon1: string;
    summon10: string;
    partyHeading: string;
    listItem: string;
    buyListing: string;
    tradeNote: string;
  };
  guild: {
    title: string;
    createTitle: string;
    guildName: string;
    guildTag: string;
    createBtn: string;
    joinBtn: string;
    leaveBtn: string;
    depositBtn: string;
    treasury: string;
    territory: string;
    warPoints: string;
    members: string;
  };
  events: {
    questsTitle: string;
    bountiesTitle: string;
    worldEventsTitle: string;
    socialTitle: string;
    searchPlaceholder: string;
    inspect: string;
    duelNow: string;
    claimBounty: string;
    claimEvent: string;
  };
  hall: {
    title: string;
    subtitle: string;
    seasonAll: string;
    seasonLabel: string;
    eternal: string;
  };
  leaderboard: {
    title: string;
    searchPlaceholder: string;
    allRaces: string;
    yourRank: string;
    distanceNext: string;
    podiumHeading: string;
    prev: string;
    next: string;
    categories: Record<string, string>;
  };
  inspect: {
    title: string;
    close: string;
    challengeDuel: string;
  };
}

export const COPY: Record<Lang, CopyDict> = {
  en: {
    brandTitle: 'SENKA',
    brandSubtitle: 'Souls Awakened · World Beyond The Blade',
    nav: {
      dashboard: 'Sanctum',
      world: 'World',
      battle: 'Battle',
      character: 'Soul & Powers',
      arsenal: 'Arsenal',
      guild: 'Squads',
      events: 'Events & Hunt',
      hall: 'Hall of Fame',
      leaderboard: 'Rankings',
      studio: 'Creation Studio',
      more: 'More',
    },
    auth: {
      previewBadge: 'Preview Session',
      telegramBadge: 'Telegram Verified',
      registerTitle: 'Awaken Your Spiritual Pressure',
      registerSubtitle: 'Forge your soul vessel across Soul Society, Hueco Mundo, or Karakura Town.',
      charNameLabel: 'Soul Name',
      charNamePlaceholder: '3–20 characters (e.g. Kurosaki)',
      raceLabel: 'Spiritual Lineage',
      genderLabel: 'Aspect',
      male: 'Male',
      female: 'Female',
      unspec: 'Unspecified',
      beginJourney: 'Unseal Blade',
    },
    dashboard: {
      heroEyebrow: 'SEIREITEI COMMAND CONSOLE',
      combatPower: 'Combat Power',
      pvpRating: 'PvP Rating',
      zanpakutoBond: 'Zanpakutō Bond',
      dailyTribute: 'Claim Daily Tribute',
      dailyClaimed: 'Tribute Claimed',
      exploreRealm: 'Explore Zone',
      enterBattle: 'Enter Combat',
      worldBossAlert: 'Active World Threat',
      missionsHeading: 'Active Orders',
      activityHeading: 'Recent Chronicles',
      wordCommandHint: 'Type SENKA command (battle, explore, world, boss, bankai)...',
      sendCommand: 'Execute',
      claim: 'Claim',
      claimed: 'Claimed',
      shikai: 'Shikai',
      bankai: 'Bankai',
      sealed: 'Sealed',
      unlocked: 'Awakened',
      guildLabel: 'Assigned Squad',
      noGuild: 'Unassigned',
    },
    world: {
      title: 'Three Realms Atlas',
      subtitle: 'Navigate Soul Society, Hueco Mundo, and the Human World.',
      realmsHeading: 'Select Realm',
      zonesHeading: 'Spirit Zones',
      travel: 'Travel Here',
      here: 'Current Zone',
      exploreCost: 'Explore (10 EN)',
      worldBossHeading: 'World Boss Incursion',
      strikeBoss: 'Strike World Boss',
      riftsHeading: 'World Equilibrium',
      threat: 'Hollow Threat',
      stability: 'Realm Stability',
      reishi: 'Reishi Density',
      levelReq: 'Min Lv.',
      danger: 'Threat',
    },
    battle: {
      title: 'Combat Grounds',
      modes: {
        wild: 'Wild Hunt',
        elite: 'Elite Clash',
        tower: 'Soul Tower',
        dungeon: 'Dungeon Raid',
        duel: 'Ranked Duel',
      },
      startBattle: 'Engage Combat',
      pickOpponent: 'Select Duel Opponent',
      towerFloor: 'Tower Floor',
      turn: 'Turn',
      spiritGauge: 'Release Gauge',
      actions: {
        atk: 'Slash',
        hvy: 'Heavy',
        df: 'Guard',
        sig: 'Signature',
        chant: 'Chant',
        pot: 'Tonic',
        flee: 'Retreat',
      },
      hadoHeading: 'Hadō Destructive Arts',
      bakudoHeading: 'Bakudō Binding Barriers',
      victory: 'Victory Secured',
      defeat: 'Spirit Overwhelmed',
      playAgain: 'Next Engagement',
      statsHeading: 'Combat Record',
      combatLog: 'Battle Chronicle',
    },
    character: {
      profileTab: 'Soul & Stats',
      powersTab: 'Blade & Kidō',
      achievementsTab: 'Honors & Frames',
      statPoints: 'Unspent Points',
      allocate: '+1',
      evolutionPath: 'Five-Stage Evolution',
      advanceStage: 'Ascend Stage',
      maxStage: 'Apex Reached',
      jinzenTitle: 'Jinzen Blade Communion',
      jinzenBtn: 'Meditate (8 EN)',
      kidoGrimoire: 'Kidō Grimoire',
      learnSpell: 'Master',
      learned: 'Mastered',
      framesHeading: 'Profile Showcase Frames',
      equipFrame: 'Equip Frame',
      activeFrame: 'Equipped',
      lockedFrame: 'Locked',
      shareCard: 'Copy Soul Card',
      copied: 'Copied!',
    },
    arsenal: {
      bagTab: 'Inventory',
      forgeTab: 'Soul Forge',
      shopTab: 'Urahara Shop',
      summonTab: 'Spirit Summon',
      marketTab: 'Soul Market',
      equip: 'Equip',
      use: 'Use',
      equipped: 'Equipped',
      forgeBtn: 'Temper Blade (+1)',
      forgeSuccess: 'Blade Tempered!',
      forgeFail: 'Reishi dispersed — blade held firm.',
      buy: 'Purchase',
      summon1: 'Summon ×1',
      summon10: 'Summon ×10',
      partyHeading: 'Active Vanguard Party (Max 3)',
      listItem: 'List Item',
      buyListing: 'Buy Listing',
      tradeNote: 'P2P Market listings execute atomically server-side. Direct 1-on-1 trade & timed auctions remain planned.',
    },
    guild: {
      title: 'Court Guard Squads & Clans',
      createTitle: 'Charter New Squad (500 Coins)',
      guildName: 'Squad Name',
      guildTag: 'Tag (2–5 chars)',
      createBtn: 'Charter Squad',
      joinBtn: 'Join Squad',
      leaveBtn: 'Leave Squad',
      depositBtn: 'Deposit 250',
      treasury: 'Treasury',
      territory: 'Territory',
      warPoints: 'War Score',
      members: 'Members',
    },
    events: {
      questsTitle: 'Orders & Missions',
      bountiesTitle: 'Bounty Contracts',
      worldEventsTitle: 'World Events',
      socialTitle: 'Soul Registry & Rivals',
      searchPlaceholder: 'Search soul name...',
      inspect: 'Inspect',
      duelNow: 'Duel',
      claimBounty: 'Execute Contract',
      claimEvent: 'Claim Event Honor',
    },
    hall: {
      title: 'Hall of Fame',
      subtitle: 'Monumental archive honoring legends across every era of SENKA.',
      seasonAll: 'All Eras',
      seasonLabel: 'Season',
      eternal: 'Eternal',
    },
    leaderboard: {
      title: 'Global Rankings',
      searchPlaceholder: 'Filter warrior or squad...',
      allRaces: 'All Lineages',
      yourRank: 'Your Standing',
      distanceNext: 'Gap to Next Rank',
      podiumHeading: 'Apex Podium',
      prev: 'Previous',
      next: 'Next',
      categories: {
        overall: 'Overall',
        pvp: 'PvP Duel',
        power: 'Combat Power',
        level: 'Level',
        guild: 'Squads',
        world_boss: 'Boss Slayers',
        tower: 'Soul Tower',
        achievements: 'Honors',
      },
    },
    inspect: {
      title: 'Soul Dossier',
      close: 'Close',
      challengeDuel: 'Challenge to Duel',
    },
  },
  fa: {
    brandTitle: 'سنکا',
    brandSubtitle: 'ارواح بیدار · جهان فراسوی تیغه',
    nav: {
      dashboard: 'خانه',
      world: 'جهان',
      battle: 'نبرد',
      character: 'روح و قدرت‌ها',
      arsenal: 'زرادخانه',
      guild: 'جوخه‌ها',
      events: 'رویداد و شکار',
      hall: 'تالار افتخارات',
      leaderboard: 'کارگاه طراحی',
      studio: 'کارگاه طراحی',
      more: 'بیشتر',
    },
    auth: {
      previewBadge: 'نسخه پیش‌نمایش',
      telegramBadge: 'تأییدشده در تلگرام',
      registerTitle: 'فشار روحی خود را بیدار کن',
      registerSubtitle: 'ظرف روح خود را در سول‌سوسایتی، هوئکو موندو یا کاراکورا بساز.',
      charNameLabel: 'نام جنگجو',
      charNamePlaceholder: '۳ تا ۲۰ کاراکتر (مثلاً کوروساکی)',
      raceLabel: 'تبار روحی',
      genderLabel: 'هویت',
      male: 'مرد',
      female: 'زن',
      unspec: 'نامشخص',
      beginJourney: 'آغاز سفر',
    },
    dashboard: {
      heroEyebrow: 'فرماندهی سیرایتی',
      combatPower: 'قدرت نبرد',
      pvpRating: 'رتبه‌ی دوئل',
      zanpakutoBond: 'پیوند زانپاکتو',
      dailyTribute: 'دریافت پاداش روزانه',
      dailyClaimed: 'پاداش امروز دریافت شد',
      exploreRealm: 'کاوش در منطقه',
      enterBattle: 'ورود به نبرد',
      worldBossAlert: 'تهدید جهانی فعال',
      missionsHeading: 'مأموریت‌های فعال',
      activityHeading: 'وقایع اخیر',
      wordCommandHint: 'دستور متنی سنکا را بنویس (نبرد، گشت، باس، دنیا، بانکای)...',
      sendCommand: 'اجرا',
      claim: 'دریافت',
      claimed: 'دریافت‌شده',
      shikai: 'شایکای',
      bankai: 'بانکای',
      sealed: 'مهرشده',
      unlocked: 'بیدار',
      guildLabel: 'جوخه‌ی فعلی',
      noGuild: 'بدون جوخه',
    },
    world: {
      title: 'اطلس سه قلمرو',
      subtitle: 'میان سول‌سوسایتی، هوئکو موندو و دنیای انسان‌ها سفر کن.',
      realmsHeading: 'انتخاب قلمرو',
      zonesHeading: 'مناطق روحی',
      travel: 'سفر به اینجا',
      here: 'موقعیت فعلی',
      exploreCost: 'کاوش (۱۰ انرژی)',
      worldBossHeading: 'تهاجم باس جهانی',
      strikeBoss: 'ضربه به باس جهانی',
      riftsHeading: 'تعادل جهان',
      threat: 'تهدید هالو',
      stability: 'ثبات قلمرو',
      reishi: 'تراکم ریشی',
      levelReq: 'حداقل سطح',
      danger: 'خطر',
    },
    battle: {
      title: 'میدان نبرد',
      modes: {
        wild: 'شکار آزاد',
        elite: 'نبرد نخبه',
        tower: 'برج روح',
        dungeon: 'سیاه‌چال',
        duel: 'دوئل رتبه‌دار',
      },
      startBattle: 'آغاز نبرد',
      pickOpponent: 'انتخاب حریف دوئل',
      towerFloor: 'طبقه‌ی برج',
      turn: 'نوبت',
      spiritGauge: 'نوار رهاسازی',
      actions: {
        atk: 'ضربه',
        hvy: 'سنگین',
        df: 'گارد',
        sig: 'فن ویژه',
        chant: 'ورد کیدو',
        pot: 'معجون',
        flee: 'عقب‌نشینی',
      },
      hadoHeading: 'هنرهای تهاجمی هادو',
      bakudoHeading: 'سپرهای مهاری باکودو',
      victory: 'پیروزی ثبت شد',
      defeat: 'شکست در نبرد',
      playAgain: 'نبرد بعدی',
      statsHeading: 'آمار مبارزات',
      combatLog: 'گزارش لحظه‌ای نبرد',
    },
    character: {
      profileTab: 'پروفایل و آمار',
      powersTab: 'تیغه و کیدو',
      achievementsTab: 'افتخارات و قاب‌ها',
      statPoints: 'امتیاز آزاد',
      allocate: '+۱',
      evolutionPath: 'مسیر پنج‌مرحله‌ای تکامل',
      advanceStage: 'ارتقای مرحله',
      maxStage: 'اوج تکامل',
      jinzenTitle: 'مراقبه‌ی جینزن',
      jinzenBtn: 'تمرین پیوند (۸ انرژی)',
      kidoGrimoire: 'کتابچه‌ی کیدو',
      learnSpell: 'فراگیری',
      learned: 'آموخته‌شده',
      framesHeading: 'قاب‌های نمایشی پروفایل',
      equipFrame: 'نصب قاب',
      activeFrame: 'فعال',
      lockedFrame: 'قفل',
      shareCard: 'کپی کارت روح',
      copied: 'کپی شد!',
    },
    arsenal: {
      bagTab: 'کوله‌پشتی',
      forgeTab: 'آهنگری روح',
      shopTab: 'فروشگاه اوراهارا',
      summonTab: 'احضار روح',
      marketTab: 'بازار ارواح',
      equip: 'تجهیز',
      use: 'استفاده',
      equipped: 'تجهیزشده',
      forgeBtn: 'تقویت تیغه (+۱)',
      forgeSuccess: 'تیغه تقویت شد!',
      forgeFail: 'ریشی پراکنده شد — تیغه سالم ماند.',
      buy: 'خرید',
      summon1: 'احضار ×۱',
      summon10: 'احضار ×۱۰',
      partyHeading: 'همراهان فعال (حداکثر ۳)',
      listItem: 'ثبت در بازار',
      buyListing: 'خرید آگهی',
      tradeNote: 'معاملات بازار P2P به شکل اتمیک روی سرور انجام می‌شوند؛ حراج زمان‌دار و مبادله‌ی مستقیم در نسخه‌ی بعدی تکمیل می‌شود.',
    },
    guild: {
      title: 'جوخه‌های گوتی و کلن‌ها',
      createTitle: 'تأسیس جوخه‌ی جدید (۵۰۰ سکه)',
      guildName: 'نام جوخه',
      guildTag: 'تگ (۲ تا ۵ حرف)',
      createBtn: 'تأسیس جوخه',
      joinBtn: 'عضویت',
      leaveBtn: 'خروج از جوخه',
      depositBtn: 'اهدای ۲۵۰ سکه',
      treasury: 'خزانه',
      territory: 'قلمرو',
      warPoints: 'امتیاز جنگ',
      members: 'اعضا',
    },
    events: {
      questsTitle: 'مأموریت‌ها',
      bountiesTitle: 'قراردادهای شکار',
      worldEventsTitle: 'رویدادهای جهانی',
      socialTitle: 'جست‌وجوی جنگجویان',
      searchPlaceholder: 'جست‌وجوی نام روح...',
      inspect: 'بازبینی',
      duelNow: 'دوئل',
      claimBounty: 'انجام قرارداد',
      claimEvent: 'دریافت پاداش رویداد',
    },
    hall: {
      title: 'تالار افتخارات',
      subtitle: 'آرشیو باشکوه اسطوره‌های سنکا در تمامی فصل‌ها و دسته‌ها.',
      seasonAll: 'همه‌ی دوران‌ها',
      seasonLabel: 'فصل',
      eternal: 'جاودان',
    },
    leaderboard: {
      title: 'جدول رتبه‌بندی جهانی',
      searchPlaceholder: 'جست‌وجوی جنگجو یا جوخه...',
      allRaces: 'همه‌ی تبارها',
      yourRank: 'جایگاه شما',
      distanceNext: 'فاصله تا رتبه‌ی بعدی',
      podiumHeading: 'سکوی برترین‌ها',
      prev: 'قبلی',
      next: 'بعدی',
      categories: {
        overall: 'کلی',
        pvp: 'دوئل PvP',
        power: 'قدرت نبرد',
        level: 'سطح',
        guild: 'جوخه‌ها',
        world_boss: 'شکارچی باس',
        tower: 'برج روح',
        achievements: 'افتخارات',
      },
    },
    inspect: {
      title: 'پرونده‌ی جنگجو',
      close: 'بستن',
      challengeDuel: 'درخواست دوئل',
    },
  },
};
