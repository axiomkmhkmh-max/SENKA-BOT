import React from 'react';
import type { Lang } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import type { ClientState } from './types.js';
import { ASSET_MANIFEST } from './manifest.js';

const KANJI: Record<string, string> = {
  shinigami: '死神', hollow: '虚', arrancar: '破面', quincy: '滅却師',
  fullbring: '完現術', visored: '仮面', human: '人間',
};

export const Hero: React.FC<{
  state: ClientState; lang: Lang; copy: CopyDict; busy: boolean; dailyDone: boolean;
  onBattle: () => void; onExplore: () => void; onDaily: () => void; realOnly?: boolean;
}> = ({ state, lang, copy, busy, dailyDone, onBattle, onExplore, onDaily, realOnly }) => {
  const ch = state.character!;
  const d = state.derived!;
  const n = (v: number) => fmtNum(v, lang);
  const xp = Math.min(100, (ch.xp / Math.max(1, d.xpNeed)) * 100);
  const vitals: Array<[string, string]> = [
    ...(realOnly ? [] : [['HP', n(d.hp)], ['RE', n(d.reiatsu)]] as Array<[string, string]>),
    ['EN', `${n(d.energy.en)}/${n(d.energy.max)}`], ['🪙', n(ch.coins)],
  ];

  return (
    <section className="hero" style={{ backgroundImage: `url(${ASSET_MANIFEST.dashboard.image})` }}>
      <div className="hero-kanji" aria-hidden="true">{KANJI[ch.race] || '魂'}</div>
      <div className="hero-slash" aria-hidden="true" />

      <div className="hero-core" style={{ '--xp': `${xp}%` } as React.CSSProperties}>
        <div className="hero-aura" aria-hidden="true" />
        <div className="hero-ring" aria-hidden="true" />
        <div className="hero-power">
          <strong>{n(d.power)}</strong>
          <span>{copy.dashboard.combatPower}</span>
        </div>
        <div className="hero-level">Lv. {n(ch.level)}</div>
      </div>

      <h1 className="hero-name" dir="auto">{ch.name}</h1>
      <p className="hero-sub">
        {[d.raceName, d.title, d.rank].filter(Boolean).join('، ')}
        <br />
        {lang === 'fa' ? d.location.fa : d.location.en}
      </p>

      <dl className="hero-vitals">
        {vitals.map(([k, v]) => (
          <div key={k}><dt>{k}</dt><dd>{v}</dd></div>
        ))}
      </dl>

      {!realOnly && (
  <button type="button" className="hero-fight" disabled={busy} onClick={onBattle}>
        {copy.dashboard.enterBattle}
      </button>
      )}
      <div className="hero-actions">
        {!realOnly && <button type="button" disabled={busy} onClick={onExplore}>{copy.dashboard.exploreRealm}</button>}
        <button type="button" disabled={busy || dailyDone} onClick={onDaily}>
          {dailyDone ? copy.dashboard.dailyClaimed : copy.dashboard.dailyTribute}
        </button>
      </div>
    </section>
  );
};
