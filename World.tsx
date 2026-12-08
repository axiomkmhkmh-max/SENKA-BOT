import React, { useEffect, useRef, useState } from 'react';

import { SummonReveal } from './Spectacle.js';
import { Gate } from './Gate.js';
import { Volume2, VolumeX } from 'lucide-react';
import { isMuted, play, setMuted } from './sfx.js';

const tg = () => (window as any).Telegram?.WebApp;
const buzz = (style: 'light' | 'heavy') => tg()?.HapticFeedback?.impactOccurred?.(style);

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
        x.fillStyle = m.p > 4.5 ? '#ff7a1a55' : '#e3b95a55';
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
      onClick={() => { const next = !off; setMuted(next); setOff(next); if (!next) play('tap'); }}>
      {off ? <VolumeX /> : <Volume2 />}
    </button>
  );
};

export const World: React.FC = () => (<><Ambience /><CutIn /><Mute /><SummonReveal /><Gate /></>);
