import React, { useEffect, useState } from 'react';
import { BookOpen, ChevronLeft, ChevronRight, Coins, Gift, Home, Package, Shield, Sparkles, Swords, User, Zap } from 'lucide-react';
import { Codex } from './Codex.js';
import { Sheet } from './Sheet.js';
import { fmtNum } from './i18n.js';
import { ASSET_MANIFEST } from './manifest.js';
import { play } from './sfx.js';
import { plain } from './noEmoji.js';

const KANJI: Record<string, string> = { shinigami: '死神', hollow: '虚', arrancar: '破面', quincy: '滅却師', fullbring: '完現術', fullbringer: '完現術', visored: '仮面', human: '人間' };
const STAT: Record<string, [string, string, string, string]> = {
  zanjutsu: ['زنجوتسو', 'هنر شمشیر', 'Zanjutsu', 'Swordsmanship'],
  kido: ['کیدو', 'هنر روح', 'Kidō', 'Spirit arts'],
  hakuda: ['هاکودا', 'نبرد تن‌به‌تن', 'Hakuda', 'Hand-to-hand'],
  hoho: ['هوهو', 'گام‌های سریع', 'Hōhō', 'Flash steps'],
  reiatsu: ['ریاتسو', 'فشار روحی', 'Reiatsu', 'Spirit pressure'],
};
type Panel = '' | 'codex' | 'stats' | 'bag';
const fire = (entry: string) => dispatchEvent(new CustomEvent('senka-entry', { detail: entry }));

const Tab: React.FC<{ icon: React.ReactNode; label: string; on: () => void; active?: boolean }> = ({ icon, label, on, active }) => (
  <button type="button" className="lb-tab" aria-current={active ? 'page' : undefined} onClick={on}>
    <span>{icon}</span><small>{label}</small>
  </button>
);

export const Lobby: React.FC<{ data: any; lang: 'fa' | 'en'; initData: string; busy: boolean; onDaily: () => void }> = ({ data, lang, initData, busy, onDaily }) => {
  const [panel, setPanel] = useState<Panel>('');
  const [playing, setPlaying] = useState('');
  const c = data.character;
  const fa = lang === 'fa';
  const n = (v: number) => fmtNum(v, lang);
  const raw = (c.xp / Math.max(1, c.xpNeed)) * 100;
  const xp = Number.isFinite(raw) ? Math.min(100, Math.max(0, raw)) : 0;
  const initial = Array.from(String(c.name || '?'))[0];
  const Arrow = fa ? ChevronLeft : ChevronRight;
  const items: any[] = data.items || [];

  useEffect(() => {
    const open = (e: Event) => { setPanel(''); setPlaying(String((e as CustomEvent).detail || '')); };
    const shut = () => setPlaying('');
    addEventListener('senka-open', open);
    addEventListener('senka-shut', shut);
    return () => { removeEventListener('senka-open', open); removeEventListener('senka-shut', shut); };
  }, []);

  const openPanel = (p: Panel) => { play('open'); dispatchEvent(new CustomEvent('senka-close')); setPanel(p); };
  const closePanel = () => { play('close'); setPanel(''); };
  const go = (entry: string) => { play('tap'); fire(entry); };
  const home = () => { play('tap'); dispatchEvent(new CustomEvent('senka-close')); setPanel(''); };

  const active = playing === 'gch' ? 'gch' : playing === 'bag' ? 'gear' : playing === 'bs' ? 'bs'
    : panel === 'stats' || panel === 'bag' ? 'me' : panel === '' ? 'home' : '';

  const rows = [
    { key: 'daily', icon: <Gift />, title: fa ? 'پاداش روزانه' : 'Daily reward', sub: fa ? 'هر روز یک جایزه' : 'A gift every day',
      pill: data.dailyDone ? (fa ? 'دریافت شد' : 'Claimed') : (fa ? 'آماده' : 'Ready'), hot: !data.dailyDone, off: busy || data.dailyDone, on: () => { play('tap'); onDaily(); } },
    { key: 'codex', icon: <BookOpen />, title: fa ? 'دانشنامه' : 'Codex', sub: fa ? 'همه‌ی تکنیک‌ها و توانایی‌ها' : 'Every technique and ability', on: () => openPanel('codex') },
    { key: 'stats', icon: <Sparkles />, title: fa ? 'ویژگی‌ها' : 'Attributes', sub: fa ? 'پنج مهارت اصلی تو' : 'Your five core skills', on: () => openPanel('stats') },
    { key: 'bag', icon: <Package />, title: fa ? 'کوله‌پشتی' : 'Inventory', sub: fa ? 'آیتم‌ها و منابع' : 'Items and resources', pill: items.length ? n(items.length) : undefined, on: () => openPanel('bag') },
    { key: 'hall', icon: <Shield />, title: fa ? 'تالار افتخارات' : 'Hall of Fame', sub: fa ? 'رتبه‌های برتر فصل و قهرمانان' : 'Season champions and battle rank', on: () => go('brk') },
    { key: 'ranking', icon: <Sparkles />, title: fa ? 'لیدربورد' : 'Leaderboard', sub: fa ? 'برترین بازیکنان سنکا' : 'Top SENKA players', on: () => go('rnk') },
  ];

  const statVals = Object.values(c.stats as Record<string, number>);
  const statMax = Math.max(1, ...statVals);
  const sheetTitle = panel === 'codex' ? (fa ? 'دانشنامه ابیلیتی‌ها' : 'Ability codex') : (fa ? 'پروفایل' : 'Profile');

  return (
    <main className={`lobby${panel || playing ? ' is-locked' : ''}`}>
      <header className="lb-top">
        <span className="lb-crest" aria-hidden="true">{initial}</span>
        <div className="lb-id" dir="auto">
          <strong>{c.name}</strong>
          <span className="lb-meta"><u>{fa ? 'سطح' : 'LV'} {n(c.level)}</u><small>{c.raceName}</small></span>
          <div className="lb-xp">
            <em style={{ '--xp': `${xp}%` } as React.CSSProperties} />
            <span><small>XP</small><small>{n(c.xp)} / {n(c.xpNeed)}</small></span>
          </div>
        </div>
      </header>

      <section className="stage">
        <div className="stage-art" style={{ backgroundImage: `url(${ASSET_MANIFEST.dashboard.image})` }} />
        <p className="stage-kanji" aria-hidden="true">{KANJI[c.race] || '魂'}</p>
        <div className="stage-body">
          <p className="stage-eyebrow" dir="auto">{[c.raceName, c.weapon].filter(Boolean).join('  |  ')}</p>
          <h1 dir="auto">{c.name}</h1>
          <div className="rule"><span /><i /><span /></div>
          <p className="power"><small>{fa ? 'قدرت نبرد' : 'COMBAT POWER'}</small><b>{n(c.power)}</b></p>
        </div>
      </section>

      <section className="strip">
        <div><Coins /><b>{n(c.coins)}</b><small>{fa ? 'سکه' : 'Coins'}</small></div>
        <div><Zap /><b>{n(c.energy)}<s>/{n(c.energyMax)}</s></b><small>{fa ? 'انرژی' : 'Energy'}</small></div>
        <div><Package /><b>{n(items.length)}</b><small>{fa ? 'آیتم' : 'Items'}</small></div>
      </section>

      <button type="button" className="lb-go" onClick={() => go('bs')}>
        <b aria-hidden="true">斬</b><Swords /><span>{fa ? 'ورود به نبرد' : 'Enter battle'}</span>
      </button>

      <div className="lb-sec"><span /><b>{fa ? 'دسترسی سریع' : 'Quick access'}</b><span /></div>

      <section className="menu">
        {rows.map((r) => (
          <button key={r.key} type="button" className="menu-row" disabled={r.off} onClick={r.on}>
            <span className="menu-ic">{r.icon}</span>
            <span className="menu-tx"><strong>{r.title}</strong><small>{r.sub}</small></span>
            {r.pill && <em className={r.hot ? 'hot' : ''}>{r.pill}</em>}
            <Arrow className="menu-arr" />
          </button>
        ))}
      </section>

      <nav className="lb-tabs" aria-label="Main">
        <Tab icon={<Home />} label={fa ? 'خانه' : 'Home'} on={home} active={active === 'home'} />
        <Tab icon={<Sparkles />} label={fa ? 'احضار' : 'Summon'} on={() => go('gch')} active={active === 'gch'} />
        <Tab icon={<Swords />} label={fa ? 'نبرد' : 'Battle'} on={() => go('bs')} active={active === 'bs'} />
        <Tab icon={<Shield />} label={fa ? 'تجهیز' : 'Gear'} on={() => go('bag')} active={active === 'gear'} />
        <Tab icon={<User />} label={fa ? 'پروفایل' : 'Profile'} on={() => openPanel('stats')} active={active === 'me'} />
      </nav>

      {panel === 'codex' && <Sheet title={sheetTitle} onClose={closePanel}><Codex initData={initData} /></Sheet>}
      {(panel === 'stats' || panel === 'bag') && (
        <Sheet title={sheetTitle} onClose={closePanel}>
          <div className="seg" role="tablist">
            <button type="button" role="tab" aria-selected={panel === 'stats'} onClick={() => { play('tap'); setPanel('stats'); }}>{fa ? 'ویژگی‌ها' : 'Attributes'}</button>
            <button type="button" role="tab" aria-selected={panel === 'bag'} onClick={() => { play('tap'); setPanel('bag'); }}>{fa ? 'کوله‌پشتی' : 'Bag'}</button>
          </div>
          {panel === 'stats' && (
            <div className="stats">
              <div className="stats-top"><small>{fa ? 'قدرت نبرد' : 'Combat power'}</small><b>{n(c.power)}</b></div>
              {Object.entries(c.stats as Record<string, number>).map(([k, v]) => {
                const t = STAT[k];
                return (
                  <div key={k} className="stat">
                    <div><strong>{t ? t[fa ? 0 : 2] : k}</strong><small>{t ? t[fa ? 1 : 3] : ''}</small><b>{n(Math.round(v))}</b></div>
                    <em style={{ '--v': `${(v / statMax) * 100}%` } as React.CSSProperties} />
                  </div>
                );
              })}
            </div>
          )}
          {panel === 'bag' && (items.length === 0
            ? <p className="note"><span>{fa ? 'کوله‌پشتی خالی است.' : 'Your bag is empty.'}</span></p>
            : <div className="bag">{items.map((i) => (
                <div key={i.id}><span>{plain(i.name)}</span><b>× {n(i.qty)}</b></div>
              ))}</div>)}
        </Sheet>
      )}
    </main>
  );
};
