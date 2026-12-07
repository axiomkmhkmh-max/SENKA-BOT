export interface EnvSettings {
  port: number;
  environment: string;
  logLevel: string;
  botToken: string;
  mongodbUri: string;
  databaseName: string;
  ownerId: number;
  hmacSecret: string;
  dropPending: boolean;
  notifyUpdates: boolean;
  logChannel: string;
  joinGate: boolean;
  joinChannel: string;
  joinChannelUrl: string;
  joinGroupId: number;
  joinGroupUrl: string;
  cfAccountId: string;
  cfApiToken: string;
  cfImageModel: string;
  aiImages: boolean;
  eventTimezone: string;
  premiumEmoji: boolean;
}

function envInt(name: string, fallback: number): number {
  const raw = process.env[name];
  if (!raw) return fallback;
  const parsed = Number.parseInt(raw.trim(), 10);
  return Number.isFinite(parsed) ? parsed : fallback;
}

export const envSettings: EnvSettings = {
  port: envInt('PORT', 3000),
  environment: (process.env.ENVIRONMENT || 'production').trim(),
  logLevel: (process.env.LOG_LEVEL || 'INFO').trim().toUpperCase(),
  botToken: (process.env.BOT_TOKEN || '').trim(),
  mongodbUri: (process.env.MONGODB_URI || '').trim(),
  databaseName: (process.env.DATABASE_NAME || 'senka').trim() || 'senka',
  ownerId: envInt('OWNER_ID', 0),
  hmacSecret: (process.env.HMAC_SECRET || '').trim(),
  dropPending: envInt('DROP_PENDING_UPDATES', 0) === 1,
  notifyUpdates: envInt('NOTIFY_UPDATES', 1) === 1,
  logChannel: (process.env.LOG_CHANNEL || '@senkalog').trim(),
  joinGate: envInt('JOIN_GATE', 1) === 1,
  joinChannel: (process.env.JOIN_CHANNEL || '@SenkaChannel').trim(),
  joinChannelUrl: (process.env.JOIN_CHANNEL_URL || 'https://t.me/SenkaChannel').trim(),
  joinGroupId: envInt('JOIN_GROUP_ID', 0),
  joinGroupUrl: (process.env.JOIN_GROUP_URL || 'https://t.me/+4rDKHnpMhcFhYTY8').trim(),
  cfAccountId: (process.env.CF_ACCOUNT_ID || '').trim(),
  cfApiToken: (process.env.CF_API_TOKEN || '').trim(),
  cfImageModel: (process.env.CF_IMAGE_MODEL || '@cf/black-forest-labs/flux-1-schnell').trim(),
  aiImages: envInt('AI_IMAGES', 1) === 1,
  eventTimezone: (process.env.EVENT_TIMEZONE || 'UTC').trim() || 'UTC',
  premiumEmoji: (process.env.PREMIUM_EMOJI || '1').trim().toLowerCase() !== '0',
};

export const BAG_START = 100;
export const BAG_STEP = 20;
export const BAG_MAX = 300;
export const BAG_PER_LEVEL = 1;

export type GameSettingValue = number | boolean;

export const GAME_DEFAULTS: Record<string, GameSettingValue> = {
  butterfly_on: 1,
  butterfly_cooldown: 1800,
  herald_window: 600,
  maintenance: false,
  fj_open: 0,
  xp_rate: 1.0,
  coin_rate: 1.0,
  drop_rate: 1.0,
  pve_drop_chance: 0.45,
  battle_xp_boost: 3.0,
  dungeon_xp_boost: 1.5,
  xp_curve_k: 1.6,
  newbie_xp_level: 40,
  newbie_xp_mult: 1.5,
  level_max: 2000,
  pts_max_level: 1000,
  stat_max: 450,
  pts_per_level: 2,
  pts_every5: 1,
  levelup_coin_base: 150,
  levelup_coin_per_level: 12,
  levelup_milestone_every: 10,
  levelup_milestone_mult: 6,
  energy_max: 100,
  explore_cost: 10,
  energy_regen_seconds: 300,
  start_coins: 500,
  travel_cooldown: 60,
  gacha_cost: 1500,
  gacha_pity_rare: 10,
  gacha_pity_legendary: 50,
  gacha_pity_mythic: 150,
  boss_min_minutes: 45,
  boss_max_minutes: 60,
  boss_duration_minutes: 20,
  boss_min_level: 1,
  boss_hit_cooldown: 10,
  boss_dmg_mult: 6.0,
  boss_hp_mult: 4.0,
  world_threat_drift_hour: 0.8,
  world_threat_win: 0.12,
  world_threat_boss_kill: 8.0,
  world_stab_hunt: 0.08,
  world_reishi_hunt: 0.25,
};
