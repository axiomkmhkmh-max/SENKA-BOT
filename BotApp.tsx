import React, { useEffect, useState } from 'react';
import { BotPlay } from './BotPlay.js';
import { Lobby } from './Lobby.js';
import { StudioPanel } from './StudioPanel.js';
import { fmtNum } from './i18n.js';
import { play } from './sfx.js';

const tg = () => (window as any).Telegram?.WebApp;

export const BotApp: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [studioOpen, setStudioOpen] = useState(false);

  const load = async (path: string, method = 'GET') => {
    setBusy(true);
    try {
      const res = await fetch(path, { method, headers: { Authorization: `tma ${tg().initData}` } });
      if (!res.ok) throw new Error(String(res.status));
      const json = await res.json();
      setData(json);
      setError('');
      return json;
    } catch (e) {
      setError(`خطا در ارتباط با ربات (${(e as Error).message})`);
      return null;
    } finally {
      setBusy(false);
    }
  };
  useEffect(() => { tg()?.ready(); tg()?.expand(); tg()?.disableVerticalSwipes?.(); void load('/bot-api/me'); }, []);

  const lang: 'fa' | 'en' = data?.lang === 'en' ? 'en' : 'fa';
  const fa = lang === 'fa';
  useEffect(() => { document.documentElement.lang = lang; document.documentElement.dir = lang === 'fa' ? 'rtl' : 'ltr'; }, [lang]);

  const flash = (m: string) => { setNotice(m); window.setTimeout(() => setNotice(''), 3600); };
  const claim = async () => {
    const out = await load('/bot-api/daily', 'POST');
    if (!out) { play('error'); return; }
    if (out.reward) {
      play('confirm');
      flash(fa
        ? `پاداش روزانه: ${fmtNum(out.reward.coins, lang)} سکه، روز ${fmtNum(out.reward.streak, lang)} پیاپی`
        : `Daily reward: ${fmtNum(out.reward.coins, lang)} coins, ${fmtNum(out.reward.streak, lang)}-day streak`);
    } else {
      flash(fa ? 'پاداش امروز را قبلاً گرفته‌ای' : 'You already claimed today');
    }
  };

  if (!data) {
    return (
      <div className="splash">
        <b>SENKA</b>
        {error
          ? <><p>{error}</p><button type="button" className="note-btn" onClick={() => void load('/bot-api/me')}>تلاش دوباره</button></>
          : <i aria-hidden="true" />}
      </div>
    );
  }
  const c = data.character;
  if (!c) return <p className="bot-msg">{fa ? 'اول توی ربات /start بزن و کاراکترت رو بساز.' : 'Create your character in the bot with /start first.'}</p>;

  return (
    <>
      {(error || notice) && <p className="lb-toast" role="status">{error || notice}</p>}
      <Lobby data={data} lang={lang} initData={tg().initData} busy={busy} onDaily={() => void claim()} />
      <BotPlay lobby initData={tg().initData} onChange={() => void load('/bot-api/me')} />
      <button type="button" onClick={() => setStudioOpen(true)}
        style={{ display: 'block', margin: '16px auto', background: '#171A20', color: '#C2B49A', border: '1px solid #777A66', borderRadius: 3, padding: '12px 20px', letterSpacing: 2, fontSize: 13 }}>
        {fa ? 'استودیوی خلق' : 'CREATION STUDIO'}
      </button>
      {studioOpen && <StudioPanel fa={fa} onClose={() => setStudioOpen(false)} />}
    </>
  );
};
