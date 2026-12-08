import crypto from 'node:crypto';
import { GAME_DEFAULTS, GameSettingValue } from './config.js';
import {
  ACHIEVEMENTS,
  ALL_WEAPONS,
  BAKUDO_SPELLS,
  BOSSES,
  BOUNTIES,
  CHAR_BY_ID,
  CHARS,
  GACHA_RATES,
  HADO_SPELLS,
  HALL_CATEGORIES,
  HallOfFameCategory,
  HallRecord,
  ITEMS,
  LEVEL_GATES,
  LOCATIONS,
  QUESTS,
  RACES,
  RaceKey,
  Rarity,
  STARTER_WEAPONS,
  STAT_ICON,
  STATS,
  StatKey,
  WORLD_EVENTS_SEED,
  WorldEventDef,
  WorldRealm,
  charBonus,
} from './data.js';
import { BattleState, Fighter, softStat } from './engine.js';

export interface UserDoc {
  userId: string;
  tgId: number | null;
  username: string;
  firstName: string;
  lang: 'en' | 'fa';
  createdAt: number;
  lastSeen: number;
}

export interface CharacterDoc {
  userId: string;
  name: string;
  gender: 'male' | 'female' | 'unspec';
  race: RaceKey;
  level: number;
  xp: number;
  points: number;
  coins: number;
  rating: number;
  location: string;
  stats: Record<StatKey, number>;
  weaponId: string;
  weaponPlus: number;
  ownedWeapons: string[];
  equippedArmorId: string | null;
  equippedAccessoryId: string | null;
  equippedArtifactId: string | null;
  zanpakutoName_en: string;
  zanpakutoName_fa: string;
  shikaiUnlocked: boolean;
  bankaiUnlocked: boolean;
  activeFrame: string;
  studioBio: string;
  studioAvatar: string;
  studioFrame: string;
  studioSkin: string;
  studioBlade: string;
  studioGuard: string;
  studioWrap: string;
  guildId: string | null;
  towerFloor: number;
  towerBestFloor: number;
  towerHpRatio: number;
  bossHits: number;
  expeditions: number;
  dungeonsCleared: number;
  evo: number;
  wins: number;
  losses: number;
  pvpW: number;
  pvpL: number;
  energy: number;
  energyUpdatedAt: number;
  party: string[];
  kido: { had: number[]; bak: number[] };
  bond: number;
  winChain: number;
  createdAt: number;
}

export interface GachaDoc {
  userId: string;
  pulls: number;
  pityRare: number;
  pityLegend: number;
  pityMythic: number;
  chars: Record<string, number>;
}

export interface GuildDoc {
  id: string;
  name: string;
  tag: string;
  realm: WorldRealm;
  leaderId: string;
  leaderName: string;
  level: number;
  treasury: number;
  territory_en: string;
  territory_fa: string;
  warPoints: number;
  memberIds: string[];
  description_en: string;
  description_fa: string;
  createdAt: number;
}

export interface MarketListing {
  id: string;
  sellerId: string;
  sellerName: string;
  itemId: string;
  qty: number;
  price: number;
  createdAt: number;
}

export interface ActivityEntry {
  id: string;
  userId: string;
  text_en: string;
  text_fa: string;
  kind: 'combat' | 'forge' | 'guild' | 'event' | 'progression';
  at: number;
}

export interface WorldBossState {
  id: string;
  name_en: string;
  name_fa: string;
  epi_en: string;
  epi_fa: string;
  level: number;
  hp: number;
  max_hp: number;
  attack: number;
  defense: number;
  trait: string | null;
  hits: number;
  active: boolean;
  spawnedAt: number;
  endsAt: number;
  contributors: Record<string, { name: string; damage: number }>;
}

export interface WorldState {
  threat: number;
  stability: number;
  reishi: number;
  season: number;
  activeBoss: WorldBossState;
}

export const users = new Map<string, UserDoc>();
export const characters = new Map<string, CharacterDoc>();
export const inventories = new Map<string, Record<string, number>>();
export const gachaDocs = new Map<string, GachaDoc>();
export const battles = new Map<string, BattleState>();
export const dailyClaims = new Map<string, { day: string; streak: number }>();
export const questProgress = new Map<string, Record<string, { progress: number; claimed: boolean }>>();
export const bountyClaims = new Map<string, Record<string, string>>(); // userId -> { bountyId: YYYY-MM-DD }
export const guilds = new Map<string, GuildDoc>();
export const worldEvents: WorldEventDef[] = WORLD_EVENTS_SEED.map((e) => ({ ...e }));
export const eventClaims = new Map<string, Set<string>>(); // userId -> claimed event ids
export const marketListings = new Map<string, MarketListing>();
export const activityFeed: ActivityEntry[] = [];
export const idempotencyCache = new Map<string, number>();
export const gameSettings: Record<string, GameSettingValue> = { ...GAME_DEFAULTS };

export function logActivity(userId: string, kind: ActivityEntry['kind'], text_en: string, text_fa: string): void {
  activityFeed.unshift({
    id: crypto.randomUUID(),
    userId,
    kind,
    text_en,
    text_fa,
    at: Date.now(),
  });
  if (activityFeed.length > 120) activityFeed.length = 120;
}

export function getPlayerActivity(userId: string): ActivityEntry[] {
  return activityFeed.filter((a) => a.userId === userId).slice(0, 10);
}

function makeBoss(index?: number): WorldBossState {
  const idx = index !== undefined ? index % BOSSES.length : Math.floor(Math.random() * BOSSES.length);
  const tpl = BOSSES[idx];
  const now = Date.now();
  return {
    id: tpl.id,
    name_en: tpl.name_en,
    name_fa: tpl.name_fa,
    epi_en: tpl.epi_en,
    epi_fa: tpl.epi_fa,
    level: tpl.level,
    hp: tpl.max_hp,
    max_hp: tpl.max_hp,
    attack: tpl.attack,
    defense: tpl.defense,
    trait: tpl.trait,
    hits: 0,
    active: true,
    spawnedAt: now,
    endsAt: now + Number(gameSettings.boss_duration_minutes || 20) * 60_000,
    contributors: {},
  };
}

export const worldState: WorldState = {
  threat: 38,
  stability: 74,
  reishi: 61,
  season: 4,
  activeBoss: makeBoss(2), // Grimmjow active in preview
};

const ARCHIVED_HALL_RECORDS: HallRecord[] = [
  // Season 1-3 eternal & seasonal archives across categories
  {
    id: 'hof_s1_strongest',
    category: 'strongest',
    season: 1,
    name: 'Genryusai',
    title_en: 'Captain-Commander of Season I',
    title_fa: 'فرمانده‌ی کل فصل اول',
    race: 'shinigami',
    guild: '1st Division',
    rank: 1,
    statLabel_en: 'Combat Power',
    statLabel_fa: 'قدرت نبرد',
    statValue: '9,480',
    achievedAt: '2025-03-14',
  },
  {
    id: 'hof_s2_strongest',
    category: 'strongest',
    season: 2,
    name: 'Kurosaki_Prime',
    title_en: 'Substitute Shinigami Sovereign',
    title_fa: 'شینیگامی جانشین برتر',
    race: 'visored',
    guild: 'Karakura Vanguard',
    rank: 1,
    statLabel_en: 'Combat Power',
    statLabel_fa: 'قدرت نبرد',
    statValue: '11,240',
    achievedAt: '2025-08-21',
  },
  {
    id: 'hof_s3_strongest',
    category: 'strongest',
    season: 3,
    name: 'Byakuya_K',
    title_en: 'Noble Blade of Senbonzakura',
    title_fa: 'تیغ اشرافی سنبون‌زاکورا',
    race: 'shinigami',
    guild: '6th Division',
    rank: 1,
    statLabel_en: 'Combat Power',
    statLabel_fa: 'قدرت نبرد',
    statValue: '12,610',
    achievedAt: '2026-01-11',
  },
  {
    id: 'hof_s2_pvp',
    category: 'pvp_legends',
    season: 2,
    name: 'Zaraki_X',
    title_en: 'Undefeated Arena Kenpachi',
    title_fa: 'کنپاچی شکست‌ناپذیر میدان',
    race: 'shinigami',
    guild: '11th Division',
    rank: 1,
    statLabel_en: 'PvP Rating',
    statLabel_fa: 'رتبه‌ی دوئل',
    statValue: '2,640',
    achievedAt: '2025-08-21',
  },
  {
    id: 'hof_s3_pvp',
    category: 'pvp_legends',
    season: 3,
    name: 'Haschwalth',
    title_en: 'Balance of Wandenreich',
    title_fa: 'ترازوی وندن‌رایش',
    race: 'quincy',
    guild: 'Schatten Bereich',
    rank: 1,
    statLabel_en: 'PvP Rating',
    statLabel_fa: 'رتبه‌ی دوئل',
    statValue: '2,580',
    achievedAt: '2026-01-11',
  },
  {
    id: 'hof_s1_bankai',
    category: 'bankai_masters',
    season: 1,
    name: 'Hitsugaya',
    title_en: 'Frost Prodigy',
    title_fa: 'نابغه‌ی یخ',
    race: 'shinigami',
    guild: '10th Division',
    rank: 1,
    statLabel_en: 'Blade Bond',
    statLabel_fa: 'پیوند تیغه',
    statValue: '500 / 500',
    achievedAt: '2025-03-14',
  },
  {
    id: 'hof_s3_hollow',
    category: 'hollow_sovereigns',
    season: 3,
    name: 'Cifer_IV',
    title_en: 'Segunda Etapa Monarch',
    title_fa: 'پادشاه سگوندا اتاپا',
    race: 'arrancar',
    guild: 'Las Noches',
    rank: 1,
    statLabel_en: 'Hollow Mastery',
    statLabel_fa: 'تسلط هالو',
    statValue: 'Lv. 118',
    achievedAt: '2026-01-11',
  },
  {
    id: 'hof_s2_boss',
    category: 'boss_slayers',
    season: 2,
    name: 'Urahara_K',
    title_en: 'Architect of Sealing',
    title_fa: 'معمار مهرهای نبرد',
    race: 'shinigami',
    guild: 'Karakura Vanguard',
    rank: 1,
    statLabel_en: 'Boss Strikes',
    statLabel_fa: 'ضربات باس',
    statValue: '412 Hits',
    achievedAt: '2025-08-21',
  },
  {
    id: 'hof_s3_expedition',
    category: 'expedition_legends',
    season: 3,
    name: 'Yoruichi_S',
    title_en: 'Flash Goddess Pathfinder',
    title_fa: 'ایزدبانوی شونپو',
    race: 'shinigami',
    guild: '2nd Division',
    rank: 1,
    statLabel_en: 'Expeditions',
    statLabel_fa: 'کاوش‌ها',
    statValue: '690 Runs',
    achievedAt: '2026-01-11',
  },
  {
    id: 'hof_s3_guild',
    category: 'guild_legends',
    season: 3,
    name: '6th Division — Senbonzakura',
    title_en: 'Supreme Seireitei Division',
    title_fa: 'جوخه‌ی برتر سیرایتی',
    race: 'shinigami',
    guild: '6th Division',
    rank: 1,
    statLabel_en: 'War Points',
    statLabel_fa: 'امتیاز جنگ',
    statValue: '18,400',
    achievedAt: '2026-01-11',
  },
  {
    id: 'hof_s1_ancient',
    category: 'ancient_souls',
    season: 1,
    name: 'Ichibe_Hyosube',
    title_en: 'Monk Who Calls the Real Name',
    title_fa: 'راهب نام‌های نخستین',
    race: 'shinigami',
    guild: 'Zero Division',
    rank: 1,
    statLabel_en: 'Soul Age',
    statLabel_fa: 'قدمت روح',
    statValue: 'Pioneer #01',
    achievedAt: '2025-01-03',
  },
  {
    id: 'hof_s1_seasonal',
    category: 'seasonal_champions',
    season: 1,
    name: 'Genryusai',
    title_en: 'Season I Overall Crown',
    title_fa: 'قهرمان فصل اول',
    race: 'shinigami',
    guild: '1st Division',
    rank: 1,
    statLabel_en: 'Season Score',
    statLabel_fa: 'امتیاز فصل',
    statValue: '42,100',
    achievedAt: '2025-03-14',
  },
  {
    id: 'hof_s2_seasonal',
    category: 'seasonal_champions',
    season: 2,
    name: 'Zaraki_X',
    title_en: 'Season II Overall Crown',
    title_fa: 'قهرمان فصل دوم',
    race: 'shinigami',
    guild: '11th Division',
    rank: 1,
    statLabel_en: 'Season Score',
    statLabel_fa: 'امتیاز فصل',
    statValue: '49,850',
    achievedAt: '2025-08-21',
  },
  {
    id: 'hof_s3_seasonal',
    category: 'seasonal_champions',
    season: 3,
    name: 'Byakuya_K',
    title_en: 'Season III Overall Crown',
    title_fa: 'قهرمان فصل سوم',
    race: 'shinigami',
    guild: '6th Division',
    rank: 1,
    statLabel_en: 'Season Score',
    statLabel_fa: 'امتیاز فصل',
    statValue: '54,320',
    achievedAt: '2026-01-11',
  },
  {
    id: 'hof_eternal_1',
    category: 'eternal_champions',
    season: 0,
    name: 'Genryusai',
    title_en: 'Founding Flame of Seireitei',
    title_fa: 'شعله‌ی بنیادین سیرایتی',
    race: 'shinigami',
    guild: '1st Division',
    rank: 1,
    statLabel_en: 'Eternal Honor',
    statLabel_fa: 'افتخار جاودان',
    statValue: '3× Crown',
    achievedAt: '2025-03-14',
  },
  {
    id: 'hof_eternal_2',
    category: 'eternal_champions',
    season: 0,
    name: 'Sosuke_Aizen',
    title_en: 'Architect Beyond the Sky',
    title_fa: 'معمار فراسوی آسمان',
    race: 'shinigami',
    guild: 'Las Noches',
    rank: 2,
    statLabel_en: 'Eternal Honor',
    statLabel_fa: 'افتخار جاودان',
    statValue: 'SSS · 2,520',
    achievedAt: '2025-11-02',
  },
  {
    id: 'hof_eternal_3',
    category: 'eternal_champions',
    season: 0,
    name: 'Cifer_IV',
    title_en: 'Sovereign of White Quartz',
    title_fa: 'فرمانروای کوارتز سفید',
    race: 'arrancar',
    guild: 'Las Noches',
    rank: 3,
    statLabel_en: 'Eternal Honor',
    statLabel_fa: 'افتخار جاودان',
    statValue: '2,490 Rating',
    achievedAt: '2026-01-11',
  },
];

function seedGuildsAndPlayers(): void {
  const g1: GuildDoc = {
    id: 'g_6th_div',
    name: '6th Division · Senbonzakura',
    tag: 'DIV6',
    realm: 'soul_society',
    leaderId: 'npc_byakuya',
    leaderName: 'Byakuya',
    level: 9,
    treasury: 64200,
    territory_en: 'Seireitei Inner Court',
    territory_fa: 'صحن درونی سیرایتی',
    warPoints: 8420,
    memberIds: ['npc_byakuya', 'npc_rukia', 'demo_player'],
    description_en: 'Noble discipline and precision Zanjutsu defending the Heart of Seireitei.',
    description_fa: 'انضباط اشرافی و زنجوتسوی دقیق در دفاع از قلب سیرایتی.',
    createdAt: Date.now() - 86_400_000 * 40,
  };
  const g2: GuildDoc = {
    id: 'g_11th_div',
    name: '11th Division · Zaraki Vanguard',
    tag: 'DIV11',
    realm: 'soul_society',
    leaderId: 'npc_kenpachi',
    leaderName: 'Zaraki',
    level: 8,
    treasury: 51800,
    territory_en: 'North Rukongai Gate',
    territory_fa: 'دروازه‌ی شمالی روکونگای',
    warPoints: 7910,
    memberIds: ['npc_kenpachi', 'npc_ikkaku'],
    description_en: 'Pure frontline melee supremacy. Only the strongest blade endures.',
    description_fa: 'برتری مطلق در نبرد تن‌به‌تن؛ فقط نیرومندترین تیغه دوام می‌آورد.',
    createdAt: Date.now() - 86_400_000 * 35,
  };
  const g3: GuildDoc = {
    id: 'g_las_noches',
    name: 'Las Noches · Sexta Fracción',
    tag: 'ESPD',
    realm: 'hueco_mundo',
    leaderId: 'npc_ulquiorra',
    leaderName: 'Ulquiorra',
    level: 9,
    treasury: 59400,
    territory_en: 'White Tower Canopy',
    territory_fa: 'سایبان برج سفید',
    warPoints: 8190,
    memberIds: ['npc_ulquiorra', 'npc_grimm'],
    description_en: 'Lords of Hueco Mundo beneath the crescent moon.',
    description_fa: 'فرمانروایان هوئکو موندو زیر ماه هلالی.',
    createdAt: Date.now() - 86_400_000 * 30,
  };
  const g4: GuildDoc = {
    id: 'g_wanden',
    name: 'Schatten Bereich · Sternritter',
    tag: 'WNDN',
    realm: 'human_world',
    leaderId: 'npc_uryu',
    leaderName: 'Ishida',
    level: 7,
    treasury: 44100,
    territory_en: 'Karakura Shadow Sector',
    territory_fa: 'بخش سایه‌ی کاراکورا',
    warPoints: 6850,
    memberIds: ['npc_uryu', 'npc_chad'],
    description_en: 'Precision Heilig Pfeil marksmen guarding the dimensional shadows.',
    description_fa: 'تیراندازان دقیق هایلیگ‌پفایل در نگهبانی از سایه‌های ابعادی.',
    createdAt: Date.now() - 86_400_000 * 25,
  };
  for (const g of [g1, g2, g3, g4]) guilds.set(g.id, g);

  const npcSeeds: Array<{
    id: string;
    name: string;
    race: RaceKey;
    level: number;
    rating: number;
    wins: number;
    bond: number;
    tower: number;
    bossHits: number;
    expeditions: number;
    guildId: string | null;
    weaponId?: string;
    zan_en: string;
    zan_fa: string;
  }> = [
    { id: 'npc_byakuya', name: 'Byakuya', race: 'shinigami', level: 74, rating: 2260, wins: 290, bond: 210, tower: 18, bossHits: 38, expeditions: 140, guildId: 'g_6th_div', weaponId: 'wp_103', zan_en: 'Senbonzakura', zan_fa: 'سنبون‌زاکورا' },
    { id: 'npc_kenpachi', name: 'Zaraki', race: 'shinigami', level: 71, rating: 2180, wins: 274, bond: 140, tower: 16, bossHits: 44, expeditions: 92, guildId: 'g_11th_div', weaponId: 'wp_085', zan_en: 'Nozarashi', zan_fa: 'نوزاراشی' },
    { id: 'npc_ulquiorra', name: 'Ulquiorra', race: 'arrancar', level: 68, rating: 2090, wins: 248, bond: 185, tower: 15, bossHits: 31, expeditions: 118, guildId: 'g_las_noches', weaponId: 'wp_085', zan_en: 'Murciélago', zan_fa: 'مورسیه‌لاگو' },
    { id: 'npc_uryu', name: 'Ishida', race: 'quincy', level: 59, rating: 1880, wins: 192, bond: 132, tower: 12, bossHits: 25, expeditions: 106, guildId: 'g_wanden', zan_en: 'Ginrei Kojaku', zan_fa: 'گینری کوجاکو' },
    { id: 'npc_grimm', name: 'Grimmjow', race: 'arrancar', level: 55, rating: 1790, wins: 176, bond: 115, tower: 11, bossHits: 29, expeditions: 84, guildId: 'g_las_noches', zan_en: 'Pantera', zan_fa: 'پانترا' },
    { id: 'npc_rukia', name: 'Rukia', race: 'shinigami', level: 47, rating: 1620, wins: 144, bond: 120, tower: 9, bossHits: 18, expeditions: 98, guildId: 'g_6th_div', weaponId: 'wp_085', zan_en: 'Sode no Shirayuki', zan_fa: 'سوده نو شیرایوکی' },
    { id: 'npc_chad', name: 'Sado', race: 'fullbringer', level: 39, rating: 1460, wins: 108, bond: 95, tower: 7, bossHits: 14, expeditions: 74, guildId: 'g_wanden', zan_en: 'Brazo Derecha', zan_fa: 'برازو درچا' },
    { id: 'npc_ikkaku', name: 'Ikkaku', race: 'shinigami', level: 36, rating: 1390, wins: 96, bond: 105, tower: 6, bossHits: 12, expeditions: 63, guildId: 'g_11th_div', weaponId: 'wp_061', zan_en: 'Hōzukimaru', zan_fa: 'هوزوکیمارو' },
  ];

  for (const s of npcSeeds) {
    const r = RACES[s.race];
    const ch: CharacterDoc = {
      userId: s.id,
      name: s.name,
      gender: 'male',
      race: s.race,
      level: s.level,
      xp: 120,
      points: 0,
      coins: 18500,
      rating: s.rating,
      location: r.home,
      stats: {
        zanjutsu: r.stats.zanjutsu + Math.round(s.level * 1.1),
        kido: r.stats.kido + Math.round(s.level * 0.65),
        hakuda: r.stats.hakuda + Math.round(s.level * 1.0),
        hoho: r.stats.hoho + Math.round(s.level * 0.9),
        reiatsu: r.stats.reiatsu + Math.round(s.level * 1.05),
      },
      weaponId: s.weaponId || STARTER_WEAPONS[s.race].id,
      weaponPlus: 5,
      ownedWeapons: [STARTER_WEAPONS[s.race].id, ...(s.weaponId ? [s.weaponId] : [])],
      equippedArmorId: 'arm_shihakusho',
      equippedAccessoryId: 'acc_gotei_seal',
      equippedArtifactId: s.level >= 60 ? 'art_hogyoku_shard' : null,
      zanpakutoName_en: s.zan_en,
      zanpakutoName_fa: s.zan_fa,
      shikaiUnlocked: s.level >= 15,
      bankaiUnlocked: s.level >= 50 || s.bond >= 120,
      activeFrame: s.rating >= 1800 ? 'jade_champagne' : 'silver',
      studioBio: '', studioAvatar: '', studioFrame: 'Obsidian', studioSkin: 'palladium', studioBlade: 'palladium', studioGuard: 'Crescent', studioWrap: 'Black silk',
      guildId: s.guildId,
      towerFloor: s.tower + 1,
      towerBestFloor: s.tower,
      towerHpRatio: 1,
      bossHits: s.bossHits,
      expeditions: s.expeditions,
      dungeonsCleared: Math.floor(s.tower / 2),
      evo: Math.min(4, Math.floor(s.level / 18)),
      wins: s.wins,
      losses: 14,
      pvpW: Math.floor(s.wins * 0.35),
      pvpL: 8,
      energy: 100,
      energyUpdatedAt: Date.now(),
      party: ['ch_13', 'ch_21'],
      kido: { had: [1, 4, 31, 63], bak: [1, 39, 61] },
      bond: s.bond,
      winChain: 5,
      createdAt: Date.now() - 86_400_000 * 60,
    };
    characters.set(s.id, ch);
  }

  // Seed main preview player account: Kurosaki
  const demoId = 'demo_player';
  users.set(demoId, {
    userId: demoId,
    tgId: null,
    username: 'kurosaki_sub',
    firstName: 'Ichigo',
    lang: 'en',
    createdAt: Date.now() - 86_400_000 * 14,
    lastSeen: Date.now(),
  });
  characters.set(demoId, {
    userId: demoId,
    name: 'Kurosaki',
    gender: 'male',
    race: 'shinigami',
    level: 24,
    xp: 2840,
    points: 8,
    coins: 4850,
    rating: 1365,
    location: 'seireitei',
    stats: {
      zanjutsu: 34,
      kido: 21,
      hakuda: 26,
      hoho: 29,
      reiatsu: 31,
    },
    weaponId: 'wp_061',
    weaponPlus: 4,
    ownedWeapons: ['rw_shinigami_00_0', 'wp_031', 'wp_061'],
    equippedArmorId: 'arm_shihakusho',
    equippedAccessoryId: 'acc_gotei_seal',
    equippedArtifactId: null,
    zanpakutoName_en: 'Zangetsu',
    zanpakutoName_fa: 'زانگتسو',
    shikaiUnlocked: true,
    bankaiUnlocked: false,
    activeFrame: 'silver',
    studioBio: '', studioAvatar: '', studioFrame: 'Obsidian', studioSkin: 'palladium', studioBlade: 'palladium', studioGuard: 'Crescent', studioWrap: 'Black silk',
    guildId: 'g_6th_div',
    towerFloor: 4,
    towerBestFloor: 3,
    towerHpRatio: 1,
    bossHits: 4,
    expeditions: 19,
    dungeonsCleared: 2,
    evo: 1,
    wins: 42,
    losses: 6,
    pvpW: 11,
    pvpL: 4,
    energy: 86,
    energyUpdatedAt: Date.now(),
    party: ['ch_13', 'ch_21'],
    kido: { had: [1, 4, 31], bak: [1, 39] },
    bond: 84,
    winChain: 3,
    createdAt: Date.now() - 86_400_000 * 14,
  });
  inventories.set(demoId, {
    pot_hp_small: 5,
    mat_reishi: 9,
    mat_soul_steel: 4,
    arm_shihakusho: 1,
    acc_gotei_seal: 1,
  });
  gachaDocs.set(demoId, {
    userId: demoId,
    pulls: 24,
    pityRare: 4,
    pityLegend: 24,
    pityMythic: 24,
    chars: { ch_13: 2, ch_21: 1, ch_03: 3, ch_06: 1 },
  });
  questProgress.set(demoId, {
    m_first: { progress: 1, claimed: true },
    m_battle: { progress: 3, claimed: false },
    m_boss: { progress: 2, claimed: false },
    m_tower: { progress: 2, claimed: false },
    d_explore: { progress: 2, claimed: false },
    d_battle: { progress: 1, claimed: false },
    d_gacha: { progress: 0, claimed: false },
    d_duel: { progress: 0, claimed: false },
  });
  logActivity(demoId, 'combat', 'Defeated 11th Division Brawler in Seireitei.', 'در سیرایتی مبارز جوخه‌ی ۱۱ را شکست داد.');
  logActivity(demoId, 'forge', 'Forged Akabane to +4 at Soul Forge.', 'آکابانه در آهنگری روح به +۴ ارتقا یافت.');
  logActivity(demoId, 'guild', 'Contributed 1,200 Senka Coins to 6th Division treasury.', '۱,۲۰۰ سکه به خزانه‌ی جوخه‌ی ۶ اهدا کرد.');

  // Seed initial market listings
  marketListings.set('mkt_1', {
    id: 'mkt_1',
    sellerId: 'npc_rukia',
    sellerName: 'Rukia',
    itemId: 'mat_soul_steel',
    qty: 2,
    price: 320,
    createdAt: Date.now() - 3600_000,
  });
  marketListings.set('mkt_2', {
    id: 'mkt_2',
    sellerId: 'npc_uryu',
    sellerName: 'Ishida',
    itemId: 'arm_captain_haori',
    qty: 1,
    price: 3900,
    createdAt: Date.now() - 7200_000,
  });
}
seedGuildsAndPlayers();

export function getOrCreateUser(
  userId: string,
  meta?: { tgId?: number | null; username?: string; firstName?: string; lang?: 'en' | 'fa' }
): UserDoc {
  let u = users.get(userId);
  if (!u) {
    u = {
      userId,
      tgId: meta?.tgId ?? null,
      username: meta?.username || userId,
      firstName: meta?.firstName || 'Soul',
      lang: meta?.lang || 'en',
      createdAt: Date.now(),
      lastSeen: Date.now(),
    };
    users.set(userId, u);
  } else {
    u.lastSeen = Date.now();
    if (meta?.username) u.username = meta.username;
    if (meta?.firstName) u.firstName = meta.firstName;
  }
  return u;
}

export function xpToNext(level: number): number {
  const k = Math.max(0.1, Number(gameSettings.xp_curve_k || 1.6));
  return Math.floor((100 * Math.pow(level, 1.85) + 50 * level + 25 * Math.sqrt(level)) * k);
}

export function effectiveEquipmentBonuses(ch: CharacterDoc): {
  def: number;
  stats: Partial<Record<StatKey, number>>;
} {
  let def = 0;
  const stats: Partial<Record<StatKey, number>> = {};
  for (const id of [ch.equippedArmorId, ch.equippedAccessoryId, ch.equippedArtifactId]) {
    if (!id) continue;
    const item = ITEMS[id];
    if (!item) continue;
    if (item.def) def += item.def;
    if (item.statBonus) {
      stats[item.statBonus.stat] = (stats[item.statBonus.stat] || 0) + item.statBonus.bonus;
    }
  }
  return { def, stats };
}

export function maxHp(level: number, hakuda: number, mult = 1.0): number {
  const PLAYER_HP_K = 1.3;
  const HAKUDA_HP = 60;
  const HP_MULT = 1.5;
  return Math.floor((100 + level * 20 + hakuda * HAKUDA_HP) * mult * HP_MULT * PLAYER_HP_K);
}

export function maxReiatsu(level: number, reiatsu: number): number {
  return Math.floor(50 + level * 15 + reiatsu * 15);
}

export function powerOf(ch: CharacterDoc): number {
  const eq = effectiveEquipmentBonuses(ch);
  const s = {
    zanjutsu: ch.stats.zanjutsu + (eq.stats.zanjutsu || 0),
    kido: ch.stats.kido + (eq.stats.kido || 0),
    hakuda: ch.stats.hakuda + (eq.stats.hakuda || 0),
    hoho: ch.stats.hoho + (eq.stats.hoho || 0),
    reiatsu: ch.stats.reiatsu + (eq.stats.reiatsu || 0),
  };
  const w = ALL_WEAPONS[ch.weaponId] || STARTER_WEAPONS[ch.race];
  const atk = w.attack * (1 + 0.06 * ch.weaponPlus);
  return Math.round(
    ch.level * 12 +
      softStat(s.zanjutsu) * 4 +
      softStat(s.kido) * 3.5 +
      softStat(s.hakuda) * 4 +
      softStat(s.hoho) * 3 +
      softStat(s.reiatsu) * 4 +
      atk * 3 +
      eq.def * 4 +
      (ch.shikaiUnlocked ? 80 : 0) +
      (ch.bankaiUnlocked ? 240 : 0)
  );
}

const RANKS: Array<[number, string, { en: string; fa: string }]> = [
  [0, 'E', { en: 'Rukongai Soul', fa: 'روح روکونگای' }],
  [1100, 'D', { en: 'Academy Cadet', fa: 'کادت آکادمی' }],
  [1250, 'C', { en: 'Seated Officer', fa: 'افسر رسمی' }],
  [1400, 'B', { en: 'Lieutenant', fa: 'معاون' }],
  [1600, 'A', { en: 'Captain', fa: 'کاپیتان' }],
  [1850, 'S', { en: 'Espada-class', fa: 'هم‌سطح اسپادا' }],
  [2150, 'SS', { en: 'Royal Guard', fa: 'گارد سلطنتی' }],
  [2500, 'SSS', { en: "Soul King's Blade", fa: 'تیغ شاه ارواح' }],
];

export function rankLabel(rating: number, lang: 'en' | 'fa'): string {
  let out = RANKS[0];
  for (const r of RANKS) {
    if (rating >= r[0]) out = r;
  }
  return `${out[1]} · ${out[2][lang]}`;
}

export function titleOf(ch: CharacterDoc, lang: 'en' | 'fa'): string {
  const r = RACES[ch.race];
  let idx = 0;
  for (let i = 0; i < LEVEL_GATES.length && i < r.evo.length; i++) {
    if (ch.level >= LEVEL_GATES[i]) idx = i;
  }
  return r.evo[Math.max(idx, ch.evo)]?.[lang] || r.evo[0][lang];
}

export function energyNow(ch: CharacterDoc): { en: number; max: number; nextSec: number } {
  const max = Number(gameSettings.energy_max || 100);
  const regenSec = Math.max(10, Number(gameSettings.energy_regen_seconds || 300));
  const now = Date.now();
  const elapsedSec = Math.max(0, Math.floor((now - ch.energyUpdatedAt) / 1000));
  const gained = Math.floor(elapsedSec / regenSec);
  if (gained > 0 && ch.energy < max) {
    ch.energy = Math.min(max, ch.energy + gained);
    ch.energyUpdatedAt += gained * regenSec * 1000;
  }
  if (ch.energy >= max) {
    ch.energyUpdatedAt = now;
  }
  const rem = ch.energy >= max ? 0 : regenSec - (Math.floor((now - ch.energyUpdatedAt) / 1000) % regenSec);
  return { en: ch.energy, max, nextSec: rem };
}

export function spendEnergy(ch: CharacterDoc, cost: number): boolean {
  energyNow(ch);
  if (ch.energy < cost) return false;
  ch.energy -= cost;
  return true;
}

export function addXp(ch: CharacterDoc, rawXp: number): { gainedXp: number; leveledUp: number } {
  const xpRate = Number(gameSettings.xp_rate || 1.0);
  const newbieMult =
    ch.level < Number(gameSettings.newbie_xp_level || 40) ? Number(gameSettings.newbie_xp_mult || 1.5) : 1.0;
  const raceXp = RACES[ch.race].mods.xp || 1.0;
  const gainedXp = Math.max(1, Math.round(rawXp * xpRate * newbieMult * raceXp));
  ch.xp += gainedXp;
  let leveledUp = 0;
  const maxLvl = Number(gameSettings.level_max || 2000);
  while (ch.level < maxLvl && ch.xp >= xpToNext(ch.level)) {
    ch.xp -= xpToNext(ch.level);
    ch.level += 1;
    leveledUp += 1;
    if (ch.level >= 15) ch.shikaiUnlocked = true;
    if (ch.level >= 50) ch.bankaiUnlocked = true;
    if (ch.level <= Number(gameSettings.pts_max_level || 1000)) {
      const pts = Number(gameSettings.pts_per_level || 2) + (ch.level % 5 === 0 ? Number(gameSettings.pts_every5 || 1) : 0);
      ch.points += pts;
    }
    const coinGain =
      Number(gameSettings.levelup_coin_base || 150) + ch.level * Number(gameSettings.levelup_coin_per_level || 12);
    ch.coins += coinGain;
    ch.energy = Number(gameSettings.energy_max || 100);
  }
  return { gainedXp, leveledUp };
}

export function addCoins(ch: CharacterDoc, rawCoins: number): number {
  const rate = Number(gameSettings.coin_rate || 1.0);
  const amt = Math.max(0, Math.round(rawCoins * rate));
  ch.coins += amt;
  return amt;
}

export function getInv(userId: string): Record<string, number> {
  let inv = inventories.get(userId);
  if (!inv) {
    inv = { pot_hp_small: 3, mat_reishi: 2 };
    inventories.set(userId, inv);
  }
  return inv;
}

export function invAdd(userId: string, itemId: string, qty = 1): void {
  const inv = getInv(userId);
  inv[itemId] = (inv[itemId] || 0) + qty;
}

export function invRemove(userId: string, itemId: string, qty = 1): boolean {
  const inv = getInv(userId);
  if ((inv[itemId] || 0) < qty) return false;
  inv[itemId] -= qty;
  if (inv[itemId] <= 0) delete inv[itemId];
  return true;
}

export function getGacha(userId: string): GachaDoc {
  let g = gachaDocs.get(userId);
  if (!g) {
    g = { userId, pulls: 0, pityRare: 0, pityLegend: 0, pityMythic: 0, chars: {} };
    gachaDocs.set(userId, g);
  }
  return g;
}

export function partyBonuses(ch: CharacterDoc): { dmg: number; def: number; kido: number; xp: number } {
  const g = getGacha(ch.userId);
  const out = { dmg: 0, def: 0, kido: 0, xp: 0 };
  for (const cid of ch.party) {
    const copies = g.chars[cid] || 0;
    if (copies <= 0) continue;
    const b = charBonus(cid, copies);
    out.dmg += b.dmg || 0;
    out.def += b.def || 0;
    out.kido += b.kido || 0;
    out.xp += b.xp || 0;
  }
  return out;
}

export function bumpQuest(userId: string, goal: string, delta = 1): void {
  let map = questProgress.get(userId);
  if (!map) {
    map = {};
    questProgress.set(userId, map);
  }
  for (const q of QUESTS) {
    if (q.goal !== goal) continue;
    if (!map[q.id]) map[q.id] = { progress: 0, claimed: false };
    map[q.id].progress = Math.min(q.count, map[q.id].progress + delta);
  }
}

export function registerCharacter(
  userId: string,
  name: string,
  race: RaceKey,
  gender: CharacterDoc['gender'] = 'unspec'
): { ok: true; ch: CharacterDoc } | { ok: false; error: string } {
  if (characters.has(userId)) {
    return { ok: false, error: 'Character already exists on this account.' };
  }
  const clean = name.trim();
  if (clean.length < 3 || clean.length > 20) {
    return { ok: false, error: 'Name must be 3–20 characters.' };
  }
  if (!/^[\p{L}\p{N} _-]+$/u.test(clean)) {
    return { ok: false, error: 'Use letters, digits, spaces, _ or - only.' };
  }
  if (!RACES[race] || RACES[race].locked) {
    return { ok: false, error: 'Selected race is unavailable.' };
  }
  const r = RACES[race];
  const weapon = STARTER_WEAPONS[race];
  const ch: CharacterDoc = {
    userId,
    name: clean,
    gender,
    race,
    level: 1,
    xp: 0,
    points: 10,
    coins: Number(gameSettings.start_coins || 500),
    rating: 1000,
    location: r.home,
    stats: { ...r.stats },
    weaponId: weapon.id,
    weaponPlus: 0,
    ownedWeapons: [weapon.id],
    equippedArmorId: null,
    equippedAccessoryId: null,
    equippedArtifactId: null,
    zanpakutoName_en: weapon.name_en,
    zanpakutoName_fa: weapon.name_fa,
    shikaiUnlocked: false,
    bankaiUnlocked: false,
    activeFrame: 'default',
    studioBio: '',
    studioAvatar: '',
    studioFrame: 'Obsidian',
    studioSkin: 'palladium',
    studioBlade: 'palladium',
    studioGuard: 'Crescent',
    studioWrap: 'Black silk',
    guildId: null,
    towerFloor: 1,
    towerBestFloor: 0,
    towerHpRatio: 1,
    bossHits: 0,
    expeditions: 0,
    dungeonsCleared: 0,
    evo: 0,
    wins: 0,
    losses: 0,
    pvpW: 0,
    pvpL: 0,
    energy: Number(gameSettings.energy_max || 100),
    energyUpdatedAt: Date.now(),
    party: [],
    kido: race === 'shinigami' ? { had: [1, 4, 31], bak: [1, 39] } : { had: [1], bak: [1] },
    bond: 0,
    winChain: 0,
    createdAt: Date.now(),
  };
  characters.set(userId, ch);
  inventories.set(userId, { pot_hp_small: 3, mat_reishi: 3 });
  logActivity(userId, 'progression', `Awakened as a ${r.name_en} in ${LOCATIONS[r.home]?.en || 'Soul Society'}.`, `به عنوان ${r.name_fa} بیدار شد.`);
  return { ok: true, ch };
}

export function upgradeStat(ch: CharacterDoc, stat: StatKey, amount: number): boolean {
  if (!STATS.includes(stat) || ch.points <= 0 || !Number.isFinite(amount) || amount <= 0) return false;
  const spend = Math.min(ch.points, Math.max(1, Math.floor(amount)));
  const cap = Number(gameSettings.stat_max || 450);
  if (ch.stats[stat] >= cap) return false;
  const actual = Math.min(spend, cap - ch.stats[stat]);
  ch.stats[stat] += actual;
  ch.points -= actual;
  return true;
}

function buildPlayerFighter(ch: CharacterDoc, hpRatio = 1.0): Fighter {
  const r = RACES[ch.race];
  const pb = partyBonuses(ch);
  const eq = effectiveEquipmentBonuses(ch);
  const w = ALL_WEAPONS[ch.weaponId] || STARTER_WEAPONS[ch.race];
  const statsWithGear: Record<StatKey, number> = {
    zanjutsu: ch.stats.zanjutsu + (eq.stats.zanjutsu || 0),
    kido: ch.stats.kido + (eq.stats.kido || 0),
    hakuda: ch.stats.hakuda + (eq.stats.hakuda || 0),
    hoho: ch.stats.hoho + (eq.stats.hoho || 0),
    reiatsu: ch.stats.reiatsu + (eq.stats.reiatsu || 0),
  };
  const playerMaxHp = maxHp(ch.level, softStat(statsWithGear.hakuda), r.mods.hp || 1.0);
  const playerRe = maxReiatsu(ch.level, softStat(statsWithGear.reiatsu));
  return {
    name: ch.name,
    level: ch.level,
    race: ch.race,
    ai: false,
    stats: statsWithGear,
    hp: Math.max(1, Math.round(playerMaxHp * Math.max(0.2, Math.min(1, hpRatio)))),
    max_hp: playerMaxHp,
    re: playerRe,
    max_re: playerRe,
    armor: 4 + ch.level * 1.2 + eq.def,
    weapon: {
      id: w.id,
      name_en: w.name_en,
      name_fa: w.name_fa,
      attack: Math.round(w.attack * (1 + 0.06 * ch.weaponPlus)),
      crit: w.crit,
      element: w.element,
      weapon_type: w.weapon_type,
      skills: w.skills,
    },
    mods: {
      dmg: (r.mods.dmg || 1.0) * (1 + pb.dmg),
      def: (r.mods.def || 1.0) * (1 + pb.def),
      kido: (r.mods.kido || 1.0) * (1 + pb.kido),
      crit: r.mods.crit || 0,
      pierce: r.mods.pierce || 0,
    },
    kido: { had: [...ch.kido.had], bak: [...ch.kido.bak] },
    guard: false,
    shield: 0,
    fx: [],
    x: { flash: 0, charge: 0, chant: 0, open: 0, cd: 0, res_used: 0, buff_t: 0, buff_m: 1.0, gauge: 0, awake: 0 },
  };
}

export function startPveBattle(
  ch: CharacterDoc,
  mode: 'wild' | 'elite' | 'tower' | 'dungeon' | 'duel' = 'wild',
  opponentId?: string
): BattleState {
  const loc = LOCATIONS[ch.location] || LOCATIONS.soul_society;
  const foePool = loc.enemies;
  const picked = foePool[Math.floor(Math.random() * foePool.length)];
  const a = buildPlayerFighter(ch, mode === 'tower' ? ch.towerHpRatio : 1.0);

  let b: Fighter;
  if (mode === 'duel') {
    const rivals = Array.from(characters.values()).filter((c) => c.userId !== ch.userId);
    const rival = (opponentId ? characters.get(opponentId) : null) ||
      rivals.sort((x, y) => Math.abs(x.level - ch.level) - Math.abs(y.level - ch.level))[0];
    if (rival) {
      const rf = buildPlayerFighter(rival, 1.0);
      b = { ...rf, ai: true };
    } else {
      b = buildPlayerFighter(ch, 1.0);
      b.ai = true;
      b.name = 'Shadow Mirror';
    }
  } else {
    const floorBonus = mode === 'tower' ? Math.max(0, ch.towerFloor - 1) * 3 : mode === 'dungeon' ? 4 : 0;
    const foeLvl = Math.max(1, ch.level + (mode === 'elite' ? 2 : 0) + floorBonus);
    const scale = mode === 'elite' ? 1.45 : mode === 'dungeon' ? 1.35 : mode === 'tower' ? 1.15 + ch.towerFloor * 0.08 : 1.0;
    const foeRace: RaceKey = loc.race || (/hollow|gillian|adjuchas|arrancar|espada/i.test(picked.en) ? 'hollow' : 'shinigami');
    const foeHp = Math.round((110 + foeLvl * 48) * scale * 1.35);
    const foeRe = Math.round(50 + foeLvl * 15);
    const namePrefix =
      mode === 'tower' ? `Tower F${ch.towerFloor} · ` : mode === 'dungeon' ? 'Dungeon Warden · ' : mode === 'elite' ? 'Elite · ' : '';
    b = {
      name: `${namePrefix}${picked.en}`,
      level: foeLvl,
      race: foeRace,
      ai: true,
      stats: {
        zanjutsu: Math.round(6 + foeLvl * 1.8 * scale),
        kido: Math.round(4 + foeLvl * 1.2),
        hakuda: Math.round(6 + foeLvl * 1.5),
        hoho: Math.min(100, Math.round(6 + foeLvl * 1.3)),
        reiatsu: Math.round(6 + foeLvl * 1.4),
      },
      hp: foeHp,
      max_hp: foeHp,
      re: foeRe,
      max_re: foeRe,
      armor: Math.round(2 + foeLvl * 0.9),
      weapon: {
        id: 'foe_claw',
        name_en: 'Spirit Claw',
        name_fa: 'چنگال روحی',
        attack: Math.round((16 + foeLvl * 3.5) * scale),
        crit: 0.03,
        element: 'shadow',
        weapon_type: 'melee',
        skills: [],
      },
      mods: { dmg: mode === 'elite' || mode === 'dungeon' ? 1.15 : 1.0, def: 1.0, kido: 1.0 },
      kido: { had: [1], bak: [1] },
      guard: false,
      shield: 0,
      fx: [],
      x: { flash: 0, charge: 0, chant: 0, open: 0, cd: 0, res_used: 0, buff_t: 0, buff_m: 1.0, gauge: 0, awake: 0 },
    };
  }

  const sid = crypto.randomUUID();
  const state: BattleState = {
    sid,
    userId: ch.userId,
    kind: mode,
    locationId: loc.id,
    turn: 0,
    status: 'active',
    a,
    b,
    log: [`⚔️ ${a.name} encounters ${b.name} (Lv.${b.level}) in ${loc.en}!`],
  };
  battles.set(sid, state);
  return state;
}

export function settleBattleWin(ch: CharacterDoc, bState: BattleState): void {
  const mult =
    bState.kind === 'elite'
      ? 2.0
      : bState.kind === 'dungeon'
        ? 2.2
        : bState.kind === 'tower'
          ? 1.5 + ch.towerFloor * 0.15
          : bState.kind === 'duel'
            ? 1.6
            : 1.0;
  const baseXp = (42 + bState.b.level * 18) * Number(gameSettings.battle_xp_boost || 3.0) * mult;
  const baseCoins = (25 + bState.b.level * 11) * mult;
  const { gainedXp, leveledUp } = addXp(ch, baseXp);
  const gainedCoins = addCoins(ch, baseCoins);
  ch.wins += 1;
  ch.winChain += 1;
  ch.bond = Math.min(500, ch.bond + (bState.kind === 'tower' ? 4 : 2));
  if (ch.bond >= 40) ch.shikaiUnlocked = true;
  if (ch.bond >= 100 && ch.level >= 35) ch.bankaiUnlocked = true;

  if (bState.kind === 'tower') {
    ch.towerHpRatio = Math.max(0.25, bState.a.hp / Math.max(1, bState.a.max_hp));
    ch.towerBestFloor = Math.max(ch.towerBestFloor, ch.towerFloor);
    ch.towerFloor += 1;
    bumpQuest(ch.userId, 'tower_clear', 1);
  } else if (bState.kind === 'dungeon') {
    ch.dungeonsCleared += 1;
  } else if (bState.kind === 'duel') {
    ch.pvpW += 1;
    ch.rating += 24;
    bumpQuest(ch.userId, 'duel_win', 1);
  }

  if (ch.guildId) {
    const g = guilds.get(ch.guildId);
    if (g) g.warPoints += Math.round(15 * mult);
  }

  worldState.threat = Math.max(0, Math.round((worldState.threat - 0.5) * 10) / 10);
  worldState.stability = Math.min(100, Math.round((worldState.stability + 0.3) * 10) / 10);
  bumpQuest(ch.userId, 'battle_win', 1);

  // Advance active world event progress
  for (const ev of worldEvents) {
    if (ev.status === 'active') {
      ev.progress = Math.min(ev.goal, ev.progress + (bState.kind === 'dungeon' ? 6 : 2));
      if (ev.progress >= ev.goal) ev.status = 'completed';
    }
  }

  let dropName: string | undefined;
  if (Math.random() < Number(gameSettings.pve_drop_chance || 0.45) || bState.kind === 'dungeon') {
    const itemKey = Math.random() < 0.5 ? 'pot_hp_small' : Math.random() < 0.72 ? 'mat_reishi' : 'mat_soul_steel';
    invAdd(ch.userId, itemKey, 1);
    dropName = ITEMS[itemKey].name_en;
  }

  bState.rewards = { xp: gainedXp, coins: gainedCoins, dropName, leveledUp };
  logActivity(
    ch.userId,
    'combat',
    `Victory over ${bState.b.name} (+${gainedXp} XP, +${gainedCoins} coins).`,
    `پیروزی بر ${bState.b.name} (+${gainedXp} تجربه، +${gainedCoins} سکه).`
  );
}

export function settleBattleLoss(ch: CharacterDoc, bState: BattleState): void {
  ch.losses += 1;
  ch.winChain = 0;
  if (bState.kind === 'tower') {
    ch.towerFloor = 1;
    ch.towerHpRatio = 1;
  } else if (bState.kind === 'duel') {
    ch.pvpL += 1;
    ch.rating = Math.max(800, ch.rating - 14);
  }
}

export function summonGacha(
  ch: CharacterDoc,
  count: 1 | 10
): { ok: true; results: Array<{ char: typeof CHARS[0]; copies: number; isNew: boolean }>; cost: number } | { ok: false; error: string } {
  const cost = Number(gameSettings.gacha_cost || 1500) * (count === 10 ? 9 : 1);
  if (ch.coins < cost) return { ok: false, error: `Not enough coins (need ${cost}).` };
  ch.coins -= cost;
  const g = getGacha(ch.userId);
  const results: Array<{ char: typeof CHARS[0]; copies: number; isNew: boolean }> = [];

  for (let i = 0; i < count; i++) {
    g.pulls += 1;
    g.pityRare += 1;
    g.pityLegend += 1;
    g.pityMythic += 1;

    let rarity: Rarity = 'Common';
    if (g.pityMythic >= Number(gameSettings.gacha_pity_mythic || 150)) {
      rarity = 'Mythic';
    } else if (g.pityLegend >= Number(gameSettings.gacha_pity_legendary || 50)) {
      rarity = 'Legendary';
    } else if (g.pityRare >= Number(gameSettings.gacha_pity_rare || 10)) {
      rarity = 'Rare';
    } else {
      const roll = Math.random() * 100;
      let acc = 0;
      for (const r of ['Mythic', 'Legendary', 'Epic', 'Rare', 'Uncommon', 'Common'] as Rarity[]) {
        acc += GACHA_RATES[r];
        if (roll <= acc) {
          rarity = r;
          break;
        }
      }
    }

    if (rarity === 'Mythic') {
      g.pityMythic = 0;
      g.pityLegend = 0;
      g.pityRare = 0;
    } else if (rarity === 'Legendary') {
      g.pityLegend = 0;
      g.pityRare = 0;
    } else if (rarity === 'Rare' || rarity === 'Epic') {
      g.pityRare = 0;
    }

    const pool = CHARS.filter((c) => c.rarity === rarity);
    const picked = pool[Math.floor(Math.random() * pool.length)] || CHARS[0];
    const prev = g.chars[picked.id] || 0;
    g.chars[picked.id] = prev + 1;
    if (ch.party.length < 3 && !ch.party.includes(picked.id)) {
      ch.party.push(picked.id);
    }
    results.push({ char: picked, copies: g.chars[picked.id], isNew: prev === 0 });
  }
  bumpQuest(ch.userId, 'gacha_pull', count);
  logActivity(ch.userId, 'progression', `Summoned ${count} spirit companion(s).`, `${count} احضار روح انجام شد.`);
  return { ok: true, results, cost };
}

export function hitWorldBoss(ch: CharacterDoc): { ok: true; damage: number; killed: boolean; xp: number; coins: number } | { ok: false; error: string } {
  if (!worldState.activeBoss.active || worldState.activeBoss.hp <= 0) {
    worldState.activeBoss = makeBoss();
  }
  const boss = worldState.activeBoss;
  const raw = powerOf(ch) * 1.8 + ch.level * 25 + Math.random() * 120;
  const dmg = Math.max(25, Math.round(raw));
  boss.hp = Math.max(0, boss.hp - dmg);
  boss.hits += 1;
  ch.bossHits += 1;
  if (!boss.contributors[ch.userId]) {
    boss.contributors[ch.userId] = { name: ch.name, damage: 0 };
  }
  boss.contributors[ch.userId].damage += dmg;

  const { gainedXp } = addXp(ch, 50 + Math.round(dmg * 0.08));
  const gainedCoins = addCoins(ch, 40 + Math.round(dmg * 0.04));
  bumpQuest(ch.userId, 'boss_hit', 1);

  for (const ev of worldEvents) {
    if (ev.status === 'active') {
      ev.progress = Math.min(ev.goal, ev.progress + 10);
      if (ev.progress >= ev.goal) ev.status = 'completed';
    }
  }

  let killed = false;
  if (boss.hp <= 0) {
    killed = true;
    boss.active = false;
    worldState.threat = Math.max(0, worldState.threat - 8);
    addXp(ch, 300);
    addCoins(ch, 500);
    worldState.activeBoss = makeBoss();
  }
  logActivity(ch.userId, 'combat', `Struck World Boss ${boss.name_en} for ${dmg} DMG.`, `${dmg} آسیب به باس جهانی ${boss.name_fa} وارد شد.`);
  return { ok: true, damage: dmg, killed, xp: gainedXp, coins: gainedCoins };
}

export function claimDaily(ch: CharacterDoc): { ok: true; coins: number; streak: number } | { ok: false; error: string } {
  const today = new Date().toISOString().slice(0, 10);
  const rec = dailyClaims.get(ch.userId);
  if (rec && rec.day === today) {
    return { ok: false, error: "You've already claimed today's reward. Come back tomorrow." };
  }
  const streak = rec ? rec.streak + 1 : 1;
  dailyClaims.set(ch.userId, { day: today, streak });
  const coins = addCoins(ch, 250 + Math.min(streak, 14) * 40);
  invAdd(ch.userId, 'pot_hp_small', 1);
  bumpQuest(ch.userId, 'daily_claim', 1);
  logActivity(ch.userId, 'progression', `Claimed Daily Tribute (Streak ${streak}).`, `جایزه روزانه دریافت شد (رشته ${streak}).`);
  return { ok: true, coins, streak };
}

export function trainZanpakuto(ch: CharacterDoc): { ok: true; bondGained: number; shikaiUnlocked: boolean; bankaiUnlocked: boolean } | { ok: false; error: string } {
  const cost = 120 + ch.bond * 3;
  if (ch.coins < cost) return { ok: false, error: `Need ${cost} coins to commune with your blade.` };
  if (!spendEnergy(ch, 8)) return { ok: false, error: 'Need 8 energy for Jinzen meditation.' };
  ch.coins -= cost;
  const gain = 6 + Math.floor(Math.random() * 6);
  ch.bond = Math.min(500, ch.bond + gain);
  if (ch.bond >= 40) ch.shikaiUnlocked = true;
  if (ch.bond >= 100 && ch.level >= 35) ch.bankaiUnlocked = true;
  addXp(ch, 35 + ch.level * 4);
  logActivity(ch.userId, 'progression', `Jinzen training raised blade bond to ${ch.bond}.`, `تمرین جینزن پیوند تیغه را به ${ch.bond} رساند.`);
  return { ok: true, bondGained: gain, shikaiUnlocked: ch.shikaiUnlocked, bankaiUnlocked: ch.bankaiUnlocked };
}

export function advanceEvolution(ch: CharacterDoc): { ok: true; evo: number; stageName: string } | { ok: false; error: string } {
  const next = ch.evo + 1;
  if (next >= LEVEL_GATES.length) return { ok: false, error: 'Maximum evolution stage reached.' };
  const reqLevel = LEVEL_GATES[next];
  if (ch.level < reqLevel) return { ok: false, error: `Requires Level ${reqLevel} for Evolution Stage ${next + 1}.` };
  const cost = next * 800;
  if (ch.coins < cost) return { ok: false, error: `Requires ${cost} coins for evolution ritual.` };
  ch.coins -= cost;
  ch.evo = next;
  ch.points += 4;
  if (next >= 1) ch.shikaiUnlocked = true;
  if (next >= 3) ch.bankaiUnlocked = true;
  const stageName = RACES[ch.race].evo[next].en;
  logActivity(ch.userId, 'progression', `Ascended to Evolution Stage ${next + 1}: ${stageName}.`, `صعود به مرحله‌ی تکامل ${next + 1}.`);
  return { ok: true, evo: ch.evo, stageName };
}

export function learnKidoSpell(ch: CharacterDoc, kind: 'had' | 'bak', num: number): { ok: true } | { ok: false; error: string } {
  const list = kind === 'had' ? HADO_SPELLS : BAKUDO_SPELLS;
  const spell = list.find((s) => s.num === num);
  if (!spell) return { ok: false, error: 'Unknown Kidō spell.' };
  if (ch.kido[kind].includes(num)) return { ok: false, error: 'Spell already mastered.' };
  const cost = num * 35 + 150;
  if (ch.coins < cost) return { ok: false, error: `Need ${cost} coins to study this Kidō.` };
  ch.coins -= cost;
  ch.kido[kind].push(num);
  ch.kido[kind].sort((a, b) => a - b);
  return { ok: true };
}

export function buyShopItem(ch: CharacterDoc, kind: 'item' | 'weapon', id: string, qty = 1): { ok: true; spent: number } | { ok: false; error: string } {
  const cleanQty = Math.max(1, Math.min(20, Math.floor(qty)));
  if (kind === 'weapon') {
    const w = ALL_WEAPONS[id];
    if (!w) return { ok: false, error: 'Weapon not found in Urahara Shop.' };
    if (ch.level < w.level_req) return { ok: false, error: `Requires Level ${w.level_req}.` };
    if (ch.ownedWeapons.includes(w.id)) return { ok: false, error: 'You already own this weapon.' };
    if (ch.coins < w.base_price) return { ok: false, error: `Need ${w.base_price} coins.` };
    ch.coins -= w.base_price;
    ch.ownedWeapons.push(w.id);
    ch.weaponId = w.id;
    ch.weaponPlus = 0;
    return { ok: true, spent: w.base_price };
  }
  const item = ITEMS[id];
  if (!item) return { ok: false, error: 'Item not found.' };
  const totalCost = item.base_price * cleanQty;
  if (ch.coins < totalCost) return { ok: false, error: `Need ${totalCost} coins.` };
  ch.coins -= totalCost;
  invAdd(ch.userId, id, cleanQty);
  return { ok: true, spent: totalCost };
}

export function equipOrUseInventory(ch: CharacterDoc, kind: 'item' | 'weapon', id: string): { ok: true; message: string } | { ok: false; error: string } {
  if (kind === 'weapon') {
    if (!ch.ownedWeapons.includes(id)) return { ok: false, error: 'You do not own this weapon.' };
    const w = ALL_WEAPONS[id];
    if (!w) return { ok: false, error: 'Unknown weapon.' };
    ch.weaponId = id;
    return { ok: true, message: `Equipped ${w.name_en}.` };
  }
  const inv = getInv(ch.userId);
  if ((inv[id] || 0) <= 0) return { ok: false, error: 'Item not in inventory.' };
  const item = ITEMS[id];
  if (!item) return { ok: false, error: 'Unknown item.' };
  if (item.category === 'armor') {
    ch.equippedArmorId = ch.equippedArmorId === id ? null : id;
    return { ok: true, message: ch.equippedArmorId ? `Equipped ${item.name_en}.` : `Unequipped ${item.name_en}.` };
  }
  if (item.category === 'accessory') {
    ch.equippedAccessoryId = ch.equippedAccessoryId === id ? null : id;
    return { ok: true, message: ch.equippedAccessoryId ? `Equipped ${item.name_en}.` : `Unequipped ${item.name_en}.` };
  }
  if (item.category === 'artifact') {
    ch.equippedArtifactId = ch.equippedArtifactId === id ? null : id;
    return { ok: true, message: ch.equippedArtifactId ? `Attuned ${item.name_en}.` : `Removed ${item.name_en}.` };
  }
  if (item.category === 'potion') {
    invRemove(ch.userId, id, 1);
    const maxEn = Number(gameSettings.energy_max || 100);
    ch.energy = Math.min(maxEn, ch.energy + 25);
    return { ok: true, message: `Used ${item.name_en}: restored +25 Energy.` };
  }
  return { ok: false, error: 'Materials are used in the Soul Forge.' };
}

export function togglePartyCompanion(ch: CharacterDoc, charId: string): { ok: true } | { ok: false; error: string } {
  const g = getGacha(ch.userId);
  if (!g.chars[charId]) return { ok: false, error: 'You have not summoned this spirit.' };
  if (ch.party.includes(charId)) {
    ch.party = ch.party.filter((id) => id !== charId);
    return { ok: true };
  }
  if (ch.party.length >= 3) return { ok: false, error: 'Party is full (max 3). Remove one first.' };
  ch.party.push(charId);
  return { ok: true };
}

export function createGuild(
  ch: CharacterDoc,
  name: string,
  tag: string,
  realm: WorldRealm
): { ok: true; guild: GuildDoc } | { ok: false; error: string } {
  if (ch.guildId) return { ok: false, error: 'Leave your current guild first.' };
  const cleanName = name.trim();
  const cleanTag = tag.trim().toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 5);
  if (cleanName.length < 3 || cleanName.length > 28) return { ok: false, error: 'Guild name must be 3–28 chars.' };
  if (cleanTag.length < 2) return { ok: false, error: 'Tag must be 2–5 alphanumeric characters.' };
  if (ch.coins < 500) return { ok: false, error: 'Need 500 coins to charter a Squad/Guild.' };
  ch.coins -= 500;
  const g: GuildDoc = {
    id: `g_${crypto.randomBytes(4).toString('hex')}`,
    name: cleanName,
    tag: cleanTag,
    realm,
    leaderId: ch.userId,
    leaderName: ch.name,
    level: 1,
    treasury: 500,
    territory_en: 'Outer Rukongai Outpost',
    territory_fa: 'پاسگاه حاشیه‌ی روکونگای',
    warPoints: 50,
    memberIds: [ch.userId],
    description_en: `Founded by ${ch.name}.`,
    description_fa: `بنیان‌گذاری‌شده توسط ${ch.name}.`,
    createdAt: Date.now(),
  };
  guilds.set(g.id, g);
  ch.guildId = g.id;
  logActivity(ch.userId, 'guild', `Founded Squad "${g.name}" [${g.tag}].`, `جوخه‌ی «${g.name}» را بنیان‌گذاری کرد.`);
  return { ok: true, guild: g };
}

export function joinGuild(ch: CharacterDoc, guildId: string): { ok: true } | { ok: false; error: string } {
  const g = guilds.get(guildId);
  if (!g) return { ok: false, error: 'Guild not found.' };
  if (ch.guildId) return { ok: false, error: 'Leave your current guild first.' };
  if (!g.memberIds.includes(ch.userId)) g.memberIds.push(ch.userId);
  ch.guildId = g.id;
  logActivity(ch.userId, 'guild', `Joined ${g.name}.`, `به جوخه‌ی ${g.name} پیوست.`);
  return { ok: true };
}

export function leaveGuild(ch: CharacterDoc): { ok: true } | { ok: false; error: string } {
  if (!ch.guildId) return { ok: false, error: 'Not in a guild.' };
  const g = guilds.get(ch.guildId);
  if (g) {
    g.memberIds = g.memberIds.filter((id) => id !== ch.userId);
  }
  ch.guildId = null;
  return { ok: true };
}

export function depositGuild(ch: CharacterDoc, amount: number): { ok: true } | { ok: false; error: string } {
  if (!ch.guildId) return { ok: false, error: 'Join a guild first.' };
  const g = guilds.get(ch.guildId);
  if (!g) return { ok: false, error: 'Guild not found.' };
  const clean = Math.floor(amount);
  if (!Number.isFinite(clean) || clean < 50) return { ok: false, error: 'Minimum deposit is 50 coins.' };
  if (ch.coins < clean) return { ok: false, error: 'Not enough coins.' };
  ch.coins -= clean;
  g.treasury += clean;
  g.warPoints += Math.floor(clean / 25);
  if (g.treasury >= g.level * 12000) g.level += 1;
  logActivity(ch.userId, 'guild', `Deposited ${clean} coins to ${g.name}.`, `${clean} سکه به خزانه‌ی ${g.name} واریز کرد.`);
  return { ok: true };
}

export function claimBounty(ch: CharacterDoc, bountyId: string): { ok: true; coins: number; xp: number } | { ok: false; error: string } {
  const b = BOUNTIES.find((item) => item.id === bountyId);
  if (!b) return { ok: false, error: 'Bounty not found.' };
  if (ch.level < b.minLevel) return { ok: false, error: `Requires Level ${b.minLevel}.` };
  const today = new Date().toISOString().slice(0, 10);
  const claims = bountyClaims.get(ch.userId) || {};
  if (claims[bountyId] === today) return { ok: false, error: 'Bounty already completed today.' };
  if (!spendEnergy(ch, 12)) return { ok: false, error: 'Need 12 energy to hunt this bounty.' };
  claims[bountyId] = today;
  bountyClaims.set(ch.userId, claims);
  const coins = addCoins(ch, b.rewardCoins);
  const { gainedXp } = addXp(ch, b.rewardXp);
  ch.wins += 1;
  logActivity(ch.userId, 'combat', `Completed bounty: ${b.target_en} (+${coins} coins).`, `جایزه‌ی شکار ${b.target_fa} دریافت شد.`);
  return { ok: true, coins, xp: gainedXp };
}

export function computeAchievements(ch: CharacterDoc) {
  return ACHIEVEMENTS.map((a) => {
    const val =
      a.metric === 'wins'
        ? ch.wins
        : a.metric === 'level'
          ? ch.level
          : a.metric === 'boss_hits'
            ? ch.bossHits
            : a.metric === 'tower'
              ? ch.towerBestFloor
              : a.metric === 'rating'
                ? ch.rating
                : ch.bond;
    const unlocked = val >= a.target;
    return { ...a, current: val, unlocked };
  });
}

export function claimEventReward(ch: CharacterDoc, eventId: string): { ok: true; coins: number; xp: number } | { ok: false; error: string } {
  const ev = worldEvents.find((e) => e.id === eventId);
  if (!ev) return { ok: false, error: 'Event not found.' };
  if (ev.status !== 'completed') return { ok: false, error: 'Event objective is not yet completed.' };
  let claimed = eventClaims.get(ch.userId);
  if (!claimed) {
    claimed = new Set();
    eventClaims.set(ch.userId, claimed);
  }
  if (claimed.has(eventId)) return { ok: false, error: 'Event reward already claimed.' };
  claimed.add(eventId);
  const coins = addCoins(ch, ev.rewardCoins);
  const { gainedXp } = addXp(ch, ev.rewardXp);
  return { ok: true, coins, xp: gainedXp };
}

export function listMarketItem(ch: CharacterDoc, itemId: string, price: number): { ok: true; listing: MarketListing } | { ok: false; error: string } {
  const cleanPrice = Math.floor(price);
  if (!ITEMS[itemId]) return { ok: false, error: 'Invalid item.' };
  if (!Number.isFinite(cleanPrice) || cleanPrice < 20 || cleanPrice > 500_000) {
    return { ok: false, error: 'Price must be 20–500,000 coins.' };
  }
  if (!invRemove(ch.userId, itemId, 1)) return { ok: false, error: 'You do not own this item.' };
  const listing: MarketListing = {
    id: `mkt_${crypto.randomBytes(4).toString('hex')}`,
    sellerId: ch.userId,
    sellerName: ch.name,
    itemId,
    qty: 1,
    price: cleanPrice,
    createdAt: Date.now(),
  };
  marketListings.set(listing.id, listing);
  return { ok: true, listing };
}

export function buyMarketListing(ch: CharacterDoc, listingId: string): { ok: true; itemName: string } | { ok: false; error: string } {
  const listing = marketListings.get(listingId);
  if (!listing) return { ok: false, error: 'Listing unavailable.' };
  if (listing.sellerId === ch.userId) return { ok: false, error: 'Cannot buy your own listing.' };
  if (ch.coins < listing.price) return { ok: false, error: `Need ${listing.price} coins.` };
  ch.coins -= listing.price;
  invAdd(ch.userId, listing.itemId, listing.qty);
  const seller = characters.get(listing.sellerId);
  if (seller) seller.coins += listing.price;
  marketListings.delete(listingId);
  return { ok: true, itemName: ITEMS[listing.itemId]?.name_en || listing.itemId };
}

export type LeaderboardCategory =
  | 'overall'
  | 'pvp'
  | 'power'
  | 'level'
  | 'guild'
  | 'world_boss'
  | 'tower'
  | 'achievements'
  | 'race';

export function getLeaderboard(opts: {
  category?: LeaderboardCategory;
  race?: string;
  search?: string;
  page?: number;
  limit?: number;
  currentUserId?: string;
}) {
  const cat = opts.category || 'overall';
  const page = Math.max(1, opts.page || 1);
  const limit = Math.max(5, Math.min(25, opts.limit || 10));
  const q = (opts.search || '').trim().toLowerCase();

  if (cat === 'guild') {
    const allGuilds = Array.from(guilds.values())
      .map((g) => ({
        id: g.id,
        userId: g.leaderId,
        name: g.name,
        tag: g.tag,
        race: 'shinigami' as RaceKey,
        level: g.level,
        rating: g.warPoints,
        power: g.treasury,
        score: g.warPoints,
        wins: g.memberIds.length,
        guildName: g.territory_en,
      }))
      .filter((g) => !q || g.name.toLowerCase().includes(q) || g.tag.toLowerCase().includes(q))
      .sort((a, b) => b.score - a.score);
    const paged = allGuilds.slice((page - 1) * limit, page * limit);
    return {
      category: cat,
      total: allGuilds.length,
      page,
      totalPages: Math.max(1, Math.ceil(allGuilds.length / limit)),
      entries: paged.map((row, idx) => ({ ...row, rank: (page - 1) * limit + idx + 1 })),
      podium: allGuilds.slice(0, 3).map((row, idx) => ({ ...row, rank: idx + 1 })),
      me: null,
    };
  }

  let pool = Array.from(characters.values());
  if (opts.race && opts.race !== 'all') {
    pool = pool.filter((c) => c.race === opts.race);
  }

  const scored = pool.map((c) => {
    const pwr = powerOf(c);
    const achCount = computeAchievements(c).filter((a) => a.unlocked).length;
    const score =
      cat === 'pvp'
        ? c.rating
        : cat === 'power'
          ? pwr
          : cat === 'level'
            ? c.level
            : cat === 'world_boss'
              ? c.bossHits
              : cat === 'tower'
                ? c.towerBestFloor
                : cat === 'achievements'
                  ? achCount * 100 + c.level
                  : Math.round(pwr * 0.45 + c.rating * 0.7 + c.level * 18);
    return {
      id: c.userId,
      userId: c.userId,
      name: c.name,
      race: c.race,
      level: c.level,
      rating: c.rating,
      power: pwr,
      wins: c.wins,
      towerBestFloor: c.towerBestFloor,
      bossHits: c.bossHits,
      achCount,
      guildName: c.guildId ? guilds.get(c.guildId)?.name || '—' : '—',
      score,
    };
  });

  scored.sort((a, b) => b.score - a.score || b.level - a.level);
  const fullWithRank = scored.map((row, idx) => ({ ...row, rank: idx + 1 }));

  let me: { rank: number; score: number; nextGap: number; nextName: string | null } | null = null;
  if (opts.currentUserId) {
    const idx = fullWithRank.findIndex((r) => r.userId === opts.currentUserId);
    if (idx >= 0) {
      const above = idx > 0 ? fullWithRank[idx - 1] : null;
      me = {
        rank: fullWithRank[idx].rank,
        score: fullWithRank[idx].score,
        nextGap: above ? Math.max(1, above.score - fullWithRank[idx].score) : 0,
        nextName: above ? above.name : null,
      };
    }
  }

  const filtered = q
    ? fullWithRank.filter((r) => r.name.toLowerCase().includes(q) || r.guildName.toLowerCase().includes(q))
    : fullWithRank;
  const paged = filtered.slice((page - 1) * limit, page * limit);
  return {
    category: cat,
    total: filtered.length,
    page,
    totalPages: Math.max(1, Math.ceil(filtered.length / limit)),
    entries: paged,
    podium: fullWithRank.slice(0, 3),
    me,
  };
}

export function getHallOfFame(category: HallOfFameCategory = 'strongest', seasonFilter: number | 'all' = 'all') {
  // Build dynamic Season 4 live qualifiers from actual players & guilds
  const livePlayers = Array.from(characters.values());
  const season4: HallRecord[] = [];
  const gName = (gid: string | null) => (gid ? guilds.get(gid)?.name || 'Independent' : 'Independent');

  if (category === 'strongest' || category === 'seasonal_champions') {
    livePlayers
      .filter((c) => c.level >= 20)
      .sort((a, b) => powerOf(b) - powerOf(a))
      .slice(0, 3)
      .forEach((c, i) => {
        season4.push({
          id: `live_str_${c.userId}`,
          category,
          season: 4,
          name: c.name,
          title_en: titleOf(c, 'en'),
          title_fa: titleOf(c, 'fa'),
          race: c.race,
          guild: gName(c.guildId),
          rank: i + 1,
          statLabel_en: 'Combat Power',
          statLabel_fa: 'قدرت نبرد',
          statValue: powerOf(c).toLocaleString('en-US'),
          achievedAt: 'Season IV · Live',
          userId: c.userId,
        });
      });
  } else if (category === 'pvp_legends') {
    livePlayers
      .filter((c) => c.rating >= 1300)
      .sort((a, b) => b.rating - a.rating)
      .slice(0, 3)
      .forEach((c, i) => {
        season4.push({
          id: `live_pvp_${c.userId}`,
          category,
          season: 4,
          name: c.name,
          title_en: rankLabel(c.rating, 'en'),
          title_fa: rankLabel(c.rating, 'fa'),
          race: c.race,
          guild: gName(c.guildId),
          rank: i + 1,
          statLabel_en: 'PvP Rating',
          statLabel_fa: 'رتبه‌ی دوئل',
          statValue: String(c.rating),
          achievedAt: 'Season IV · Live',
          userId: c.userId,
        });
      });
  } else if (category === 'bankai_masters') {
    livePlayers
      .filter((c) => c.bond >= 80)
      .sort((a, b) => b.bond - a.bond)
      .slice(0, 3)
      .forEach((c, i) => {
        season4.push({
          id: `live_bnk_${c.userId}`,
          category,
          season: 4,
          name: c.name,
          title_en: c.zanpakutoName_en,
          title_fa: c.zanpakutoName_fa,
          race: c.race,
          guild: gName(c.guildId),
          rank: i + 1,
          statLabel_en: 'Blade Bond',
          statLabel_fa: 'پیوند تیغه',
          statValue: `${c.bond} / 500`,
          achievedAt: 'Season IV · Live',
          userId: c.userId,
        });
      });
  } else if (category === 'hollow_sovereigns') {
    livePlayers
      .filter((c) => c.race === 'hollow' || c.race === 'arrancar')
      .sort((a, b) => b.level - a.level)
      .slice(0, 3)
      .forEach((c, i) => {
        season4.push({
          id: `live_hlw_${c.userId}`,
          category,
          season: 4,
          name: c.name,
          title_en: titleOf(c, 'en'),
          title_fa: titleOf(c, 'fa'),
          race: c.race,
          guild: gName(c.guildId),
          rank: i + 1,
          statLabel_en: 'Espada Level',
          statLabel_fa: 'سطح اسپادا',
          statValue: `Lv. ${c.level}`,
          achievedAt: 'Season IV · Live',
          userId: c.userId,
        });
      });
  } else if (category === 'boss_slayers') {
    livePlayers
      .filter((c) => c.bossHits > 0)
      .sort((a, b) => b.bossHits - a.bossHits)
      .slice(0, 3)
      .forEach((c, i) => {
        season4.push({
          id: `live_bss_${c.userId}`,
          category,
          season: 4,
          name: c.name,
          title_en: 'World Boss Vanguard',
          title_fa: 'پیشگام نبرد باس جهانی',
          race: c.race,
          guild: gName(c.guildId),
          rank: i + 1,
          statLabel_en: 'Boss Strikes',
          statLabel_fa: 'ضربات باس',
          statValue: `${c.bossHits} Hits`,
          achievedAt: 'Season IV · Live',
          userId: c.userId,
        });
      });
  } else if (category === 'expedition_legends') {
    livePlayers
      .sort((a, b) => b.expeditions - a.expeditions)
      .slice(0, 3)
      .forEach((c, i) => {
        season4.push({
          id: `live_exp_${c.userId}`,
          category,
          season: 4,
          name: c.name,
          title_en: LOCATIONS[c.location]?.en || 'Soul Society',
          title_fa: LOCATIONS[c.location]?.fa || 'سول‌سوسایتی',
          race: c.race,
          guild: gName(c.guildId),
          rank: i + 1,
          statLabel_en: 'Expeditions',
          statLabel_fa: 'کاوش‌ها',
          statValue: `${c.expeditions} Runs`,
          achievedAt: 'Season IV · Live',
          userId: c.userId,
        });
      });
  } else if (category === 'guild_legends') {
    Array.from(guilds.values())
      .sort((a, b) => b.warPoints - a.warPoints)
      .slice(0, 3)
      .forEach((g, i) => {
        season4.push({
          id: `live_gld_${g.id}`,
          category,
          season: 4,
          name: g.name,
          title_en: g.territory_en,
          title_fa: g.territory_fa,
          race: 'shinigami',
          guild: g.tag,
          rank: i + 1,
          statLabel_en: 'War Points',
          statLabel_fa: 'امتیاز جنگ',
          statValue: g.warPoints.toLocaleString('en-US'),
          achievedAt: 'Season IV · Live',
        });
      });
  } else if (category === 'ancient_souls') {
    livePlayers
      .slice()
      .sort((a, b) => a.createdAt - b.createdAt)
      .slice(0, 3)
      .forEach((c, i) => {
        season4.push({
          id: `live_anc_${c.userId}`,
          category,
          season: 4,
          name: c.name,
          title_en: titleOf(c, 'en'),
          title_fa: titleOf(c, 'fa'),
          race: c.race,
          guild: gName(c.guildId),
          rank: i + 1,
          statLabel_en: 'Elder Lineage',
          statLabel_fa: 'اصالت کهن',
          statValue: `Lv. ${c.level}`,
          achievedAt: new Date(c.createdAt).toISOString().slice(0, 10),
          userId: c.userId,
        });
      });
  }

  const archived = ARCHIVED_HALL_RECORDS.filter((r) => r.category === category);
  const combined = [...season4, ...archived];
  const filtered = seasonFilter === 'all' ? combined : combined.filter((r) => r.season === seasonFilter);

  return {
    category,
    categories: HALL_CATEGORIES,
    records: filtered,
    eligibility: {
      en: 'Eligibility: Level 20+, 1,300+ PvP Rating, or 80+ Blade Bond for Season IV live shrine placement. Seasons I–III remain permanently archived.',
      fa: 'شرایط ورود: سطح ۲۰+، رتبه‌ی دوئل ۱۳۰۰+ یا پیوند تیغه‌ی ۸۰+ برای ثبت در فصل چهارم. آرشیو فصل‌های ۱ تا ۳ برای همیشه محفوظ است.',
    },
  };
}

export function getPlayerInspection(targetUserId: string, lang: 'en' | 'fa') {
  const ch = characters.get(targetUserId);
  if (!ch) return null;
  const r = RACES[ch.race];
  const eq = effectiveEquipmentBonuses(ch);
  const g = ch.guildId ? guilds.get(ch.guildId) : null;
  const w = ALL_WEAPONS[ch.weaponId] || STARTER_WEAPONS[ch.race];
  const gacha = getGacha(ch.userId);
  return {
    userId: ch.userId,
    name: ch.name,
    race: ch.race,
    raceName: lang === 'fa' ? r.name_fa : r.name_en,
    title: titleOf(ch, lang),
    level: ch.level,
    power: powerOf(ch),
    rating: ch.rating,
    rank: rankLabel(ch.rating, lang),
    hp: maxHp(ch.level, softStat(ch.stats.hakuda + (eq.stats.hakuda || 0)), r.mods.hp || 1.0),
    reiatsu: maxReiatsu(ch.level, softStat(ch.stats.reiatsu + (eq.stats.reiatsu || 0))),
    stats: ch.stats,
    weapon: { ...w, plus: ch.weaponPlus },
    zanpakutoName: lang === 'fa' ? ch.zanpakutoName_fa : ch.zanpakutoName_en,
    shikaiUnlocked: ch.shikaiUnlocked,
    bankaiUnlocked: ch.bankaiUnlocked,
    bond: ch.bond,
    evo: ch.evo,
    guild: g ? { id: g.id, name: g.name, tag: g.tag } : null,
    activeFrame: ch.activeFrame,
    wins: ch.wins,
    losses: ch.losses,
    pvpW: ch.pvpW,
    pvpL: ch.pvpL,
    towerBestFloor: ch.towerBestFloor,
    bossHits: ch.bossHits,
    achievements: computeAchievements(ch).filter((a) => a.unlocked),
    party: ch.party.map((cid) => ({ char: CHAR_BY_ID[cid], copies: gacha.chars[cid] || 1 })).filter((p) => p.char),
    location: LOCATIONS[ch.location] || LOCATIONS.soul_society,
  };
}

export function getRanking() {
  return getLeaderboard({ category: 'overall', page: 1, limit: 15 }).entries;
}

export function formatCharacterCard(ch: CharacterDoc, lang: 'en' | 'fa'): string {
  const r = RACES[ch.race];
  const enNow = energyNow(ch);
  const hp = maxHp(ch.level, softStat(ch.stats.hakuda), r.mods.hp || 1.0);
  const re = maxReiatsu(ch.level, softStat(ch.stats.reiatsu));
  const loc = LOCATIONS[ch.location] || LOCATIONS.soul_society;
  const statLines = STATS.map((k) => `${STAT_ICON[k]} ${k}: ${ch.stats[k]}`).join(' | ');
  if (lang === 'fa') {
    return [
      `👤 ${ch.name} | ${r.name_fa} — ${titleOf(ch, 'fa')}`,
      `⭐ سطح ${ch.level} (${ch.xp}/${xpToNext(ch.level)} XP) | 💪 قدرت ${powerOf(ch)}`,
      `❤️ جان ${hp} | 🔮 ریاتسو ${re} | ⚡ انرژی ${enNow.en}/${enNow.max}`,
      `📍 ${loc.fa} | 🪙 ${ch.coins} | 🎯 امتیاز ${ch.points}`,
      statLines,
    ].join('\n');
  }
  return [
    `👤 ${ch.name} | ${r.name_en} — ${titleOf(ch, 'en')}`,
    `⭐ Lv ${ch.level} (${ch.xp}/${xpToNext(ch.level)} XP) | 💪 Power ${powerOf(ch)}`,
    `❤️ HP ${hp} | 🔮 Reiatsu ${re} | ⚡ Energy ${enNow.en}/${enNow.max}`,
    `📍 ${loc.en} | 🪙 ${ch.coins} | 🎯 Points ${ch.points}`,
    statLines,
  ].join('\n');
}
