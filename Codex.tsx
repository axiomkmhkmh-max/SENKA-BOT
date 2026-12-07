import React, { useEffect, useState } from 'react';

const RACE: Record<string, string> = { shinigami: '死神', quincy: '滅却師', hollow: '虚', arrancar: '破面', fullbringer: '完現術', human: '人間', visored: '仮面' };

export const Codex: React.FC<{ initData: string }> = ({ initData }) => {
  const [race, setRace] = useState('');
  const [data, setData] = useState<any>(null);
  const [open, setOpen] = useState('');
  useEffect(() => {
    fetch(`/bot-api/codex?race=${race}`, { headers: { Authorization: `tma ${initData}` } })
      .then((r) => (r.ok ? r.json() : null)).then(setData).catch(() => setData(null));
  }, [race, initData]);
  if (!data) return null;
  return (
    <section className="play codex">
      <h2 className="bot-title"><b aria-hidden="true">技</b>دانشنامه‌ی ابیلیتی‌ها</h2>
      <div className="codex-races">
        {data.races.map((r: string) => (
          <button key={r} type="button" aria-pressed={r === data.race} onClick={() => { setRace(r); setOpen(''); }}>{RACE[r] || r}</button>
        ))}
      </div>
      {data.groups.map((g: any) => (
        <div key={g.name} className="codex-group">
          <button type="button" className="codex-head" aria-expanded={open === g.name}
            onClick={() => setOpen(open === g.name ? '' : g.name)}>
            <span>{g.name}</span><em>{g.cards.length}</em>
          </button>
          <div className="codex-body" data-open={open === g.name}>
            <div>
              {g.cards.map((c: any) => (
                <article key={c.name} className="codex-card">
                  <strong>{c.name}</strong>
                  <p>{c.text}</p>
                  <div>{c.tags.map((t: string) => <small key={t}>{t}</small>)}</div>
                </article>
              ))}
            </div>
          </div>
        </div>
      ))}
    </section>
  );
};
