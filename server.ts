import express, { NextFunction, Request, Response } from 'express';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  AuthenticatedRequest,
  rateLimit,
  requireAuth,
  signSessionToken,
  verifyTelegramInitData,
} from './auth.js';
import { envSettings, GAME_DEFAULTS } from './config.js';
import {
  ALL_WEAPONS,
  BAKUDO_SPELLS,
  BOUNTIES,
  CHAR_BY_ID,
  CHARS,
  EXTRA_WEAPONS,
  GACHA_RATES,
  HADO_SPELLS,
  HALL_CATEGORIES,
  HallOfFameCategory,
  ITEMS,
  LEVEL_GATES,
  LOCATIONS,
  QUESTS,
  RACES,
  RACE_SIG,
  REALMS,
  RELEASE_NAME,
  SIG_LABEL,
  STARTER_WEAPONS,
  STAT_ICON,
  STAT_LABEL,
  STATS,
  RaceKey,
  StatKey,
  WorldRealm,
} from './data.js';
import { GAUGE_CONFIG, PlayerAction, softStat, stepBattle } from './engine.js';
import { resolveIntent } from './intents.js';
import {
  LeaderboardCategory,
  addCoins,
  addXp,
  advanceEvolution,
  battles,
  bountyClaims,
  bumpQuest,
  buyMarketListing,
  buyShopItem,
  characters,
  claimBounty,
  claimDaily,
  claimEventReward,
  computeAchievements,
  createGuild,
  dailyClaims,
  depositGuild,
  effectiveEquipmentBonuses,
  energyNow,
  equipOrUseInventory,
  eventClaims,
  formatCharacterCard,
  gameSettings,
  getGacha,
  getHallOfFame,
  getInv,
  getLeaderboard,
  getOrCreateUser,
  getPlayerActivity,
  getPlayerInspection,
  getRanking,
  guilds,
  hitWorldBoss,
  invAdd,
  invRemove,
  joinGuild,
  learnKidoSpell,
  leaveGuild,
  listMarketItem,
  logActivity,
  marketListings,
  maxHp,
  maxReiatsu,
  partyBonuses,
  powerOf,
  questProgress,
  rankLabel,
  registerCharacter,
  settleBattleLoss,
  settleBattleWin,
  spendEnergy,
  startPveBattle,
  summonGacha,
  titleOf,
  togglePartyCompanion,
  trainZanpakuto,
  upgradeStat,
  worldEvents,
  worldState,
  xpToNext,
} from './store.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
app.use(express.json({ limit: '1mb' }));
app.use(express.urlencoded({ extended: true }));

function buildClientPayload(userId: string) {
  const user = getOrCreateUser(userId);
  const ch = characters.get(userId) || null;
  const inv = getInv(userId);
  const gacha = getGacha(userId);
  const activeBattle =
    Array.from(battles.values()).find((b) => b.userId === userId && b.status === 'active') || null;
  const questsMap = questProgress.get(userId) || {};
  const daily = dailyClaims.get(userId) || null;
  const bClaims = bountyClaims.get(userId) || {};
  const today = new Date().toISOString().slice(0, 10);
  const claimedEvents = eventClaims.get(userId) || new Set<string>();

  let derived = null;
  if (ch) {
    const r = RACES[ch.race];
    const eq = effectiveEquipmentBonuses(ch);
    const en = energyNow(ch);
    const myGuild = ch.guildId ? guilds.get(ch.guildId) || null : null;
    derived = {
      title: titleOf(ch, user.lang),
      raceName: user.lang === 'fa' ? r.name_fa : r.name_en,
      hp: maxHp(ch.level, softStat(ch.stats.hakuda + (eq.stats.hakuda || 0)), r.mods.hp || 1.0),
      reiatsu: maxReiatsu(ch.level, softStat(ch.stats.reiatsu + (eq.stats.reiatsu || 0))),
      defense: Math.round(4 + ch.level * 1.2 + eq.def),
      power: powerOf(ch),
      rank: rankLabel(ch.rating, user.lang),
      xpNeed: xpToNext(ch.level),
      energy: en,
      partyBonuses: partyBonuses(ch),
      weapon: ALL_WEAPONS[ch.weaponId] || STARTER_WEAPONS[ch.race],
      location: LOCATIONS[ch.location] || LOCATIONS.soul_society,
      guild: myGuild,
      achievements: computeAchievements(ch),
      equipBonuses: eq,
      nextEvoLevel: ch.evo + 1 < LEVEL_GATES.length ? LEVEL_GATES[ch.evo + 1] : null,
      nextEvoCost: ch.evo + 1 < LEVEL_GATES.length ? (ch.evo + 1) * 800 : null,
    };
  }

  return {
    user,
    character: ch,
    derived,
    inventory: inv,
    gacha,
    activeBattle,
    quests: QUESTS.map((q) => ({
      ...q,
      progress: questsMap[q.id]?.progress || 0,
      claimed: Boolean(questsMap[q.id]?.claimed),
    })),
    bounties: BOUNTIES.map((b) => ({
      ...b,
      claimedToday: bClaims[b.id] === today,
    })),
    events: worldEvents.map((e) => ({
      ...e,
      claimed: claimedEvents.has(e.id),
    })),
    guilds: Array.from(guilds.values()).sort((a, b) => b.warPoints - a.warPoints),
    marketListings: Array.from(marketListings.values()),
    activity: getPlayerActivity(userId),
    daily,
    world: worldState,
    ranking: getRanking(),
    rivals: Array.from(characters.values())
      .filter((c) => c.userId !== userId)
      .slice(0, 12)
      .map((c) => ({
        userId: c.userId,
        name: c.name,
        race: c.race,
        level: c.level,
        rating: c.rating,
        power: powerOf(c),
      })),
    settings: gameSettings,
    catalog: {
      realms: Object.values(REALMS),
      races: Object.values(RACES),
      locations: Object.values(LOCATIONS),
      items: ITEMS,
      weapons: ALL_WEAPONS,
      shopWeapons: EXTRA_WEAPONS,
      chars: CHARS,
      charById: CHAR_BY_ID,
      charsCount: CHARS.length,
      gachaRates: GACHA_RATES,
      hadoSpells: HADO_SPELLS,
      bakudoSpells: BAKUDO_SPELLS,
      sigLabels: SIG_LABEL,
      releaseNames: RELEASE_NAME,
      raceSig: RACE_SIG,
      statIcons: STAT_ICON,
      statLabels: STAT_LABEL,
      statsList: STATS,
      levelGates: LEVEL_GATES,
      hallCategories: HALL_CATEGORIES,
      gaugeFull: GAUGE_CONFIG.full,
    },
  };
}

// ---- Health endpoints ----
app.get('/health', (_req: Request, res: Response) => {
  res.json({ ok: true, db: false, mode: 'in-memory', engine: 'senka-node', telegramConfigured: Boolean(envSettings.botToken) });
});

app.get('/api/health', (_req: Request, res: Response) => {
  res.json({ ok: true, db: false, mode: 'in-memory', engine: 'senka-node', telegramConfigured: Boolean(envSettings.botToken) });
});

// ---- Telegram Mini App Authentication ----
app.post('/api/auth/telegram', rateLimit(30, 60_000), (req: Request, res: Response) => {
  const initData = String(req.body?.initData || '');
  if (!envSettings.botToken) {
    res.status(503).json({
      ok: false,
      error: 'Telegram BOT_TOKEN is not configured on the server. Use preview session outside Telegram.',
    });
    return;
  }
  const verified = verifyTelegramInitData(initData, envSettings.botToken);
  if (!verified.ok) {
    res.status(401).json({ ok: false, error: verified.error });
    return;
  }
  const tgUser = verified.user;
  const userId = `tg_${tgUser.id}`;
  const lang = tgUser.language_code?.startsWith('fa') ? 'fa' : 'en';
  const u = getOrCreateUser(userId, {
    tgId: tgUser.id,
    username: tgUser.username || `soul_${tgUser.id}`,
    firstName: tgUser.first_name || 'Soul',
    lang,
  });
  const token = signSessionToken({
    userId: u.userId,
    tgId: tgUser.id,
    username: u.username,
    firstName: u.firstName,
    mode: 'telegram',
  });
  res.json({
    ok: true,
    token,
    mode: 'telegram',
    state: buildClientPayload(u.userId),
  });
});

// Preview mode session ONLY allowed when BOT_TOKEN is not set (container preview)
app.post('/api/auth/session', rateLimit(30, 60_000), (req: Request, res: Response) => {
  if (envSettings.botToken) {
    res.status(403).json({
      ok: false,
      error: 'Preview session disabled in production Telegram mode. Authenticate via Telegram initData.',
    });
    return;
  }
  const reqLang = req.body?.lang === 'fa' ? 'fa' : 'en';
  const userId = 'demo_player';
  const u = getOrCreateUser(userId, { username: 'kurosaki_sub', firstName: 'Ichigo', lang: reqLang });
  const token = signSessionToken({
    userId: u.userId,
    tgId: null,
    username: u.username,
    firstName: u.firstName,
    mode: 'preview',
  });
  res.json({
    ok: true,
    token,
    mode: 'preview',
    state: buildClientPayload(userId),
  });
});

// ---- Protected Game State & Player APIs ----
app.get('/api/state', requireAuth, rateLimit(120, 60_000), (req: AuthenticatedRequest, res: Response) => {
  res.json({ ok: true, mode: req.auth!.mode, state: buildClientPayload(req.auth!.userId) });
});

app.post('/api/player/lang', requireAuth, rateLimit(30, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const user = getOrCreateUser(req.auth!.userId);
  user.lang = req.body?.lang === 'fa' ? 'fa' : 'en';
  res.json({ ok: true, state: buildClientPayload(user.userId) });
});

app.post('/api/player/register', requireAuth, rateLimit(15, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  getOrCreateUser(userId);
  const name = String(req.body?.name || '');
  const race = String(req.body?.race || 'shinigami') as RaceKey;
  const gender = (req.body?.gender || 'unspec') as 'male' | 'female' | 'unspec';
  const result = registerCharacter(userId, name, race, gender);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, state: buildClientPayload(userId) });
});

app.post('/api/player/upgrade', requireAuth, rateLimit(60, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const ch = characters.get(userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const stat = String(req.body?.stat || '') as StatKey;
  const amount = Number(req.body?.amount || 1);
  if (!upgradeStat(ch, stat, amount)) {
    res.status(400).json({ ok: false, error: 'Unable to upgrade stat (no points or cap reached).' });
    return;
  }
  res.json({ ok: true, state: buildClientPayload(userId) });
});

app.post('/api/player/travel', requireAuth, rateLimit(40, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const ch = characters.get(userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const locId = String(req.body?.locationId || '');
  const loc = LOCATIONS[locId];
  if (!loc) {
    res.status(400).json({ ok: false, error: 'Unknown location.' });
    return;
  }
  if (ch.level < loc.level) {
    res.status(400).json({ ok: false, error: `Requires level ${loc.level}.` });
    return;
  }
  ch.location = loc.id;
  logActivity(userId, 'progression', `Traveled to ${loc.en}.`, `به ${loc.fa} سفر کرد.`);
  res.json({ ok: true, state: buildClientPayload(userId) });
});

app.post('/api/player/frame', requireAuth, rateLimit(30, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const ch = characters.get(userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const frameId = String(req.body?.frameId || 'default');
  if (frameId !== 'default') {
    const unlocked = computeAchievements(ch).some((a) => a.frameId === frameId && a.unlocked);
    if (!unlocked) {
      res.status(403).json({ ok: false, error: 'Profile frame is still locked.' });
      return;
    }
  }
  ch.activeFrame = frameId;
  res.json({ ok: true, state: buildClientPayload(userId) });
});

app.post('/api/player/studio', requireAuth, rateLimit(20, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const ch = characters.get(userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const body = req.body || {};
  const displayName = String(body.displayName || '').trim();
  const bio = String(body.bio || '').trim().slice(0, 120);
  const avatarUrl = String(body.avatarUrl || '').trim();
  const frames = ['Obsidian', 'Palladium', 'Moss Jade', 'Champagne'];
  const palettes = ['palladium', 'moss', 'champagne', 'slate', 'ivory', 'graphite'];
  const guards = ['Crescent', 'Six-point', 'Hollow ring', 'Minimal'];
  const wraps = ['Black silk', 'Ash linen', 'Ivory braid', 'Moss cord'];
  if (displayName.length < 3 || displayName.length > 20 || !/^[\p{L}\p{N} _-]+$/u.test(displayName)) {
    res.status(400).json({ ok: false, error: 'Display name must be 3–20 valid characters.' });
    return;
  }
  if (avatarUrl && (!/^https:\/\//i.test(avatarUrl) || avatarUrl.length > 500)) {
    res.status(400).json({ ok: false, error: 'Avatar must be a valid HTTPS image URL.' });
    return;
  }
  if (!frames.includes(body.frame) || !palettes.includes(body.skin) || !palettes.includes(body.blade) || !guards.includes(body.guard) || !wraps.includes(body.wrap)) {
    res.status(400).json({ ok: false, error: 'Invalid studio component.' });
    return;
  }
  ch.name = displayName;
  ch.studioBio = bio;
  ch.studioAvatar = avatarUrl;
  ch.studioFrame = String(body.frame);
  ch.studioSkin = String(body.skin);
  ch.studioBlade = String(body.blade);
  ch.studioGuard = String(body.guard);
  ch.studioWrap = String(body.wrap);
  res.json({ ok: true, message: 'Studio design saved.', state: buildClientPayload(userId) });
});

app.get('/api/player/inspect/:targetId', requireAuth, rateLimit(60, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const viewer = getOrCreateUser(req.auth!.userId);
  const rawTargetId = Array.isArray(req.params.targetId) ? req.params.targetId[0] : req.params.targetId;
  const target = getPlayerInspection(String(rawTargetId || ''), viewer.lang);
  if (!target) {
    res.status(404).json({ ok: false, error: 'Player not found.' });
    return;
  }
  res.json({ ok: true, profile: target });
});

app.get('/api/player/search', requireAuth, rateLimit(60, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const q = String(req.query.q || '').trim().toLowerCase();
  const list = Array.from(characters.values())
    .filter((c) => !q || c.name.toLowerCase().includes(q))
    .slice(0, 20)
    .map((c) => ({
      userId: c.userId,
      name: c.name,
      race: c.race,
      level: c.level,
      rating: c.rating,
      power: powerOf(c),
      guildName: c.guildId ? guilds.get(c.guildId)?.name || null : null,
    }));
  res.json({ ok: true, results: list });
});

// ---- Exploration & World ----
app.post('/api/explore', requireAuth, rateLimit(40, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const user = getOrCreateUser(userId);
  const ch = characters.get(userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Create a character first.' });
    return;
  }
  const cost = Number(gameSettings.explore_cost || 10);
  if (!spendEnergy(ch, cost)) {
    res.status(400).json({ ok: false, error: user.lang === 'fa' ? 'انرژی کافی نیست.' : 'Not enough energy.' });
    return;
  }
  ch.expeditions += 1;
  bumpQuest(userId, 'explore', 1);
  worldState.reishi = Math.min(100, Math.round((worldState.reishi + 0.3) * 10) / 10);

  const roll = Math.random();
  let message = '';
  let encounterStarted = false;
  if (roll < 0.45) {
    const battle = startPveBattle(ch, Math.random() < 0.2 ? 'elite' : 'wild');
    encounterStarted = true;
    message =
      user.lang === 'fa'
        ? `ردپای ریاتسو تو را به ${battle.b.name} رساند!`
        : `Reiatsu traces lead you straight into ${battle.b.name}!`;
  } else if (roll < 0.76) {
    const itemId = Math.random() < 0.5 ? 'pot_hp_small' : Math.random() < 0.7 ? 'mat_reishi' : 'mat_soul_steel';
    invAdd(userId, itemId, 1);
    const { gainedXp } = addXp(ch, 24 + ch.level * 6);
    const itemName = user.lang === 'fa' ? ITEMS[itemId].name_fa : ITEMS[itemId].name_en;
    message =
      user.lang === 'fa'
        ? `در کاوش ${itemName} پیدا کردی! (+${gainedXp} XP)`
        : `Discovered ${itemName} during expedition! (+${gainedXp} XP)`;
  } else {
    const { gainedXp } = addXp(ch, 30 + ch.level * 8);
    const gainedCoins = addCoins(ch, 45 + ch.level * 10);
    message =
      user.lang === 'fa'
        ? `روح گمشده‌ای را کونسو کردی: +${gainedXp} XP، +${gainedCoins} سکه`
        : `Performed Konsō on a wandering Plus: +${gainedXp} XP, +${gainedCoins} Coins`;
  }
  logActivity(userId, 'progression', message, message);
  res.json({ ok: true, message, encounterStarted, state: buildClientPayload(userId) });
});

// ---- Combat Engine Routes ----
app.post('/api/combat/start', requireAuth, rateLimit(40, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const ch = characters.get(userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Create a character first.' });
    return;
  }
  const existing = Array.from(battles.values()).find((b) => b.userId === userId && b.status === 'active');
  if (existing) {
    res.json({ ok: true, battle: existing, state: buildClientPayload(userId) });
    return;
  }
  const rawMode = String(req.body?.mode || (req.body?.elite ? 'elite' : 'wild'));
  const mode = (['wild', 'elite', 'tower', 'dungeon', 'duel'].includes(rawMode) ? rawMode : 'wild') as
    | 'wild'
    | 'elite'
    | 'tower'
    | 'dungeon'
    | 'duel';
  const opponentId = typeof req.body?.opponentId === 'string' ? req.body.opponentId : undefined;

  if (mode === 'dungeon' && !spendEnergy(ch, 15)) {
    res.status(400).json({ ok: false, error: 'Need 15 Energy to enter a Dungeon.' });
    return;
  }

  const battle = startPveBattle(ch, mode, opponentId);
  res.json({ ok: true, battle, state: buildClientPayload(userId) });
});

app.post('/api/combat/action', requireAuth, rateLimit(90, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const user = getOrCreateUser(userId);
  const ch = characters.get(userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const sid = String(req.body?.sid || '');
  const battle = battles.get(sid);
  if (!battle || battle.userId !== userId) {
    res.status(404).json({ ok: false, error: 'Battle not found.' });
    return;
  }
  if (battle.status !== 'active') {
    res.status(400).json({ ok: false, error: 'Battle already ended.' });
    return;
  }

  const actionType = String(req.body?.action || 'atk') as PlayerAction['type'];
  const spellNum = req.body?.num ? Number(req.body.num) : undefined;
  const inv = getInv(userId);
  const hasPotion = (inv.pot_hp_small || 0) > 0;
  const { usedPotion, status } = stepBattle(battle, { type: actionType, num: spellNum }, user.lang, hasPotion);
  if (usedPotion) {
    invRemove(userId, 'pot_hp_small', 1);
  }

  if (status === 'win') {
    settleBattleWin(ch, battle);
  } else if (status === 'lose') {
    settleBattleLoss(ch, battle);
  }

  res.json({ ok: true, battle, state: buildClientPayload(userId) });
});

app.post('/api/combat/flee', requireAuth, rateLimit(30, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const ch = characters.get(userId);
  const active = Array.from(battles.values()).find((b) => b.userId === userId && b.status === 'active');
  if (!active || !ch) {
    res.status(404).json({ ok: false, error: 'No active battle.' });
    return;
  }
  active.status = 'lose';
  active.log.push('Retreated from battle.');
  settleBattleLoss(ch, active);
  res.json({ ok: true, state: buildClientPayload(userId) });
});

// ---- Powers, Zanpakutō & Evolution ----
app.post('/api/powers/train', requireAuth, rateLimit(30, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const result = trainZanpakuto(ch);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, training: result, state: buildClientPayload(ch.userId) });
});

app.post('/api/powers/evolve', requireAuth, rateLimit(15, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const result = advanceEvolution(ch);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, evolution: result, state: buildClientPayload(ch.userId) });
});

app.post('/api/powers/learn-kido', requireAuth, rateLimit(20, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const kind = req.body?.kind === 'bak' ? 'bak' : 'had';
  const num = Number(req.body?.num || 0);
  const result = learnKidoSpell(ch, kind, num);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, state: buildClientPayload(ch.userId) });
});

// ---- Inventory, Equipment, Shop, Forge, Gacha, Market ----
app.post('/api/inventory/equip', requireAuth, rateLimit(40, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const kind = req.body?.kind === 'weapon' ? 'weapon' : 'item';
  const id = String(req.body?.id || '');
  const result = equipOrUseInventory(ch, kind, id);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, message: result.message, state: buildClientPayload(ch.userId) });
});

app.post('/api/shop/buy', requireAuth, rateLimit(30, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const kind = req.body?.kind === 'weapon' ? 'weapon' : 'item';
  const id = String(req.body?.id || '');
  const qty = Number(req.body?.qty || 1);
  const result = buyShopItem(ch, kind, id, qty);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, spent: result.spent, state: buildClientPayload(ch.userId) });
});

app.post('/api/forge', requireAuth, rateLimit(30, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const ch = characters.get(userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  if (ch.weaponPlus >= 10) {
    res.status(400).json({ ok: false, error: 'Blade is already at max forge (+10).' });
    return;
  }
  const cost = 200 + ch.weaponPlus * 180;
  if (ch.coins < cost) {
    res.status(400).json({ ok: false, error: `Need ${cost} coins to forge.` });
    return;
  }
  if (!invRemove(userId, 'mat_reishi', 1)) {
    res.status(400).json({ ok: false, error: 'Need 1 Reishi Shard in your bag.' });
    return;
  }
  ch.coins -= cost;
  const chance = Math.max(0.35, 0.9 - ch.weaponPlus * 0.06);
  const success = Math.random() < chance;
  if (success) {
    ch.weaponPlus += 1;
    logActivity(userId, 'forge', `Forged blade to +${ch.weaponPlus}.`, `تیغه به +${ch.weaponPlus} ارتقا یافت.`);
  }
  res.json({ ok: true, success, weaponPlus: ch.weaponPlus, state: buildClientPayload(userId) });
});

app.post('/api/gacha/summon', requireAuth, rateLimit(25, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Create a character first.' });
    return;
  }
  const count = req.body?.count === 10 ? 10 : 1;
  const result = summonGacha(ch, count);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, pulls: result.results, cost: result.cost, state: buildClientPayload(ch.userId) });
});

app.post('/api/party/toggle', requireAuth, rateLimit(40, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const result = togglePartyCompanion(ch, String(req.body?.charId || ''));
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, state: buildClientPayload(ch.userId) });
});

app.post('/api/market/list', requireAuth, rateLimit(20, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const result = listMarketItem(ch, String(req.body?.itemId || ''), Number(req.body?.price || 0));
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, listing: result.listing, state: buildClientPayload(ch.userId) });
});

app.post('/api/market/buy', requireAuth, rateLimit(20, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const result = buyMarketListing(ch, String(req.body?.listingId || ''));
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, itemName: result.itemName, state: buildClientPayload(ch.userId) });
});

// ---- Guilds ----
app.post('/api/guilds/create', requireAuth, rateLimit(10, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const realm = (['soul_society', 'hueco_mundo', 'human_world'].includes(String(req.body?.realm))
    ? String(req.body?.realm)
    : 'soul_society') as WorldRealm;
  const result = createGuild(ch, String(req.body?.name || ''), String(req.body?.tag || ''), realm);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, guild: result.guild, state: buildClientPayload(ch.userId) });
});

app.post('/api/guilds/join', requireAuth, rateLimit(20, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const result = joinGuild(ch, String(req.body?.guildId || ''));
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, state: buildClientPayload(ch.userId) });
});

app.post('/api/guilds/leave', requireAuth, rateLimit(20, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const result = leaveGuild(ch);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, state: buildClientPayload(ch.userId) });
});

app.post('/api/guilds/deposit', requireAuth, rateLimit(30, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const result = depositGuild(ch, Number(req.body?.amount || 0));
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, state: buildClientPayload(ch.userId) });
});

// ---- World Boss, Daily, Quests, Bounties, Events ----
app.post('/api/world/boss/hit', requireAuth, rateLimit(30, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Create a character first.' });
    return;
  }
  const result = hitWorldBoss(ch);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, hit: result, state: buildClientPayload(ch.userId) });
});

app.post('/api/daily', requireAuth, rateLimit(15, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Create a character first.' });
    return;
  }
  const result = claimDaily(ch);
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, dailyResult: result, state: buildClientPayload(ch.userId) });
});

app.post('/api/quests/claim', requireAuth, rateLimit(25, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const ch = characters.get(userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const qid = String(req.body?.questId || '');
  const q = QUESTS.find((item) => item.id === qid);
  if (!q) {
    res.status(404).json({ ok: false, error: 'Quest not found.' });
    return;
  }
  const map = questProgress.get(userId) || {};
  const rec = map[qid];
  if (!rec || rec.progress < q.count || rec.claimed) {
    res.status(400).json({ ok: false, error: 'Quest is not ready to claim.' });
    return;
  }
  rec.claimed = true;
  const { gainedXp } = addXp(ch, q.xp);
  const gainedCoins = addCoins(ch, q.coins);
  res.json({ ok: true, gainedXp, gainedCoins, state: buildClientPayload(userId) });
});

app.post('/api/bounties/claim', requireAuth, rateLimit(20, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const result = claimBounty(ch, String(req.body?.bountyId || ''));
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, reward: result, state: buildClientPayload(ch.userId) });
});

app.post('/api/events/claim', requireAuth, rateLimit(20, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const ch = characters.get(req.auth!.userId);
  if (!ch) {
    res.status(404).json({ ok: false, error: 'Character not found.' });
    return;
  }
  const result = claimEventReward(ch, String(req.body?.eventId || ''));
  if (!result.ok) {
    res.status(400).json({ ok: false, error: result.error });
    return;
  }
  res.json({ ok: true, reward: result, state: buildClientPayload(ch.userId) });
});

// ---- Hall of Fame & Leaderboards ----
app.get('/api/leaderboard', requireAuth, rateLimit(60, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const category = String(req.query.category || 'overall') as LeaderboardCategory;
  const race = typeof req.query.race === 'string' ? req.query.race : 'all';
  const search = typeof req.query.search === 'string' ? req.query.search : '';
  const page = Number(req.query.page || 1);
  const limit = Number(req.query.limit || 10);
  const data = getLeaderboard({
    category,
    race,
    search,
    page,
    limit,
    currentUserId: req.auth!.userId,
  });
  res.json({ ok: true, ...data });
});

app.get('/api/hall-of-fame', requireAuth, rateLimit(60, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const category = String(req.query.category || 'strongest') as HallOfFameCategory;
  const rawSeason = String(req.query.season || 'all');
  const seasonFilter: number | 'all' = rawSeason === 'all' ? 'all' : Number(rawSeason);
  const data = getHallOfFame(category, Number.isFinite(seasonFilter as number) ? seasonFilter : 'all');
  res.json({ ok: true, ...data });
});

// ---- Word Command Interface ----
app.post('/api/command', requireAuth, rateLimit(40, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const userId = req.auth!.userId;
  const user = getOrCreateUser(userId);
  const text = String(req.body?.text || '').trim();
  const intent = resolveIntent(text);
  if (!intent) {
    res.json({
      ok: false,
      intent: null,
      reply:
        user.lang === 'fa'
          ? 'دستور ناشناخته. بنویس: خانه، پروفایل، گشت، نبرد، احضار، باس، روزانه، راهنما'
          : 'Unknown command. Try: home, profile, explore, battle, summon, boss, daily, ranking, help',
    });
    return;
  }
  const ch = characters.get(userId);
  if (!ch) {
    res.json({
      ok: true,
      intent,
      reply:
        user.lang === 'fa'
          ? 'ابتدا کاراکتر خودت را در پنل ثبت‌نام بساز.'
          : 'Create your character in the registration panel first.',
      state: buildClientPayload(userId),
    });
    return;
  }

  let reply = '';
  if (intent === 'home' || intent === 'profile') {
    reply = formatCharacterCard(ch, user.lang);
  } else if (intent === 'help') {
    reply =
      user.lang === 'fa'
        ? 'دستورها: خانه، پروفایل، گشت، نبرد، احضار، باس، دنیا، روزانه، کوله، ماموریت، رتبه'
        : 'Words: home, profile, explore, battle, summon, boss, world, daily, bag, quests, ranking, bankai';
  } else if (intent === 'world') {
    reply =
      user.lang === 'fa'
        ? `تهدید هالو: ${worldState.threat}% | ثبات: ${worldState.stability}% | ریشی: ${worldState.reishi}%`
        : `Hollow Threat: ${worldState.threat}% | Stability: ${worldState.stability}% | Reishi: ${worldState.reishi}%`;
  } else {
    reply = `-> ${intent.toUpperCase()}`;
  }

  res.json({ ok: true, intent, reply, state: buildClientPayload(userId) });
});

app.post('/api/admin/set', requireAuth, rateLimit(20, 60_000), (req: AuthenticatedRequest, res: Response) => {
  const isOwner = envSettings.ownerId > 0 && req.auth!.tgId === envSettings.ownerId;
  if (req.auth!.mode !== 'preview' && !isOwner) {
    res.status(403).json({ ok: false, error: 'Owner permissions required.' });
    return;
  }
  const key = String(req.body?.key || '').trim();
  if (!(key in GAME_DEFAULTS)) {
    res.status(400).json({ ok: false, error: `Unknown setting key: ${key}` });
    return;
  }
  const rawVal = req.body?.value;
  if (typeof GAME_DEFAULTS[key] === 'boolean') {
    gameSettings[key] = rawVal === true || rawVal === 'true' || rawVal === '1' || rawVal === 'on';
  } else {
    const n = Number(rawVal);
    if (!Number.isFinite(n)) {
      res.status(400).json({ ok: false, error: 'Numeric value required.' });
      return;
    }
    gameSettings[key] = n;
  }
  res.json({ ok: true, settings: gameSettings });
});

// ---- Telegram-bot-only endpoints (require bot webhook runtime) ----
const botOnly = (_req: Request, res: Response) => {
  res.status(501).json({ error: 'Telegram bot webhook runtime is disabled in standalone Mini App preview mode.' });
};
app.all('/api/telegram/webhook', botOnly);
app.all('/api/admin/broadcast', botOnly);

// ---- Exported Changes ZIP Download ----
app.get('/senka-miniapp-changes.zip', (_req: Request, res: Response) => {
  const zipPath = path.join(__dirname, 'senka-miniapp-changes.zip');
  res.download(zipPath, 'senka-miniapp-changes.zip', (err) => {
    if (err && !res.headersSent) {
      res.status(404).json({ error: 'Archive not found.' });
    }
  });
});

// ---- Frontend (Vite Dev Middleware or Static Production Build) ----
async function setupFrontend() {
  if (process.env.NODE_ENV !== 'production') {
    const { createServer } = await import('vite');
    const vite = await createServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
    app.use(async (req: Request, res: Response, next: NextFunction) => {
      if (req.method !== 'GET' || req.path.startsWith('/api')) {
        next();
        return;
      }
      try {
        const htmlPath = path.join(__dirname, 'index.html');
        const rawHtml = await fs.readFile(htmlPath, 'utf8');
        const transformed = await vite.transformIndexHtml(req.originalUrl, rawHtml);
        res.status(200).set({ 'Content-Type': 'text/html' }).end(transformed);
      } catch (err) {
        next(err);
      }
    });
  } else {
    const distDir = path.join(__dirname, 'dist');
    app.use(express.static(distDir));
    app.use((req: Request, res: Response, next: NextFunction) => {
      if (req.method !== 'GET' || req.path.startsWith('/api')) {
        next();
        return;
      }
      res.sendFile(path.join(distDir, 'index.html'));
    });
  }

  app.use((err: Error, _req: Request, res: Response, _next: NextFunction) => {
    console.error('[SENKA] Server error:', err.message);
    res.status(500).json({ error: 'Internal server error' });
  });

  const PORT = envSettings.port || 3000;
  app.listen(PORT, '0.0.0.0', () => {
    console.log(`SENKA Mini App & API listening on http://0.0.0.0:${PORT}`);
  });
}

setupFrontend();
