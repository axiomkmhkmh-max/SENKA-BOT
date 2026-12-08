import React, { useEffect, useState } from 'react';
import { plain } from './noEmoji.js';

const KANJI: Record<string, string> = { shinigami: '死神', quincy: '滅却師', hollow: '虚', arrancar: '破面', fullbringer: '完現術', human: '人間', visored: '仮面' };
const NAME: Record<string, [string, string]> = {
  shinigami: ['شینیگامی', 'Shinigami'], quincy: ['کوئینسی', 'Quincy'], hollow: ['هالو', 'Hollow'], arrancar: ['آرانکار', 'Arrancar'],
  fullbringer: ['فولبرینگر', 'Fullbringer'], human: ['انسان', 'Human'], visored: ['ویزارد', 'Visored'],
};

// the API marks cooldown / lock / chant with pictographs; turn them into words
const tag = (t: string, fa: boolean) => {
  const rest = plain(t).trim();
  if (t.includes('\u23F3')) return `${fa ? 'بازیابی' : 'CD'} ${rest}`;
  if (t.includes('\u{1F512}')) return `${fa ? 'قفل' : 'Locked'}: ${rest}`;
  if (t.includes('\u{1F4FF}')) return fa ? 'ذکر' : 'Chant';
  return rest;
};

export const Codex: React.FC<{ initData: string }> = ({ initData }) => {
  const fa = document.documentElement.lang !== 'en';
  const [race, setRace] = useState('');
  const [data, setData] = useState<any>(null);
  const [state, setState] = useState<'load' | 'ok' | 'err'>('load');
  const [open, setOpen] = useState('');
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let live = true;
    setState('load');
    fetch(`/bot-api/codex?race=${race}`, { headers: { Authorization: `tma ${initData}` } })
      .then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
      .then((d) => { if (live) { setData(d); setState('ok'); } })
      .catch(() => { if (live) setState('err'); });
    return () => { live = false; };
  }, [race, initData, tick]);

  if (state === 'err') {
    return (
      <div className="note">
        <p>{fa ? 'دانشنامه بارگذاری نشد.' : 'The codex could not be loaded.'}</p>
        <button type="button" className="note-btn" onClick={() => setTick((t) => t + 1)}>{fa ? 'تلاش دوباره' : 'Try again'}</button>
      </div>
    );
  }
  if (!data) return <div className="skel"><i /><i /><i /><i /></div>;

  return (
    <div className="cx">
      <div className="cx-races">
        {data.races.map((r: string) => (
          <button key={r} type="button" className="cx-chip" aria-pressed={r === data.race} onClick={() => { setRace(r); setOpen(''); }}>
            <b aria-hidden="true">{KANJI[r] || ''}</b><span>{NAME[r] ? NAME[r][fa ? 0 : 1] : r}</span>
          </button>
        ))}
      </div>
      {state === 'load' && <div className="skel"><i /><i /></div>}
      {state === 'ok' && data.groups.map((g: any) => {
        const name = plain(g.name).trim();
        const on = open === g.name;
        return (
          <div key={g.name} className="cx-group">
            <button type="button" className="cx-head" aria-expanded={on} onClick={() => setOpen(on ? '' : g.name)}>
              <span>{name}</span><em>{g.cards.length}</em>
            </button>
            <div className="cx-body" data-open={on}>
              <div>
                {g.cards.map((c: any) => (
                  <article key={c.name} className="cx-card">
                    <strong>{plain(c.name).trim()}</strong>
                    <p>{plain(c.text)}</p>
                    {c.tags.length > 0 && <div>{c.tags.map((t: string) => <small key={t}>{tag(t, fa)}</small>)}</div>}
                  </article>
                ))}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
};
