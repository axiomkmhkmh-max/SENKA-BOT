import React, { useEffect, useState } from 'react';
import { BotPlay } from './BotPlay.js';
import { Codex } from './Codex.js';
import { Hero } from './Hero.js';
import { COPY, fmtNum } from './i18n.js';

const tg = () => (window as any).Telegram?.WebApp;

export const BotApp: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = async (path: string, method = 'GET') => {
    setBusy(true);
    try {
      const res = await fetch(path, { method, headers: { Authorization: `tma ${tg().initData}` } });
      if (!res.ok) throw new Error(String(res.status));
      setData(await res.json());
      setError('');
    } catch (e) {
      setError(`خطا در ارتباط با ربات (${(e as Error).message})`);
    } finally {
      setBusy(false);
    }
  };
  useEffect(() => { tg()?.ready(); tg()?.expand(); void load('/bot-api/me'); }, []);

  const lang: 'fa' | 'en' = data?.lang === 'en' ? 'en' : 'fa';
  useEffect(() => { document.documentElement.lang = lang; document.documentElement.dir = lang === 'fa' ? 'rtl' : 'ltr'; }, [lang]);

  if (!data) return <p className="bot-msg">{error || '…'}</p>;
  const c = data.character;
  if (!c) return <p className="bot-msg">{lang === 'fa' ? 'اول توی ربات /start بزن و کاراکترت رو بساز.' : 'Create your character in the bot with /start first.'}</p>;

  const state: any = {
    character: c,
    derived: { ...c, title: '', rank: '', location: { fa: c.weapon || '', en: c.weapon || '' },
      hp: 0, reiatsu: 0, energy: { en: c.energy, max: c.energyMax } },
  };
  return (
    <main>
      {error && <p className="bot-msg">{error}</p>}
      <Hero realOnly state={state} lang={lang} copy={COPY[lang]} busy={busy} dailyDone={data.dailyDone}
        onBattle={() => {}} onExplore={() => {}} onDaily={() => load('/bot-api/daily', 'POST')} />
      <BotPlay initData={tg().initData} onChange={() => load('/bot-api/me')} />
      <Codex initData={tg().initData} />
      <h2 className="bot-title">{lang === 'fa' ? 'ویژگی‌ها' : 'Stats'}</h2>
      <div className="bot-grid">
        {Object.entries(c.stats as Record<string, number>).map(([k, v]) => (
          <div key={k}><strong>{fmtNum(Math.round(v), lang)}</strong><span>{k}</span></div>
        ))}
      </div>
      <h2 className="bot-title">{lang === 'fa' ? 'کوله' : 'Bag'}</h2>
      <div className="bot-grid">
        {data.items.map((i: any) => (
          <div key={i.id}><strong>×{fmtNum(i.qty, lang)}</strong><span>{i.name}</span></div>
        ))}
      </div>
    </main>
  );
};
