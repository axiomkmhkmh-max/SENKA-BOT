import React, { useEffect, useRef, useState } from 'react';
import { plain } from './noEmoji.js';
import { CharacterView, ShopView } from './HubViews.js';
import { SocialView } from './SocialViews.js';
import { isMuted, play, setMuted } from './sfx.js';
import { InventoryView } from './InventoryView.js';
import { FrontierView } from './FrontierView.js';
import { StudioPanel } from './StudioPanel.js';
import hero from './hero_soul_society_1796622413726.jpg';
import arena from './world_boss_arena_1796622414420.jpg';
import shrine from './zanpakuto_shrine_1796622414241.jpg';
import hueco from './realm_hueco_mundo_1796622412860.jpg';
import human from './realm_human_world_1796622413981.jpg';
import hall from './hall_of_fame_1796622413885.jpg';
import studioBlade from './assets/zanpakuto-moon-jade.png';

const tg = () => (window as any).Telegram?.WebApp;
const api = async (path: string, body?: unknown) => {
  const res = await fetch('/bot-api/' + path, {
    method: body ? 'POST' : 'GET', body: body ? JSON.stringify(body) : undefined,
    headers: { Authorization: `tma ${tg()?.initData}`, 'Content-Type': 'application/json' },
  });
  if (!res.ok) throw new Error(String(res.status));
  return res.json();
};
const html = (s: string) => plain(s).replace(/<(?!\/?(b|i|u|s|code)>)[^>]*>/g, '').replace(/<(?!\/?(b|i|u|s|code)>)/g, '&lt;');

const PATHS: Record<string, string> = {
  home: 'M3 11l9-8 9 8M5 10v10h5v-6h4v6h5V10',
  bs: 'M4 4l12 12M20 4L8 16M5 15l4 4M19 15l-4 4M4 20l3-3M20 20l-3-3',
  znp: 'M12 2l2 8 8 2-8 2-2 8-2-8-8-2 8-2z',
  shp: 'M4 10h16l-2-6H6zM5 10v10h14V10M10 20v-5h4v5',
  more: 'M4 6h16M4 12h16M4 18h16',
};
const Icon = ({ n }: { n: string }) => <svg viewBox="0 0 24 24" aria-hidden="true"><path d={PATHS[n]} /></svg>;

export const SenkaApp: React.FC = () => {
  const [me, setMe] = useState<any>(null);
  const [view, setView] = useState('home');
  const [screen, setScreen] = useState<any>(null);
  const [codex, setCodex] = useState<any>(null);
  const [note, setNote] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [studio, setStudio] = useState(false);
  const lock = useRef(false);
  const [social, setSocial] = useState<any>(null);
  const [reveal, setReveal] = useState(false);
  const [muted, setMute] = useState(isMuted());
  const [hub, setHub] = useState<any>(null);
  const [frontier, setFrontier] = useState<any>(null);
  const fa = me?.lang !== 'en';
  const t = (f: string, e: string) => (fa ? f : e);
  const num = (n: number) => Number(n || 0).toLocaleString(fa ? 'fa-IR' : 'en-US');
  const say = (m: string) => { setNote(m); window.setTimeout(() => setNote(''), 3500); };

  const guard = async (job: () => Promise<void>) => {
    if (lock.current) return;
    lock.current = true; setBusy(true);
    try { await job(); setError(''); }
    catch (e) {
      const m = t('ارتباط با ربات برقرار نشد', 'Could not reach the bot') + ` (${(e as Error).message})`;
      setError(m); say(m); play('error');
    } finally { lock.current = false; setBusy(false); }
  };
  const load = () => guard(async () => setMe(await api('me')));
  const act = (body: { entry?: string; data?: string }) => guard(async () => {
    tg()?.HapticFeedback?.impactOccurred?.('light');
    play(view === 'bs' ? 'slash' : 'tap');
    const out = await api('act', body);
    const alert = plain(out.alert).trim();
    if (alert) say(alert);
    else if (out.alert && !out.text) say(t('کمی صبر کن و دوباره بزن', 'Wait a second and retry'));
    if (out.text && body.data?.startsWith('gp:')) { setReveal(true); play('release'); }
    if (out.text) { setScreen(out); window.scrollTo(0, 0); }
    if (body.data) setMe(await api('me'));
  });
  const go = (id: string) => {
    setScreen(null); setView(id); window.scrollTo(0, 0);
    if (['bs'].includes(id)) void act({ entry: id });
  };
  const daily = () => guard(async () => {
    const out = await api('daily', {});
    setMe(out);
    if (out.reward) play('confirm');
    say(out.reward ? t(`${num(out.reward.coins)} سکه گرفتی`, `${num(out.reward.coins)} coins claimed`) : t('پاداش امروز گرفته شده', 'Already claimed today'));
  });
  const openCodex = () => guard(async () => { setCodex(await api('codex')); setScreen(null); setView('codex'); });

  useEffect(() => {
    tg()?.ready?.(); tg()?.expand?.(); tg()?.setHeaderColor?.('#080b09'); tg()?.setBackgroundColor?.('#080b09');
    void load();
  }, []);
  useEffect(() => {
    if (screen || !['znp', 'profile', 'shp'].includes(view)) return;
    api('hub').then(setHub).catch(() => say(t('داده‌ی این صفحه دریافت نشد', 'Could not load this page')));
  }, [view, screen]);
  const loadSocial = () => api('social').then(setSocial).catch(() => say(t('داده‌ی این صفحه دریافت نشد', 'Could not load this page')));
  useEffect(() => { if (view === 'frontier') api('frontier').then(setFrontier).catch(() => say(t('اطلاعات قلمرو دریافت نشد', 'Could not load frontier data'))); }, [view]);
  const runRift = () => guard(async () => {
    const result = await api('frontier/rift', {});
    if (result.status !== 'ok') throw new Error(result.status);
    setMe(await api('me'));
    const battle = await api('act', { entry: 'bs' });
    setView('bs'); setScreen(battle); window.scrollTo(0, 0);
    say(t('شکاف باز شد: ' + result.dungeon + ' · ' + result.affix, 'Rift opened: ' + result.dungeon + ' · ' + result.affix));
  });
  const awakenConvergence = () => guard(async () => {
    const result = await api('frontier/convergence', {});
    if (result.status !== 'ok' && result.status !== 'owned') throw new Error(result.status);
    setMe(await api('me'));
    setFrontier(await api('frontier'));
    say(result.status === 'ok' ? t('همگرایی نهایی فعال شد', 'Final Convergence awakened') : t('قبلاً فعال شده', 'Already awakened'));
  });
  useEffect(() => { if (!screen && ['gld', 'rnk', 'ach'].includes(view)) void loadSocial(); }, [view, screen]);
  useEffect(() => { document.documentElement.lang = fa ? 'fa' : 'en'; document.documentElement.dir = fa ? 'rtl' : 'ltr'; }, [fa]);
  useEffect(() => {
    const back = tg()?.BackButton;
    if (!back) return;
    const onBack = () => (screen && !['bs'].includes(view) ? setScreen(null) : go('home'));
    if (view !== 'home' || screen) back.show(); else back.hide();
    back.onClick(onBack);
    return () => back.offClick(onBack);
  }, [view, screen]);

  if (!me || !me.character) return (
    <div className="splash"><h1>SENKA</h1>
      <p>{!tg()?.initData ? 'این صفحه را از داخل ربات تلگرام باز کن.' : error || (me ? t('اول در ربات /start بزن و کاراکتر بساز.', 'Create a character with /start first.') : 'در حال ورود…')}</p>
      {error && <button onClick={() => void load()}>تلاش دوباره</button>}
    </div>
  );
  const c = me.character;
  const Tile = ({ img, title, sub, onClick }: any) => (
    <button className="tile" style={{ backgroundImage: `url(${img})` }} onClick={onClick} disabled={busy}><b>{title}</b><span>{sub}</span></button>
  );
  const Bar = ({ v, max }: { v: number; max: number }) => <i className="bar"><i style={{ width: `${Math.max(0, Math.min(100, (v / (max || 1)) * 100))}%` }} /></i>;

  return (
    <main className={busy ? 'busy' : ''}>
      {reveal && <button className="reveal" onClick={() => setReveal(false)} onAnimationEnd={(e) => e.animationName === 'gone' && setReveal(false)}><i /><b>{t('احضار', 'Summon')}</b></button>}
      {note && <p className="toast" role="status">{note}</p>}
      {screen ? (
        <section className={view === 'bs' ? 'panel battle' : 'panel'}>
          <button className="link" onClick={() => (['bs'].includes(view) ? go('home') : setScreen(null))}>{t('بازگشت', 'Back')}</button>
          {view === 'bs' && !screen.fight && <div className="banner" style={{ backgroundImage: `url(${arena})` }}><b>{t('میدان نبرد', 'Battlefield')}</b><span>{t('انرژی', 'Energy')} {num(c.energy)} / {num(c.energyMax)} | {t('قدرت', 'Power')} {num(c.power)}</span></div>}
          {screen.fight && ['b', 'a'].map((s) => { const f = screen.fight[s]; return (
            <div className="fighter" key={s}><b>{plain(f.name)}</b><span>HP {num(f.hp)} / {num(f.maxHp)}</span><Bar v={f.hp} max={f.maxHp} />
              <span>RE {num(f.re)} / {num(f.maxRe)}</span><Bar v={f.re} max={f.maxRe} /></div>); })}
          <div className="text" dangerouslySetInnerHTML={{ __html: html(screen.text) }} />
          {screen.rows?.map((row: any[], i: number) => (
            <div className="row" key={i}>{row.map((b, j) => <button key={j} disabled={busy} onClick={() => void act({ data: b.data })}>{plain(b.label)}</button>)}</div>
          ))}
        </section>
      ) : view === 'home' ? (
        <>
          <header style={{ backgroundImage: `url(${hero})` }}>
            <h1>SENKA</h1>
            <div className="who"><b>{c.name}</b><span>{t('سطح', 'Lv.')} {num(c.level)} | {plain(c.raceName)}</span><Bar v={c.xp} max={c.xpNeed} /></div>
            <dl>
              <div><dt>{t('سکه', 'Coins')}</dt><dd>{num(c.coins)}</dd></div>
              <div><dt>{t('انرژی', 'Energy')}</dt><dd>{num(c.energy)} / {num(c.energyMax)}</dd></div>
              <div><dt>{t('قدرت', 'Power')}</dt><dd>{num(c.power)}</dd></div>
            </dl>
          </header>
          <button className="studio-launch" type="button" disabled={busy} onClick={() => setStudio(true)}>
            <span className="studio-launch-copy"><small>{t('سنکا / فورج روح', 'SENKA / SOUL FORGE')}</small><b>{t('استودیوی خلق', 'Creation Studio')}</b><em>{t('زانپاکتو، اسکین و هویتت را طراحی کن', 'Forge your blade, look and legacy')}</em></span>
            <img src={studioBlade} alt="" />
            <span className="studio-launch-enter" aria-hidden="true">↗</span>
          </button>
          <div className="grid">
            <Tile img={arena} title={t('نبرد', 'Battle')} sub={t('ورود به میدان', 'Enter the field')} onClick={() => go('bs')} />
            <Tile img={hueco} title={t('احضار', 'Summon')} sub={t('سرنوشتت را بخوان', 'Call your destiny')} onClick={() => void act({ entry: 'gch' })} />
            <Tile img={human} title={t('کوله', 'Inventory')} sub={t('آیتم‌ها', 'Your items')} onClick={() => go('bag')} />
            <Tile img={shrine} title={t('کاراکتر', 'Profile')} sub={t('وضعیت و آمار', 'Status')} onClick={() => go('profile')} />
            <Tile img={shrine} title={t('دانشنامه', 'Codex')} sub={t('توانایی‌ها', 'Abilities')} onClick={() => void openCodex()} />
            <Tile img={hall} title={t('رتبه‌بندی', 'Rankings')} sub={t('برترین‌ها', 'The strongest')} onClick={() => go('rnk')} />
          </div>
          <button className="daily" disabled={busy || me.dailyDone} onClick={() => void daily()}>{me.dailyDone ? t('پاداش امروز دریافت شد', 'Daily reward claimed') : t('دریافت پاداش روزانه', 'Claim daily reward')}</button>
          <div className="grid three">
            <Tile img={hall} title={t('گیلد', 'Guild')} onClick={() => go('gld')} />
            <Tile img={human} title={t('جهان', 'World')} onClick={() => go('frontier')} />
            <Tile img={arena} title={t('دستاوردها', 'Achievements')} onClick={() => go('ach')} />
          </div>
        </>
      ) : view === 'frontier' ? (
        frontier ? <FrontierView data={frontier} fa={fa} busy={busy} onRun={runRift} onConverge={awakenConvergence} />
          : <section className="panel"><p>{t('در حال دریافت اطلاعات قلمروها…', 'Loading realm data…')}</p><button onClick={() => void api('frontier').then(setFrontier).catch(() => say(t('خطا', 'Error')))}>{t('تلاش دوباره', 'Retry')}</button></section>
      ) : view === 'bag' ? (
        <InventoryView items={me.items} fa={fa} busy={busy} onOpen={(data) => void act({ data })} />
      ) : ['znp', 'profile', 'shp'].includes(view) ? (
        !hub ? <section className="panel"><p>{t('در حال دریافت…', 'Loading…')}</p><button onClick={() => void api('hub').then(setHub).catch(() => say(t('خطا', 'Error')))}>{t('تلاش دوباره', 'Retry')}</button></section>
        : view === 'shp' ? <ShopView hub={hub} coins={c.coins} fa={fa} busy={busy} num={num} onAct={(data) => void act({ data })} />
        : <CharacterView hub={hub} me={me} fa={fa} busy={busy} num={num} onAct={(data) => void act({ data })} />
      ) : ['gld', 'rnk', 'ach'].includes(view) ? (
        social ? <SocialView view={view} data={social} fa={fa} num={num} onGuild={() => void act({ entry: 'gld' })} />
          : <section className="panel"><button onClick={() => void loadSocial()}>{t('تلاش دوباره', 'Retry')}</button></section>
      ) : view === 'codex' && codex ? (
        <section className="panel">{codex.groups.map((g: any) => (
          <details key={g.name}><summary>{plain(g.name)}</summary>{g.cards.map((k: any, i: number) => (
            <article key={i}><b>{plain(k.name)}</b><p>{plain(k.text)}</p><small>{k.tags.map(plain).join(' | ')}</small></article>))}</details>))}</section>
      ) : view === 'more' ? (
        <section className="panel list">
          <button onClick={() => go('profile')}>{t('کاراکتر', 'Profile')}</button>
          <button onClick={() => void openCodex()}>{t('دانشنامه', 'Codex')}</button>
          {c.race === 'fullbringer' && <button onClick={() => void act({ entry: 'xgn' })}>{t('گنگ‌ها', 'Gangs')}</button>}
          <button onClick={() => void act({ entry: 'brk' })}>{t('رنک نبرد', 'Battle rank')}</button>
          <button onClick={() => { setMuted(!muted); setMute(!muted); }}>{muted ? t('صدا: خاموش', 'Sound: off') : t('صدا: روشن', 'Sound: on')}</button>
          <button onClick={() => setStudio(true)}>{t('استودیوی خلق', 'Creation studio')}</button>
        </section>
      ) : <section className="panel"><button onClick={() => void act({ entry: view })}>{t('بارگذاری دوباره', 'Reload')}</button></section>}
      <nav>{[['home', 'خانه', 'Home'], ['bs', 'نبرد', 'Battle'], ['znp', 'زانپاکتو', 'Zanpakuto'], ['shp', 'فروشگاه', 'Shop'], ['more', 'بیشتر', 'More']].map(([id, f, e]) =>
        <button key={id} className={view === id ? 'on' : ''} disabled={busy} onClick={() => go(id)}><Icon n={id} />{t(f, e)}</button>)}</nav>
      {studio && <StudioPanel fa={fa} onClose={() => setStudio(false)} />}
    </main>
  );
};
