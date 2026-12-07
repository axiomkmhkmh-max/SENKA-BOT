import {
  BAKUDO_SPELLS,
  BEATS,
  ElementKey,
  HADO_SPELLS,
  Lang,
  RACE_SIG,
  RaceKey,
  RELEASE_NAME,
  StatKey,
  TYPE_MOVES,
} from './data.js';

export const GAUGE_CONFIG = {
  full: 100,
  deal: 8,
  take: 6,
  take_share: 40,
  take_cap: 15,
  cost: 0.1,
  strike: 2.0,
  turns: 2,
  dmg: 1.6,
  crit: 0.3,
};

export const SIG_STATS = {
  shunpo: { cost: 0.08, cd: 4, counter: 0.5 },
  hiren: { cost: 0.1, cd: 4, strike: 0.7, dodge: 0.25, crit: 0.12, turns: 2 },
  cero: { cost: 0.12, cd: 2, mult: 2.8, pierce: 0.3, ai_mult: 2.0, ai_pierce: 0.15, break_ai: 0.22, break_player: 0.35 },
  bring: { cost: 0.1, cd: 4, mult: 1.25, bleed: 0.4 },
  soul: { cost: 0.1, cd: 3, mult: 1.6 },
};

export interface StatusFx {
  k: 'burn' | 'poison' | 'bleed' | 'shock' | 'weaken' | 'skip';
  t: number;
}

export interface Fighter {
  name: string;
  level: number;
  race: RaceKey;
  ai: boolean;
  stats: Record<StatKey, number>;
  hp: number;
  max_hp: number;
  re: number;
  max_re: number;
  armor: number;
  weapon: {
    id: string;
    name_en: string;
    name_fa: string;
    attack: number;
    crit: number;
    element: ElementKey;
    weapon_type: string;
    skills: Array<{ id: string; p: number }>;
  };
  mods: Record<string, number>;
  kido: { had: number[]; bak: number[] };
  guard: boolean;
  shield: number;
  fx: StatusFx[];
  x: {
    flash: number;
    charge: number;
    chant: number;
    open: number;
    cd: number;
    res_used: number;
    buff_t: number;
    buff_m: number;
    gauge: number;
    awake: number;
  };
}

export interface BattleState {
  sid: string;
  userId: string;
  kind: 'wild' | 'elite' | 'tower' | 'dungeon' | 'duel';
  locationId: string;
  turn: number;
  status: 'active' | 'win' | 'lose';
  a: Fighter;
  b: Fighter;
  log: string[];
  rewards?: {
    xp: number;
    coins: number;
    dropName?: string;
    leveledUp?: number;
  };
}

export function softStat(value: number): number {
  const v = Math.max(0, value);
  let out = Math.min(v, 150);
  if (v > 150) out += (Math.min(v, 300) - 150) * 0.85;
  if (v > 300) out += (Math.min(v, 600) - 300) * 0.6;
  if (v > 600) out += (v - 600) * 0.4;
  return out;
}

function eff(f: Fighter, k: StatKey): number {
  let v = softStat(f.stats[k] || 0);
  if (f.x.awake > 0 && (k === 'zanjutsu' || k === 'kido' || k === 'hakuda')) {
    v *= 1.35;
  }
  return v;
}

function hasFx(f: Fighter, k: StatusFx['k']): boolean {
  return f.fx.some((x) => x.k === k && x.t > 0);
}

function addFx(f: Fighter, k: StatusFx['k'], turns: number): void {
  const existing = f.fx.find((x) => x.k === k);
  if (existing) {
    existing.t = Math.max(existing.t, turns);
  } else {
    f.fx.push({ k, t: turns });
  }
}

function elemMult(att: Fighter, dfn: Fighter): number {
  const ae = att.weapon.element;
  const de = dfn.weapon.element;
  if (BEATS[ae] === de) return 1.5;
  if (BEATS[de] === ae) return 0.75;
  return ae === 'poison' ? 1.1 : 1.0;
}

function dodgeChance(att: Fighter, dfn: Fighter): number {
  const ha = Math.max(1, eff(att, 'hoho'));
  const hd = Math.max(1, eff(dfn, 'hoho'));
  let base = Math.min(0.45, Math.max(0.05, 0.05 + 0.25 * (hd / ha - 1)));
  if (dfn.x.buff_t > 0 && dfn.race === 'quincy') {
    base = Math.min(0.65, base + SIG_STATS.hiren.dodge);
  }
  return base;
}

function addGauge(f: Fighter, amount: number): void {
  f.x.gauge = Math.min(GAUGE_CONFIG.full, Math.max(0, Math.round(f.x.gauge + amount)));
}

function dealPhysical(
  att: Fighter,
  dfn: Fighter,
  mult: number,
  pierce: number,
  lang: Lang,
  label: string,
  logs: string[]
): number {
  if (dfn.x.flash > 0) {
    dfn.x.flash = 0;
    const counterDmg = Math.max(1, Math.round((eff(dfn, 'zanjutsu') * 1.4 + dfn.weapon.attack) * SIG_STATS.shunpo.counter));
    att.hp = Math.max(0, att.hp - counterDmg);
    logs.push(
      lang === 'fa'
        ? `💨 ${dfn.name} با شونپو جاخالی داد و ضدحمله زد: ${counterDmg} آسیب!`
        : `💨 ${dfn.name} Shunpo-dodged and countered for ${counterDmg} damage!`
    );
    return 0;
  }

  if (Math.random() < dodgeChance(att, dfn)) {
    logs.push(
      lang === 'fa'
        ? `💨 ${dfn.name} با هوهو از ضربه‌ی ${att.name} گذشت`
        : `💨 ${dfn.name} slipped past ${att.name}'s strike with Hohō`
    );
    return 0;
  }

  const rawAtk = eff(att, 'zanjutsu') * 2.1 + att.weapon.attack * 1.4 + att.level * 3.5;
  const totalDef = (eff(dfn, 'hakuda') * 0.6 + dfn.armor) * (hasFx(dfn, 'weaken') ? 0.85 : 1.0);
  const effectiveDef = totalDef * Math.max(0, 1 - pierce - (att.mods.pierce || 0));

  let dmg = Math.max(rawAtk * 0.3, rawAtk - effectiveDef) * mult * elemMult(att, dfn) * (att.mods.dmg || 1.0);
  if (att.x.awake > 0) dmg *= GAUGE_CONFIG.dmg;
  if (att.x.buff_t > 0) dmg *= att.x.buff_m;
  if (dfn.guard) dmg *= 0.5;
  if (dfn.x.open > 0) dmg *= 1.1;
  if (hasFx(dfn, 'shock')) dmg *= 1.15;

  let critChance = 0.08 + att.weapon.crit + (att.mods.crit || 0);
  if (att.x.awake > 0) critChance += GAUGE_CONFIG.crit;
  if (att.x.buff_t > 0 && att.race === 'quincy') critChance += SIG_STATS.hiren.crit;
  const isCrit = Math.random() < critChance;
  if (isCrit) dmg *= 1.5 + Math.min(0.6, eff(att, 'zanjutsu') * 0.004);

  dmg *= 0.92 + Math.random() * 0.16;
  let finalDmg = Math.max(1, Math.round(dmg));

  if (dfn.shield > 0) {
    const absorbed = Math.min(dfn.shield, finalDmg);
    dfn.shield -= absorbed;
    finalDmg -= absorbed;
  }

  dfn.hp = Math.max(0, dfn.hp - finalDmg);
  addGauge(att, GAUGE_CONFIG.deal);
  const takeBonus = Math.min(GAUGE_CONFIG.take_cap, Math.round((finalDmg / Math.max(1, dfn.max_hp)) * GAUGE_CONFIG.take_share));
  addGauge(dfn, GAUGE_CONFIG.take + takeBonus);

  const critTag = isCrit ? (lang === 'fa' ? ' ✨ ضربه‌ی کاری!' : ' ✨ Critical!') : '';
  logs.push(`${label} → ${dfn.name}: ${finalDmg}${critTag}`);

  // Weapon skills
  for (const sk of att.weapon.skills) {
    if (Math.random() * 100 < sk.p) {
      if (sk.id === 'burn' || sk.id === 'poison' || sk.id === 'bleed' || sk.id === 'shock' || sk.id === 'weaken') {
        addFx(dfn, sk.id, 3);
        logs.push(lang === 'fa' ? `🔥 اثر ${sk.id} روی ${dfn.name} نشست.` : `🔥 ${dfn.name} is afflicted with ${sk.id}.`);
      } else if (sk.id === 'freeze' || sk.id === 'stun') {
        addFx(dfn, 'skip', 1);
        logs.push(lang === 'fa' ? `💫 ${dfn.name} گیج شد!` : `💫 ${dfn.name} is stunned!`);
      } else if (sk.id === 'lifesteal') {
        const heal = Math.max(1, Math.round(finalDmg * 0.25));
        att.hp = Math.min(att.max_hp, att.hp + heal);
      }
    }
  }

  // Interrupt enemy Cero if hit hard enough
  if (dfn.x.charge > 0 && finalDmg >= dfn.max_hp * (dfn.ai ? SIG_STATS.cero.break_ai : SIG_STATS.cero.break_player)) {
    dfn.x.charge = 0;
    logs.push(
      lang === 'fa'
        ? `💥 ضربه‌ی سنگین، شارژِ سروِ ${dfn.name} را شکست!`
        : `💥 Hard hit interrupted ${dfn.name}'s gathered Cero!`
    );
  }

  // Resolve trigger for player
  if (!dfn.ai && dfn.hp > 0 && dfn.hp < dfn.max_hp * 0.25 && dfn.x.res_used === 0) {
    dfn.x.res_used = 1;
    const isHollow = dfn.race === 'hollow' || dfn.race === 'arrancar';
    const healAmt = Math.round(dfn.max_hp * (isHollow ? 0.08 : 0.04));
    dfn.hp = Math.min(dfn.max_hp, dfn.hp + healAmt);
    dfn.x.buff_t = 3;
    dfn.x.buff_m = isHollow ? 1.15 : 1.08;
    dfn.fx = dfn.fx.filter((f) => f.k === 'skip');
    logs.push(
      lang === 'fa'
        ? `🌟 اراده‌ی نبرد! ${dfn.name} ${healAmt} جان بازیابی کرد و قدرتش اوج گرفت!`
        : `🌟 Resolve! ${dfn.name} surges back (+${healAmt} HP, damage boosted)!`
    );
  }

  return finalDmg;
}

function tickTurnStart(f: Fighter, lang: Lang, logs: string[]): boolean {
  f.guard = false;
  f.x.open = 0;
  if (f.x.cd > 0) f.x.cd -= 1;
  if (f.x.buff_t > 0) {
    f.x.buff_t -= 1;
    if (f.x.buff_t === 0) f.x.buff_m = 1.0;
  }
  if (f.x.awake > 0) {
    f.x.awake -= 1;
    if (f.x.awake === 0) {
      logs.push(lang === 'fa' ? `💤 فرم آزادشده‌ی ${f.name} فروکش کرد.` : `💤 ${f.name}'s released form fades.`);
    }
  }

  // DoTs
  const nextFx: StatusFx[] = [];
  let skipped = false;
  for (const fx of f.fx) {
    if (fx.k === 'skip') {
      skipped = true;
      continue;
    }
    if (fx.k === 'burn' || fx.k === 'poison' || fx.k === 'bleed') {
      const rate = fx.k === 'poison' ? 0.04 : fx.k === 'burn' ? 0.03 : 0.025;
      const dotDmg = Math.max(1, Math.round(f.max_hp * rate));
      f.hp = Math.max(0, f.hp - dotDmg);
      logs.push(
        lang === 'fa'
          ? `🩸 ${f.name} ${dotDmg} آسیب (${fx.k}) دید.`
          : `🩸 ${f.name} suffers ${dotDmg} (${fx.k}).`
      );
    }
    if (fx.t > 1) nextFx.push({ k: fx.k, t: fx.t - 1 });
  }
  f.fx = nextFx;

  if (f.hp <= 0) return false;

  if (skipped) {
    logs.push(lang === 'fa' ? `⏸️ ${f.name} این نوبت را از دست داد!` : `⏸️ ${f.name} loses their turn!`);
    return false;
  }

  // Natural turn recovery
  const reRegen = Math.max(5, Math.round(f.max_re * 0.1));
  f.re = Math.min(f.max_re, f.re + reRegen);
  const hpRegen = Math.round(f.max_hp * (f.ai ? 0.015 : 0.03));
  f.hp = Math.min(f.max_hp, f.hp + hpRegen);

  return true;
}

export type PlayerAction =
  | { type: 'atk' }
  | { type: 'hvy' }
  | { type: 'df' }
  | { type: 'sig' }
  | { type: 'chant' }
  | { type: 'gx' }
  | { type: 'kd'; num?: number }
  | { type: 'bk'; num?: number }
  | { type: 'pot' };

export function stepBattle(
  state: BattleState,
  action: PlayerAction,
  lang: Lang,
  hasPotion: boolean
): { usedPotion: boolean; status: BattleState['status'] } {
  if (state.status !== 'active') return { usedPotion: false, status: state.status };
  state.turn += 1;
  const logs: string[] = [];
  const a = state.a;
  const b = state.b;
  let usedPotion = false;

  // Player turn start
  const canPlayerAct = tickTurnStart(a, lang, logs);
  if (a.hp <= 0) {
    state.status = 'lose';
    state.log = [...state.log.slice(-8), ...logs];
    return { usedPotion, status: state.status };
  }

  if (canPlayerAct) {
    // If Cero was charged last turn, fire it automatically or on action
    if (a.x.charge > 0) {
      a.x.charge = 0;
      const lbl = lang === 'fa' ? `🔴 ${a.name} سرو را شلیک کرد` : `🔴 ${a.name} fires Cero`;
      dealPhysical(a, b, SIG_STATS.cero.mult, SIG_STATS.cero.pierce, lang, lbl, logs);
    } else if (action.type === 'gx' && a.x.gauge >= GAUGE_CONFIG.full) {
      const cost = Math.round(a.max_re * GAUGE_CONFIG.cost);
      if (a.re >= cost) {
        a.re -= cost;
        a.x.gauge = 0;
        a.x.awake = GAUGE_CONFIG.turns + 1;
        const rel = RELEASE_NAME[a.race][lang];
        logs.push(
          lang === 'fa'
            ? `👑 ${a.name} «${rel}» را آزاد کرد! (+۶۰٪ آسیب، +۳۰٪ کریتیکال)`
            : `👑 ${a.name} unleashes ${rel}! (+60% DMG, +30% Crit)`
        );
        const wName = lang === 'fa' ? a.weapon.name_fa : a.weapon.name_en;
        const moveWord = (TYPE_MOVES[a.weapon.weapon_type] || TYPE_MOVES.melee)[lang];
        dealPhysical(a, b, GAUGE_CONFIG.strike, 0.15, lang, `🌟 ${wName}: ${moveWord}!`, logs);
      } else {
        dealPhysical(a, b, 1.0, 0, lang, lang === 'fa' ? `⚔️ حمله‌ی ${a.name}` : `⚔️ ${a.name} attacks`, logs);
      }
    } else if (action.type === 'hvy') {
      const cost = Math.max(8, Math.round(a.max_re * 0.12));
      if (a.re >= cost) {
        a.re -= cost;
        const wName = lang === 'fa' ? a.weapon.name_fa : a.weapon.name_en;
        const moveWord = (TYPE_MOVES[a.weapon.weapon_type] || TYPE_MOVES.melee)[lang];
        const lbl =
          a.x.awake > 0
            ? `💥 ${wName}: ${moveWord}!`
            : lang === 'fa'
              ? `💥 ضربه‌ی سنگین ${a.name}`
              : `💥 ${a.name} Heavy Strike`;
        dealPhysical(a, b, 1.45, 0.1, lang, lbl, logs);
      } else {
        dealPhysical(a, b, 1.0, 0, lang, lang === 'fa' ? `⚔️ حمله‌ی ${a.name}` : `⚔️ ${a.name} attacks`, logs);
      }
    } else if (action.type === 'df') {
      a.guard = true;
      const heal = Math.round(a.max_hp * 0.05);
      const reGain = Math.round(a.max_re * 0.1);
      a.hp = Math.min(a.max_hp, a.hp + heal);
      a.re = Math.min(a.max_re, a.re + reGain);
      logs.push(
        lang === 'fa'
          ? `🧱 ${a.name} گارد گرفت (+${heal} جان، +${reGain} ریاتسو)`
          : `🧱 ${a.name} guards (+${heal} HP, +${reGain} Reiatsu)`
      );
    } else if (action.type === 'chant') {
      a.x.chant = 1;
      a.x.open = 1;
      logs.push(
        lang === 'fa'
          ? `📿 ${a.name} شروع به خواندنِ ورد کیدو کرد (طلسم بعدی تقویت شد!)`
          : `📿 ${a.name} chants a Kidō incantation (next spell empowered!)`
      );
    } else if (action.type === 'kd') {
      const spell = HADO_SPELLS.find((s) => s.num === (action.num || 4)) || HADO_SPELLS[0];
      const cost = Math.max(8, Math.round(a.max_re * (spell.num >= 60 ? 0.08 : 0.04)));
      if (a.re >= cost) {
        a.re -= cost;
        const chanted = a.x.chant > 0;
        a.x.chant = 0;
        const hadoBase = 1.0 + 7.0 * Math.pow(spell.num / 99, 0.6);
        const kidoRaw = (eff(a, 'kido') * 1.9 + a.level * 3.0) * (hadoBase * 0.35) * spell.mult * (chanted ? 1.6 : 1.0);
        const finalKido = Math.max(1, Math.round(kidoRaw * (a.mods.kido || 1.0)));
        b.hp = Math.max(0, b.hp - finalKido);
        addGauge(a, GAUGE_CONFIG.deal + 3);
        if (spell.burn) addFx(b, 'burn', 3);
        if (spell.stun && Math.random() < spell.stun) addFx(b, 'skip', 1);
        const sName = lang === 'fa' ? spell.fa : spell.en;
        logs.push(
          lang === 'fa'
            ? `🔮 ${a.name} هادو ${spell.num} (${sName}) زد: ${finalKido}${chanted ? ' ✨' : ''}`
            : `🔮 ${a.name} casts Hadō #${spell.num} ${sName}: ${finalKido}${chanted ? ' ✨' : ''}`
        );
      } else {
        dealPhysical(a, b, 1.0, 0, lang, lang === 'fa' ? `⚔️ حمله‌ی ${a.name}` : `⚔️ ${a.name} attacks`, logs);
      }
    } else if (action.type === 'bk') {
      const spell = BAKUDO_SPELLS.find((s) => s.num === (action.num || 39)) || BAKUDO_SPELLS[0];
      const cost = Math.max(6, Math.round(a.max_re * 0.04));
      if (a.re >= cost) {
        a.re -= cost;
        const chanted = a.x.chant > 0;
        a.x.chant = 0;
        const shieldAmt = Math.round((eff(a, 'kido') * 6 + a.max_hp * 0.12) * spell.shield * (chanted ? 2.2 : 1.0));
        a.shield += shieldAmt;
        if (spell.bind > 0 && Math.random() < spell.bind * 0.6) addFx(b, 'skip', 1);
        const sName = lang === 'fa' ? spell.fa : spell.en;
        logs.push(
          lang === 'fa'
            ? `🛡️ ${a.name} باکودو ${spell.num} (${sName}) بافت: سپر ${shieldAmt}`
            : `🛡️ ${a.name} weaves Bakudō #${spell.num} ${sName}: +${shieldAmt} shield`
        );
      } else {
        a.guard = true;
      }
    } else if (action.type === 'sig' && a.x.cd === 0) {
      const sig = RACE_SIG[a.race];
      const costPct = SIG_STATS[sig].cost;
      const cost = Math.max(8, Math.round(a.max_re * costPct));
      if (a.re >= cost) {
        a.re -= cost;
        a.x.cd = SIG_STATS[sig].cd;
        if (sig === 'shunpo') {
          a.x.flash = 1;
          logs.push(lang === 'fa' ? `💨 ${a.name} آماده‌ی شونپو شد (حمله‌ی بعدی جاخالی + ضدحمله)` : `💨 ${a.name} enters Shunpo stance (next hit dodged + counter)!`);
        } else if (sig === 'hiren') {
          a.x.buff_t = SIG_STATS.hiren.turns;
          a.x.buff_m = 1.15;
          dealPhysical(a, b, SIG_STATS.hiren.strike, 0.1, lang, `⚡ Hirenkyaku`, logs);
        } else if (sig === 'cero') {
          a.x.charge = 1;
          logs.push(lang === 'fa' ? `⚠️ ${a.name} در حال جمع‌کردن سرو است!` : `⚠️ ${a.name} is gathering Cero! (fires next turn)`);
        } else if (sig === 'bring') {
          dealPhysical(a, b, SIG_STATS.bring.mult, 0.05, lang, `🔗 Fullbring Strike`, logs);
          if (Math.random() < SIG_STATS.bring.bleed) addFx(b, 'bleed', 4);
        } else {
          dealPhysical(a, b, SIG_STATS.soul.mult, 0.1, lang, `✨ Soul Strike`, logs);
        }
      } else {
        dealPhysical(a, b, 1.0, 0, lang, lang === 'fa' ? `⚔️ حمله‌ی ${a.name}` : `⚔️ ${a.name} attacks`, logs);
      }
    } else if (action.type === 'pot' && hasPotion) {
      usedPotion = true;
      const heal = Math.round(a.max_hp * 0.35);
      a.hp = Math.min(a.max_hp, a.hp + heal);
      logs.push(lang === 'fa' ? `🧪 ${a.name} معجون نوشید (+${heal} جان)` : `🧪 ${a.name} drinks Healing Tonic (+${heal} HP)`);
    } else {
      dealPhysical(a, b, 1.0, 0, lang, lang === 'fa' ? `⚔️ ${a.name}` : `⚔️ ${a.name}`, logs);
    }
  }

  if (b.hp <= 0) {
    state.status = 'win';
    state.log = [...state.log.slice(-8), ...logs];
    return { usedPotion, status: state.status };
  }

  // Enemy AI turn
  const canEnemyAct = tickTurnStart(b, lang, logs);
  if (b.hp <= 0) {
    state.status = 'win';
    state.log = [...state.log.slice(-8), ...logs];
    return { usedPotion, status: state.status };
  }

  if (canEnemyAct) {
    if (b.x.charge > 0) {
      b.x.charge = 0;
      const lbl = lang === 'fa' ? `🔴 ${b.name} سرو شلیک کرد` : `🔴 ${b.name} fires Cero`;
      dealPhysical(b, a, SIG_STATS.cero.ai_mult, SIG_STATS.cero.ai_pierce, lang, lbl, logs);
    } else if ((b.race === 'hollow' || b.race === 'arrancar') && b.x.cd === 0 && Math.random() < 0.28) {
      b.x.cd = 3;
      b.x.charge = 1;
      logs.push(lang === 'fa' ? `⚠️ ${b.name} سرو جمع می‌کند! (با ضربه یا گارد پاسخ بده)` : `⚠️ ${b.name} gathers Cero! (Guard or strike hard to interrupt)`);
    } else if (Math.random() < 0.16) {
      b.guard = true;
      logs.push(lang === 'fa' ? `🧱 ${b.name} دفاع گرفت.` : `🧱 ${b.name} takes a defensive stance.`);
    } else {
      const mult = Math.random() < 0.25 ? 1.25 : 1.0;
      const lbl = mult > 1 ? (lang === 'fa' ? `💥 حمله‌ی شدید ${b.name}` : `💥 ${b.name} Heavy Strike`) : lang === 'fa' ? `⚔️ ${b.name}` : `⚔️ ${b.name}`;
      dealPhysical(b, a, mult, 0, lang, lbl, logs);
    }
  }

  if (a.hp <= 0) {
    state.status = 'lose';
  }
  state.log = [...state.log.slice(-8), ...logs];
  return { usedPotion, status: state.status };
}
