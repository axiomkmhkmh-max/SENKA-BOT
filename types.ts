import type {
  AchievementDef,
  BountyDef,
  GachaChar,
  HallOfFameCategory,
  HallRecord,
  ItemDef,
  Lang,
  LocationDef,
  QuestDef,
  RaceDef,
  RaceKey,
  Rarity,
  StatKey,
  WeaponDef,
  WorldEventDef,
  WorldRealm,
} from './data.js';
import type { BattleState } from './engine.js';

export type NavTab =
  | 'dashboard'
  | 'world'
  | 'battle'
  | 'character'
  | 'arsenal'
  | 'guild'
  | 'events'
  | 'hall'
  | 'leaderboard'
  | 'studio';

export interface ClientUser {
  userId: string;
  tgId: number | null;
  username: string;
  firstName: string;
  lang: Lang;
  createdAt: number;
  lastSeen: number;
}

export interface ClientCharacter {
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
  studioBio?: string;
  studioAvatar?: string;
  studioFrame?: string;
  studioSkin?: string;
  studioBlade?: string;
  studioGuard?: string;
  studioWrap?: string;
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

export interface GuildSummary {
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

export interface ClientDerived {
  title: string;
  raceName: string;
  hp: number;
  reiatsu: number;
  defense: number;
  power: number;
  rank: string;
  xpNeed: number;
  energy: { en: number; max: number; nextSec: number };
  partyBonuses: { dmg: number; def: number; kido: number; xp: number };
  weapon: WeaponDef;
  location: LocationDef;
  guild: GuildSummary | null;
  achievements: Array<AchievementDef & { current: number; unlocked: boolean }>;
  equipBonuses: { def: number; stats: Partial<Record<StatKey, number>> };
  nextEvoLevel: number | null;
  nextEvoCost: number | null;
}

export interface ClientState {
  user: ClientUser;
  character: ClientCharacter | null;
  derived: ClientDerived | null;
  inventory: Record<string, number>;
  gacha: {
    userId: string;
    pulls: number;
    pityRare: number;
    pityLegend: number;
    pityMythic: number;
    chars: Record<string, number>;
  };
  activeBattle: BattleState | null;
  quests: Array<QuestDef & { progress: number; claimed: boolean }>;
  bounties: Array<BountyDef & { claimedToday: boolean }>;
  events: Array<WorldEventDef & { claimed: boolean }>;
  guilds: GuildSummary[];
  marketListings: MarketListing[];
  activity: ActivityEntry[];
  daily: { day: string; streak: number } | null;
  world: {
    threat: number;
    stability: number;
    reishi: number;
    season: number;
    activeBoss: {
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
      hits: number;
      active: boolean;
      contributors: Record<string, { name: string; damage: number }>;
    };
  };
  ranking: Array<{
    id: string;
    userId: string;
    name: string;
    race: RaceKey;
    level: number;
    rating: number;
    power: number;
    wins: number;
    score: number;
    rank: number;
    guildName: string;
  }>;
  rivals: Array<{
    userId: string;
    name: string;
    race: RaceKey;
    level: number;
    rating: number;
    power: number;
  }>;
  settings: Record<string, number | boolean>;
  catalog: {
    realms: Array<{
      id: WorldRealm;
      name_en: string;
      name_fa: string;
      subtitle_en: string;
      subtitle_fa: string;
      desc_en: string;
      desc_fa: string;
    }>;
    races: RaceDef[];
    locations: LocationDef[];
    items: Record<string, ItemDef>;
    weapons: Record<string, WeaponDef>;
    shopWeapons: WeaponDef[];
    chars: GachaChar[];
    charById: Record<string, GachaChar>;
    charsCount: number;
    gachaRates: Record<Rarity, number>;
    hadoSpells: Array<{ num: number; en: string; fa: string; mult: number; pierce: number; burn?: boolean; stun?: number }>;
    bakudoSpells: Array<{ num: number; en: string; fa: string; shield: number; bind: number }>;
    sigLabels: Record<string, { fa: string; en: string }>;
    releaseNames: Record<RaceKey, { fa: string; en: string }>;
    raceSig: Record<RaceKey, string>;
    statIcons: Record<StatKey, string>;
    statLabels: Record<StatKey, { en: string; fa: string }>;
    statsList: StatKey[];
    levelGates: number[];
    hallCategories: Array<{ id: HallOfFameCategory; label_en: string; label_fa: string }>;
    gaugeFull: number;
  };
}

export interface HallResponse {
  ok: boolean;
  category: HallOfFameCategory;
  categories: Array<{ id: HallOfFameCategory; label_en: string; label_fa: string }>;
  records: HallRecord[];
  eligibility: { en: string; fa: string };
}

export interface LeaderboardResponse {
  ok: boolean;
  category: string;
  total: number;
  page: number;
  totalPages: number;
  entries: Array<{
    id: string;
    userId: string;
    name: string;
    tag?: string;
    race: RaceKey;
    level: number;
    rating: number;
    power: number;
    wins: number;
    score: number;
    rank: number;
    guildName: string;
  }>;
  podium: Array<{
    id: string;
    userId: string;
    name: string;
    race: RaceKey;
    level: number;
    rating: number;
    power: number;
    score: number;
    rank: number;
  }>;
  me: { rank: number; score: number; nextGap: number; nextName: string | null } | null;
}

export interface InspectedProfile {
  userId: string;
  name: string;
  race: RaceKey;
  raceName: string;
  title: string;
  level: number;
  power: number;
  rating: number;
  rank: string;
  hp: number;
  reiatsu: number;
  stats: Record<StatKey, number>;
  weapon: WeaponDef & { plus: number };
  zanpakutoName: string;
  shikaiUnlocked: boolean;
  bankaiUnlocked: boolean;
  bond: number;
  evo: number;
  guild: { id: string; name: string; tag: string } | null;
  activeFrame: string;
  wins: number;
  losses: number;
  pvpW: number;
  pvpL: number;
  towerBestFloor: number;
  bossHits: number;
  achievements: Array<AchievementDef & { current: number; unlocked: boolean }>;
  party: Array<{ char: GachaChar; copies: number }>;
  location: LocationDef;
}
