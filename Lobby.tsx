import React, { useState } from 'react';
import { Codex } from './Codex.js';
import { fmtNum } from './i18n.js';
import { ASSET_MANIFEST } from './manifest.js';

const KANJI: Record<string, string> = { shinigami: '死神', hollow: '虚', arrancar: '破面', quincy: '滅却師', fullbring: '完現術', fullbringer: '完現術', visored: '仮面', human: '人間' };
type Panel = '' | 'codex' | 'stats' | 'bag';
const fire = (entry: string) => dispatchEvent(new CustomEvent('senka-entry', { detail: entry }));

// game-style lobby: character in the middle, every control pinned to a corner or a rail
export const Lobby: React.FC<{ data: any; lang: 'fa' | 'en'; initData: string; busy: boolean; onDaily: () => void }> = ({ data, lang, initData, busy, onDaily }) => {
  const [panel, setPanel] = useState<Panel>('');
  const c = data.character;
  const fa = lang === 'fa';
  const n = (v: number) => fmtNum(v, lang);
  const raw = (c.xp / Math.max(1, c.xpNeed)) * 100;
  const xp = Number.isFinite(raw) ? Math.min(100, raw) : 0;
  const Rail = ({ k, label, on, dot, off }: { k: string; label: string; on: () => void; dot?: boolean; off?: boolean }) => (
    <button type="button" className="lb-btn" disabled={off} onClick={on}>
      <b aria-hidden="true">{k}</b><span>{label}</span>{dot && <i aria-label="new" />}
    </button>
  );
  return (
    <main className="lobby" style={{ backgroundImage: `url(${ASSET_MANIFEST.dashboard.image})` }}>
      <p className="lb-kanji" aria-hidden="true">{KANJI[c.race] || '魂'}</p>

      <header className="lb-top">
        <section className="lb-card">
          <span className="lb-seal"><small>Lv</small>{n(c.level)}</span>
          <span className="lb-id" dir="auto"><strong>{c.name}</strong><em style={{ '--xp': `${xp}%` } as React.CSSProperties} /></span>
        </section>
        <section className="lb-res">
          <span className="lb-chip">🪙 {n(c.coins)}</span>
          <span className="lb-chip">EN {n(c.energy)}/{n(c.energyMax)}</span>
        </section>
      </header>

      <section className="lb-center">
        <p className="hero-sub">{[c.raceName, c.weapon].filter(Boolean).join('، ')}</p>
        <h1 className="hero-name" dir="auto">{c.name}</h1>
        <p className="lb-power"><strong>{n(c.power)}</strong><span>{fa ? 'قدرت نبرد' : 'Combat power'}</span></p>
      </section>

      <aside className="lb-rail l">
        <Rail k="賞" label={fa ? (data.dailyDone ? 'گرفتی' : 'پاداش') : 'Daily'} on={onDaily} dot={!data.dailyDone} off={busy || data.dailyDone} />
        <Rail k="技" label={fa ? 'دانشنامه' : 'Codex'} on={() => setPanel('codex')} />
      </aside>
      <aside className="lb-rail r">
        <Rail k="力" label={fa ? 'ویژگی' : 'Stats'} on={() => setPanel('stats')} />
        <Rail k="袋" label={fa ? 'کوله' : 'Bag'} on={() => setPanel('bag')} />
      </aside>

      <footer className="lb-bottom">
        <span className="lb-pair">
          <Rail k="召" label={fa ? 'احضار' : 'Summon'} on={() => fire('gch')} />
          <Rail k="装" label={fa ? 'تجهیز' : 'Gear'} on={() => fire('bag')} />
        </span>
        <button type="button" className="lb-go" onClick={() => fire('bs')}>
          <b aria-hidden="true">斬</b><span>{fa ? 'نبرد' : 'Battle'}</span>
        </button>
      </footer>

      {panel && (
        <>
          <button type="button" className="sheet-x" aria-label="Close" onClick={() => setPanel('')}>✕</button>
          <section className="sheet">
            {panel === 'codex' && <Codex initData={initData} />}
            {panel === 'stats' && (
              <div className="bot-grid">
                {Object.entries(c.stats as Record<string, number>).map(([k, v]) => (
                  <div key={k}><strong>{n(Math.round(v))}</strong><span>{k}</span></div>
                ))}
              </div>
            )}
            {panel === 'bag' && (
              <div className="bot-grid">
                {data.items.map((i: any) => <div key={i.id}><strong>×{n(i.qty)}</strong><span>{i.name}</span></div>)}
              </div>
            )}
          </section>
        </>
      )}
    </main>
  );
};
