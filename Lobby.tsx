import React, { useState } from 'react';
import { BookOpen, ChevronLeft, ChevronRight, Coins, Flame, Gift, Home, Package, Shield, Sparkles, Swords, User, Zap } from 'lucide-react';
import { Codex } from './Codex.js';
import { fmtNum } from './i18n.js';
import { ASSET_MANIFEST } from './manifest.js';

const KANJI: Record<string, string> = { shinigami: '死神', hollow: '虚', arrancar: '破面', quincy: '滅却師', fullbring: '完現術', fullbringer: '完現術', visored: '仮面', human: '人間' };
type Panel = '' | 'codex' | 'stats' | 'bag';
const fire = (entry: string) => dispatchEvent(new CustomEvent('senka-entry', { detail: entry }));

// black / gold / orange lobby: opaque surfaces, thin gold lines, ornamental dividers
export const Lobby: React.FC<{ data: any; lang: 'fa' | 'en'; initData: string; busy: boolean; onDaily: () => void }> = ({ data, lang, initData, busy, onDaily }) => {
  const [panel, setPanel] = useState<Panel>('');
  const c = data.character;
  const fa = lang === 'fa';
  const n = (v: number) => fmtNum(v, lang);
  const raw = (c.xp / Math.max(1, c.xpNeed)) * 100;
  const xp = Number.isFinite(raw) ? Math.min(100, raw) : 0;
  const initial = Array.from(String(c.name || '?'))[0];
  const Arrow = fa ? ChevronLeft : ChevronRight;

  const cards: Array<{ key: string; icon: React.ReactNode; tone: string; title: string; sub: string; on: () => void; dot?: boolean; off?: boolean }> = [
    { key: 'daily', icon: <Gift />, tone: 'gold', title: fa ? 'پاداش روزانه' : 'Daily reward', sub: fa ? (data.dailyDone ? 'امروز دریافت شد' : 'آماده دریافت') : (data.dailyDone ? 'Claimed today' : 'Ready to claim'), on: onDaily, dot: !data.dailyDone, off: busy || data.dailyDone },
    { key: 'codex', icon: <BookOpen />, tone: 'copper', title: fa ? 'دانشنامه' : 'Codex', sub: fa ? 'تکنیک‌ها و دانش' : 'Techniques & lore', on: () => setPanel('codex') },
    { key: 'stats', icon: <Flame />, tone: 'ember', title: fa ? 'ویژگی‌ها' : 'Stats', sub: fa ? 'قدرت و مشخصات' : 'Power & attributes', on: () => setPanel('stats') },
    { key: 'bag', icon: <Package />, tone: 'orange', title: fa ? 'کوله‌پشتی' : 'Bag', sub: fa ? 'آیتم‌های تو' : 'Your items', on: () => setPanel('bag') },
  ];

  const Divider = ({ label }: { label?: string }) => (
    <div className="lb-div"><span />{label ? <b>{label}</b> : <i />}<span /></div>
  );
  const Tab = ({ icon, label, on, main }: { icon: React.ReactNode; label: string; on: () => void; main?: boolean }) => (
    <button type="button" className={`lb-tab${main ? ' is-main' : ''}`} onClick={on}>
      <span className="lb-tab-ic">{icon}</span><small>{label}</small>
    </button>
  );

  return (
    <main className="lobby">
      <header className="lb-head">
        <span className="lb-avatar" aria-hidden="true"><b>{initial}</b></span>
        <div className="lb-who" dir="auto">
          <strong>{c.name}</strong>
          <span className="lb-lv"><u>{fa ? 'سطح' : 'LV'} {n(c.level)}</u><small>{c.raceName}</small></span>
          <em style={{ '--xp': `${xp}%` } as React.CSSProperties} />
        </div>
      </header>

      <section className="lb-chips">
        <span className="lb-chip"><Coins className="t-gold" /><b>{n(c.coins)}</b><small>{fa ? 'سکه' : 'Coins'}</small></span>
        <span className="lb-chip"><Zap className="t-spirit" /><b>{n(c.energy)}/{n(c.energyMax)}</b><small>{fa ? 'انرژی' : 'Energy'}</small></span>
        <span className="lb-chip"><Swords className="t-orange" /><b>{n(c.power)}</b><small>{fa ? 'قدرت' : 'Power'}</small></span>
      </section>

      <section className="lb-hero">
        <i className="cn tl" /><i className="cn tr" /><i className="cn bl" /><i className="cn br" />
        <div className="lb-hero-art" style={{ backgroundImage: `url(${ASSET_MANIFEST.dashboard.image})` }}>
          <p className="lb-kanji" aria-hidden="true">{KANJI[c.race] || '魂'}</p>
        </div>
        <div className="lb-hero-info">
          <div dir="auto">
            <p className="lb-eyebrow">{[c.raceName, c.weapon].filter(Boolean).join(' ◆ ')}</p>
            <h1>{c.name}</h1>
          </div>
          <span className="lb-power"><small>{fa ? 'قدرت نبرد' : 'COMBAT POWER'}</small><b>{n(c.power)}</b></span>
        </div>
      </section>

      <button type="button" className="lb-go" onClick={() => fire('bs')}>
        <b aria-hidden="true">斬</b><span>{fa ? 'ورود به نبرد' : 'Enter battle'}</span><Swords />
      </button>

      <Divider label={fa ? 'دسترسی سریع' : 'Quick access'} />

      <section className="lb-grid">
        {cards.map((k) => (
          <button key={k.key} type="button" className="lb-card" disabled={k.off} onClick={k.on}>
            <span className={`lb-ic ${k.tone}`}>{k.icon}</span>
            <span className="lb-txt"><strong>{k.title}</strong><small>{k.sub}</small></span>
            <Arrow className="lb-arr" />
            {k.dot && <i className="lb-dot" aria-label="new" />}
          </button>
        ))}
      </section>

      <Divider />

      <nav className="lb-tabs" aria-label="Main">
        <Tab icon={<User />} label={fa ? 'پروفایل' : 'Profile'} on={() => setPanel('stats')} />
        <Tab icon={<Sparkles />} label={fa ? 'احضار' : 'Summon'} on={() => fire('gch')} />
        <Tab icon={<Home />} label={fa ? 'خانه' : 'Home'} on={() => setPanel('')} main />
        <Tab icon={<Shield />} label={fa ? 'تجهیز' : 'Gear'} on={() => fire('bag')} />
        <Tab icon={<Swords />} label={fa ? 'نبرد' : 'Battle'} on={() => fire('bs')} />
      </nav>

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
