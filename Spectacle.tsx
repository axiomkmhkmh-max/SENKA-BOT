import React, { useEffect, useRef, useState } from 'react';
import { play } from './sfx.js';

// flying damage/heal numbers and screen shake whenever HP changes
export const HitFx: React.FC<{ sid: string; mine: number; foe: number }> = ({ sid, mine, foe }) => {
  const prev = useRef({ sid, mine, foe });
  const [hits, setHits] = useState<Array<{ id: string; v: number; me: boolean }>>([]);
  useEffect(() => {
    const p = prev.current;
    prev.current = { sid, mine, foe };
    if (p.sid !== sid) return;
    const next = [{ me: false, v: foe - p.foe }, { me: true, v: mine - p.mine }]
      .filter((h) => h.v !== 0)
      .map((h) => ({ ...h, id: `${Date.now()}${h.me}` }));
    if (!next.length) return;
    setHits(next);
    if (next.some((h) => h.v < 0)) {
      document.querySelector('main')?.animate(
        [0, -12, 10, -7, 4, 0].map((x) => ({ translate: `${x}px ${-x / 2}px` })), { duration: 380 });
    }
    const t = window.setTimeout(() => setHits([]), 1400);
    return () => clearTimeout(t);
  }, [sid, mine, foe]);
  return (
    <>
      {hits.map((h) => (
        <b key={h.id} className={`hit ${h.me ? 'me' : ''} ${h.v > 0 ? 'heal' : ''}`}>{h.v > 0 ? '+' : ''}{h.v}</b>
      ))}
    </>
  );
};

export interface Pull { char: { name_en: string; name_fa?: string; rarity: string } }
const HUE: Record<string, number> = { Common: 220, Uncommon: 140, Rare: 200, Epic: 280, Legendary: 42, Mythic: 350 };

export const SummonReveal: React.FC = () => {
  const [pulls, setPulls] = useState<Pull[] | null>(null);
  const [open, setOpen] = useState<number[]>([]);
  useEffect(() => {
    const on = (e: Event) => { setOpen([]); setPulls((e as CustomEvent<Pull[]>).detail); play('gate'); };
    addEventListener('senka-summon', on);
    return () => removeEventListener('senka-summon', on);
  }, []);
  if (!pulls) return null;
  const fa = document.documentElement.lang === 'fa';
  const flip = (i: number) => {
    if (open.includes(i)) return;
    play(['Legendary', 'Mythic'].includes(pulls[i].char.rarity) ? 'release' : 'slash');
    setOpen((o) => [...o, i]);
  };
  const done = open.length === pulls.length;
  return (
    <div className="summon" role="dialog" aria-modal="true">
      <h2>{fa ? 'احضار روح' : 'Soul Summon'}</h2>
      <div className="summon-grid">
        {pulls.map((p, i) => (
          <button key={i} type="button" className={`soul ${open.includes(i) ? 'up' : ''}`} onClick={() => flip(i)}
            style={{ '--h': HUE[p.char.rarity] ?? 220 } as React.CSSProperties}>
            <span className="back">魂</span>
            <span className="front">
              <strong>{fa && p.char.name_fa ? p.char.name_fa : p.char.name_en}</strong>
              <small>{p.char.rarity}</small>
            </span>
          </button>
        ))}
      </div>
      <button type="button" className="summon-done" onClick={() => (done ? setPulls(null) : setOpen(pulls.map((_, i) => i)))}>
        {done ? (fa ? 'ادامه' : 'Continue') : (fa ? 'باز کردن همه' : 'Reveal all')}
      </button>
    </div>
  );
};
