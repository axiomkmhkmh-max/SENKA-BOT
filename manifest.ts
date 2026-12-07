import soulSocietyHero from './hero_soul_society_1796622413726.jpg';
import huecoMundoRealm from './realm_hueco_mundo_1796622412860.jpg';
import humanWorldRealm from './realm_human_world_1796622413981.jpg';
import hallOfFameTemple from './hall_of_fame_1796622413885.jpg';
import worldBossArena from './world_boss_arena_1796622414420.jpg';
import zanpakutoShrine from './zanpakuto_shrine_1796622414241.jpg';

export type AssetSectionKey =
  | 'dashboard'
  | 'profile'
  | 'soul_society'
  | 'hueco_mundo'
  | 'human_world'
  | 'zanpakuto'
  | 'shikai'
  | 'bankai'
  | 'resurrection'
  | 'kido'
  | 'reiatsu'
  | 'battle'
  | 'dungeon'
  | 'world_boss'
  | 'expedition'
  | 'dimensional_rift'
  | 'guild_hq'
  | 'guild_territory'
  | 'hall_of_fame'
  | 'leaderboards'
  | 'inventory'
  | 'legendary_weapons'
  | 'achievements'
  | 'events'
  | 'shop'
  | 'inspection';

export interface SectionAssetSpec {
  key: AssetSectionKey;
  image?: string;
  accentHex: string;
  sigil: 'katana' | 'crescent' | 'gate' | 'flame' | 'crest' | 'shrine' | 'eye' | 'seal';
  promptSpec: string;
}

export const ART_IMAGES = {
  soulSocietyHero,
  huecoMundoRealm,
  humanWorldRealm,
  hallOfFameTemple,
  worldBossArena,
  zanpakutoShrine,
} as const;

export const ASSET_MANIFEST: Record<AssetSectionKey, SectionAssetSpec> = {
  dashboard: {
    key: 'dashboard',
    image: ART_IMAGES.soulSocietyHero,
    accentHex: '#9e1c24',
    sigil: 'gate',
    promptSpec: 'Atmospheric Bleach-inspired Seireitei stone ramparts at night with crimson spiritual slash.',
  },
  profile: {
    key: 'profile',
    image: ART_IMAGES.zanpakutoShrine,
    accentHex: '#a8b0bd',
    sigil: 'crest',
    promptSpec: 'Minimalist obsidian Soul Reaper emblem etched in silver with subtle crimson spirit threads.',
  },
  soul_society: {
    key: 'soul_society',
    image: ART_IMAGES.soulSocietyHero,
    accentHex: '#a8b0bd',
    sigil: 'gate',
    promptSpec: 'Monumental whitewashed Seireitei courtyards under dark ink sky and mist.',
  },
  hueco_mundo: {
    key: 'hueco_mundo',
    image: ART_IMAGES.huecoMundoRealm,
    accentHex: '#eceae4',
    sigil: 'crescent',
    promptSpec: 'Endless pale quartz dunes beneath a sharp silver crescent moon and distant Las Noches dome.',
  },
  human_world: {
    key: 'human_world',
    image: ART_IMAGES.humanWorldRealm,
    accentHex: '#c82832',
    sigil: 'eye',
    promptSpec: 'Rain-slicked Japanese cityscape at night fractured by a crimson spirit rift.',
  },
  zanpakuto: {
    key: 'zanpakuto',
    image: ART_IMAGES.zanpakutoShrine,
    accentHex: '#c82832',
    sigil: 'katana',
    promptSpec: 'Masterwork dark obsidian katana resting on weathered temple stone surrounded by embers.',
  },
  shikai: {
    key: 'shikai',
    image: ART_IMAGES.zanpakutoShrine,
    accentHex: '#c82832',
    sigil: 'katana',
    promptSpec: 'Unsealed Shikai blade releasing silver spirit pressure shockwaves.',
  },
  bankai: {
    key: 'bankai',
    image: ART_IMAGES.worldBossArena,
    accentHex: '#9e1c24',
    sigil: 'flame',
    promptSpec: 'Monolithic crimson and black Bankai release vortex over obsidian flagstones.',
  },
  resurrection: {
    key: 'resurrection',
    image: ART_IMAGES.huecoMundoRealm,
    accentHex: '#eceae4',
    sigil: 'crescent',
    promptSpec: 'Arrancar Resurrección bone-white armored silhouette erupting in obsidian shadow.',
  },
  kido: {
    key: 'kido',
    accentHex: '#a8b0bd',
    sigil: 'seal',
    promptSpec: 'Geometric silver and crimson Hadō incantation ring floating over dark slate.',
  },
  reiatsu: {
    key: 'reiatsu',
    accentHex: '#9e1c24',
    sigil: 'flame',
    promptSpec: 'Dense crimson-silver spiritual pressure aura rippling outward in clean ink strokes.',
  },
  battle: {
    key: 'battle',
    image: ART_IMAGES.worldBossArena,
    accentHex: '#9e1c24',
    sigil: 'katana',
    promptSpec: 'High-contrast battle arena with fractured stone pillars and red atmospheric haze.',
  },
  dungeon: {
    key: 'dungeon',
    image: ART_IMAGES.huecoMundoRealm,
    accentHex: '#a8b0bd',
    sigil: 'gate',
    promptSpec: 'Subterranean Las Noches corridor lit by stark silver spirit lanterns.',
  },
  world_boss: {
    key: 'world_boss',
    image: ART_IMAGES.worldBossArena,
    accentHex: '#c82832',
    sigil: 'flame',
    promptSpec: 'Towering silhouette framed against shattered moonlit clouds in a volcanic arena.',
  },
  expedition: {
    key: 'expedition',
    image: ART_IMAGES.soulSocietyHero,
    accentHex: '#a8b0bd',
    sigil: 'gate',
    promptSpec: 'Rukongai misty pass leading toward ancient Seireitei watchtowers.',
  },
  dimensional_rift: {
    key: 'dimensional_rift',
    image: ART_IMAGES.humanWorldRealm,
    accentHex: '#c82832',
    sigil: 'eye',
    promptSpec: 'Torn Garganta void opening cleanly between obsidian curtains.',
  },
  guild_hq: {
    key: 'guild_hq',
    image: ART_IMAGES.soulSocietyHero,
    accentHex: '#a8b0bd',
    sigil: 'crest',
    promptSpec: 'Court Guard Division barracks hall with lacquered dark wood and division banners.',
  },
  guild_territory: {
    key: 'guild_territory',
    image: ART_IMAGES.humanWorldRealm,
    accentHex: '#9e1c24',
    sigil: 'crest',
    promptSpec: 'Tactical realm territory sector markers across Seireitei and Hueco Mundo.',
  },
  hall_of_fame: {
    key: 'hall_of_fame',
    image: ART_IMAGES.hallOfFameTemple,
    accentHex: '#eceae4',
    sigil: 'shrine',
    promptSpec: 'Monumental dark stone Soul Society Hall of Fame shrine with carved obsidian monoliths.',
  },
  leaderboards: {
    key: 'leaderboards',
    image: ART_IMAGES.hallOfFameTemple,
    accentHex: '#a8b0bd',
    sigil: 'shrine',
    promptSpec: 'Three-tier obsidian podium etched with silver division numerals.',
  },
  inventory: {
    key: 'inventory',
    accentHex: '#a8b0bd',
    sigil: 'crest',
    promptSpec: 'Lacquer armory chest holding sealed talismans, spirit shards, and armor.',
  },
  legendary_weapons: {
    key: 'legendary_weapons',
    image: ART_IMAGES.zanpakutoShrine,
    accentHex: '#c82832',
    sigil: 'katana',
    promptSpec: 'Sacred forged Zanpakutō resting upon red lacquer blade stand.',
  },
  achievements: {
    key: 'achievements',
    accentHex: '#eceae4',
    sigil: 'crest',
    promptSpec: 'Engraved silver and crimson Gotei honor seals.',
  },
  events: {
    key: 'events',
    image: ART_IMAGES.humanWorldRealm,
    accentHex: '#c82832',
    sigil: 'eye',
    promptSpec: 'Night invasion skyline alert with crimson spirit flares.',
  },
  shop: {
    key: 'shop',
    accentHex: '#a8b0bd',
    sigil: 'seal',
    promptSpec: 'Urahara Shop wooden counter with sealed spirit tonics and brass scales.',
  },
  inspection: {
    key: 'inspection',
    image: ART_IMAGES.zanpakutoShrine,
    accentHex: '#a8b0bd',
    sigil: 'crest',
    promptSpec: 'Formal Gotei 13 intelligence dossier with spiritual pressure seal.',
  },
};
