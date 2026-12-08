import React, { useState } from 'react';
import { plain } from './noEmoji.js';

type P = { hub: any; fa: boolean; busy: boolean; num: (n: number) => string; onAct: (data: string) => void };
const Stats = ({ s }: { s: object }) => <>{Object.entries(s).map(([k, v]) => <p className="stat" key={k}><span>{k}</span><b>{String(v)}</b></p>)}</>;

export const CharacterView: React.FC<P & { me: any }> = ({ hub, me, fa, busy, num, onAct }) => {
  const c = me.character, b = hub.blade;
  const t = (f: string, e: string) => (fa ? f : e);
  return (
    <section className="panel">
      <h2>{c.name}</h2>
      <small>{plain(c.raceName)} | {t('سطح', 'Level')} {num(c.level)} | {t('قدرت', 'Power')} {num(c.power)}</small>
      {b ? (
        <div className="blade">
          <h3>{plain(b.name) === '-' ? t('تیغه‌ای انتخاب نشده', 'No blade chosen') : plain(b.name)}</h3>
          <p>{t('پیوند', 'Bond')}: {num(b.bond)}</p>
          <div className="forms">{[['شیکای', 'Shikai', b.shikai], ['بانکای', 'Bankai', b.bankai]].map(([f, e, on]) =>
            <span key={String(e)} className={on ? 'on' : ''}>{t(String(f), String(e))}: {on ? t('بیدار', 'Awake') : t('قفل', 'Locked')}</span>)}</div>
          <div className="row">
            <button disabled={busy} onClick={() => onAct(b.train)}>{t('تمرین', 'Train')}</button>
            <button disabled={busy} onClick={() => onAct(b.abilities)}>{t('توانایی‌ها', 'Abilities')}</button>
          </div>
          <div className="row">
            <button disabled={busy} onClick={() => onAct(b.panel)}>{t('رهاسازی و جزئیات', 'Release and details')}</button>
            <button disabled={busy} onClick={() => onAct(b.choose)}>{t('انتخاب تیغه', 'Choose blade')}</button>
          </div>
        </div>
      ) : <p>{t('زانپاکتو مخصوص شینیگامی و ویزورد است.', 'Zanpakuto is for Shinigami and Visored.')}</p>}
      <h3>{t('تجهیزات', 'Equipment')}</h3>
      {!hub.gear.length && <p>{t('هنوز چیزی تجهیز نکرده‌ای. از کوله انتخاب کن.', 'Nothing equipped yet.')}</p>}
      {hub.gear.map((g: any) => <details key={g.id} className="item"><summary><b>{plain(g.name)}</b><small>{g.rarity}</small></summary><p>{plain(g.desc)}</p><Stats s={g.stats} /></details>)}
      <h3>{t('آمار', 'Attributes')}</h3>
      <Stats s={c.stats} />
    </section>
  );
};

export const ShopView: React.FC<P & { coins: number }> = ({ hub, coins, fa, busy, num, onAct }) => {
  const [confirm, setConfirm] = useState('');
  const t = (f: string, e: string) => (fa ? f : e);
  return (
    <section className="panel">
      <h2>{t('فروشگاه اوراهارا', 'Urahara Shop')}</h2>
      <small>{t('موجودی', 'Balance')}: {num(coins)} {t('سکه', 'coins')}</small>
      {!hub.shop.length && <p>{t('امروز چیزی برای فروش نیست.', 'Nothing for sale today.')}</p>}
      {hub.shop.map((i: any) => (
        <details key={i.id} className="item">
          <summary><b>{plain(i.name)}</b><small>{num(i.price)}</small></summary>
          <p>{plain(i.desc)}</p><Stats s={i.stats} />
          {confirm === i.id ? (
            <div className="row">
              <button className="primary" disabled={busy} onClick={() => { setConfirm(''); onAct(i.buy); }}>{t('تأیید خرید', 'Confirm')}</button>
              <button onClick={() => setConfirm('')}>{t('انصراف', 'Cancel')}</button>
            </div>
          ) : <button disabled={coins < i.price} onClick={() => setConfirm(i.id)}>{coins < i.price ? t('سکه کافی نیست', 'Not enough coins') : t('خرید', 'Buy')}</button>}
        </details>
      ))}
    </section>
  );
};
