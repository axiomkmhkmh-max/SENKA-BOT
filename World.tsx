import React, { useEffect, useRef, useState } from 'react';

import { SummonReveal } from './Spectacle.js';
import { isMuted, play, setMuted } from './sfx.js';

const tg = () => (window as any).Telegram?.WebApp;
const buzz = (style: 'light' | 'heavy') => tg()?.HapticFeedback?.impactOccurred?.(style);

const Gate: React.FC = () => {
  const [phase, setPhase] = useState<'idle' | 'strike' | 'cut' | 'gone'>('idle');
  const fa = (tg()?.initDataUnsafe?.user?.language_code || 'fa') === 'fa';
  const strike = () => {
    if (phase !== 'idle') return;
    play('clash');
    setPhase('strike');
    window.setTimeout(() => buzz('heavy'), 200);
    window.setTimeout(() => setPhase('cut'), 1000);
    window.setTimeout(() => setPhase('gone'), 1700);
  };
  if (phase === 'gone') return null;
  return (
    <button type="button" className={`gate ${phase}`} onClick={strike}>
      <span className="half top" /><span className="half bottom" />
      <span className="blade one" /><span className="blade two" />
      <span className="spark">{Array.from({ length: 14 }, (_, i) => (
        <i key={i} style={{ '--a': `${i * 26}deg`, '--d': `${90 + (i % 4) * 40}px` } as React.CSSProperties} />
      ))}</span>
      <span className="gate-text">
        <b>SENKA</b>
        <small>{fa ? 'برای کشیدن شمشیر لمس کن' : 'Tap to draw your blade'}</small>
      </span>
    </button>
  );
};

// faint rising reishi motes
const Ambience: React.FC = () => {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current!, x = c.getContext('2d')!;
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    let w = 0, h = 0, raf = 0;
    const size = () => { w = c.width = innerWidth; h = c.height = innerHeight; };
    size(); addEventListener('resize', size);
    const make = (n: number) => Array.from({ length: n }, () => ({ x: Math.random(), y: Math.random(), s: 0.4 + Math.random(), p: Math.random() * 9 }));
    const motes = make(28);
    const draw = (t: number) => {
      x.clearRect(0, 0, w, h);
      for (const m of motes) {
        const y = (((m.y - t * 0.00003 * m.s) % 1) + 1) % 1;
        x.fillStyle = m.p > 4.5 ? '#46d9ff88' : '#ff4d6688';
        x.beginPath(); x.arc(m.x * w + Math.sin(t / 900 + m.p) * 12, y * h, m.s * 1.6, 0, 7); x.fill();
      }
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => { cancelAnimationFrame(raf); removeEventListener('resize', size); };
  }, []);
  return <canvas ref={ref} className="ambience" aria-hidden="true" />;
};

export interface Cast { glyph: string; name: string; hue: number }

const CutIn: React.FC = () => {
  const [cast, setCast] = useState<(Cast & { id: number }) | null>(null);
  useEffect(() => {
    let timer = 0;
    const on = (e: Event) => {
      const d = (e as CustomEvent<Cast>).detail;
      buzz(d.glyph === '卍' ? 'heavy' : 'light');
      play(d.glyph === '卍' ? 'release' : d.glyph === '破' || d.glyph === '縛' || d.glyph === '詠' ? 'spell' : 'slash');
      setCast({ ...d, id: Date.now() });
      clearTimeout(timer);
      timer = window.setTimeout(() => setCast(null), d.glyph === '卍' ? 1600 : 800);
    };
    addEventListener('senka-cast', on);
    return () => removeEventListener('senka-cast', on);
  }, []);
  if (!cast) return null;
  return (
    <div key={cast.id} className={`cutin ${cast.glyph === '卍' ? 'release' : ''}`} style={{ '--h': cast.hue } as React.CSSProperties}>
      <div><b>{cast.glyph === '卍' ? '卍解' : cast.glyph}</b><strong>{cast.name}</strong></div>
    </div>
  );
};

const Mute: React.FC = () => {
  const [off, setOff] = useState(isMuted());
  return (
    <button type="button" className="mute" aria-label="Sound" aria-pressed={!off}
      onClick={() => { setMuted(!off); setOff(!off); }}>
      {off ? '🔇' : '🔊'}
    </button>
  );
};

export const World: React.FC = () => (<><Ambience /><CutIn /><Mute /><SummonReveal /><Gate /></>);
