import React, { useState } from 'react';
import { plain } from './noEmoji.js';

type P = { view: string; data: any; fa: boolean; num: (n: number) => string; onGuild: () => void };
export const SocialView: React.FC<P> = ({ view, data, fa, num, onGuild }) => {
  const [tab, setTab] = useState('level');
  const t = (f: string, e: string) => (fa ? f : e);
  const list = (rows: any[]) => rows.length
    ? <ol>{rows.map((r, i) => <li key={i} className={r.me ? 'mine' : ''}><span>{num(i + 1)}</span><b>{plain(r.name)}</b><em>{num(r.value)}</em></li>)}</ol>
    : <p>{t('هنوز رکوردی ثبت نشده.', 'No records yet.')}</p>;

  if (view === 'ach') return (
    <section className="panel">
      <h2>{t('دستاوردها', 'Achievements')}</h2>
      <small>{num(data.achievements.filter((a: any) => a.have >= a.need).length)} / {num(data.achievements.length)}</small>
      {data.achievements.map((a: any, i: number) => (
        <div key={i} className={a.have >= a.need ? 'ach done' : 'ach'}>
          <b>{plain(a.name)}</b><small>{num(a.have)} / {num(a.need)}</small>
          <i className="bar"><i style={{ width: `${(a.have / a.need) * 100}%` }} /></i>
        </div>))}
    </section>
  );
  if (view === 'gld') return (
    <section className="panel">
      <h2>{data.guild ? plain(data.guild.name) : t('هنوز گیلدی نداری', 'No guild yet')}</h2>
      {data.guild && <small>{t('اعضا', 'Members')}: {num(data.guild.members)} | {t('خزانه', 'Bank')}: {num(data.guild.bank)}</small>}
      <button className="primary" onClick={onGuild}>{data.guild ? t('مدیریت و فعالیت‌های گیلد', 'Guild activities') : t('پیوستن یا ساخت گیلد', 'Join or create')}</button>
      {data.guild && list(data.guild.list)}
    </section>
  );
  return (
    <section className="panel">
      <h2>{t('رتبه‌بندی', 'Rankings')}</h2>
      <div className="chips">{[['level', 'سطح', 'Level'], ['rating', 'دوئل', 'PvP'], ['guilds', 'گیلدها', 'Guilds']].map(([k, f, e]) =>
        <button key={k} className={tab === k ? 'on' : ''} onClick={() => setTab(k)}>{t(f, e)}</button>)}</div>
      {list(data[tab])}
    </section>
  );
};
