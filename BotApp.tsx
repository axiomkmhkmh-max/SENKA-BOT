import React, { useEffect, useState } from 'react';
import { BotPlay } from './BotPlay.js';
import { Lobby } from './Lobby.js';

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
  useEffect(() => { tg()?.ready(); tg()?.expand(); tg()?.disableVerticalSwipes?.(); void load('/bot-api/me'); }, []);

  const lang: 'fa' | 'en' = data?.lang === 'en' ? 'en' : 'fa';
  useEffect(() => { document.documentElement.lang = lang; document.documentElement.dir = lang === 'fa' ? 'rtl' : 'ltr'; }, [lang]);

  if (!data) return <p className="bot-msg">{error || '…'}</p>;
  const c = data.character;
  if (!c) return <p className="bot-msg">{lang === 'fa' ? 'اول توی ربات /start بزن و کاراکترت رو بساز.' : 'Create your character in the bot with /start first.'}</p>;

  return (
    <>
      {error && <p className="lb-toast">{error}</p>}
      <Lobby data={data} lang={lang} initData={tg().initData} busy={busy} onDaily={() => load('/bot-api/daily', 'POST')} />
      <BotPlay lobby initData={tg().initData} onChange={() => load('/bot-api/me')} />
    </>
  );
};
