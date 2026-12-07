import React, { useEffect, useRef, useState } from 'react';

import { SummonReveal } from './Spectacle.js';
import { isMuted, play, setMuted } from './sfx.js';

const tg = () => (window as any).Telegram?.WebApp;
const buzz = (style: 'light' | 'heavy') => tg()?.HapticFeedback?.impactOccurred?.(style);

const Gate: React.FC = () => {
  const [phase, setPhase] = useState<'shut' | 'open' | 'gone'>('shut');
  const fa = (tg()?.initDataUnsafe?.user?.language_code || 'fa') === 'fa';
  const open = () => { buzz('heavy'); play('gate'); setPhase('open'); window.setTimeout(() => setPhase('gone'), 1300); };
  if (phase === 'gone') return null;
  return (
    <button type="button" className={`gate ${phase}`} onClick={() => phase === 'shut' && open()}>
      <span className="door left" /><span className="door right" />
      <span className="gate-text">
        <b>穿界門</b>
        <strong>{fa ? 'دروازه‌ی سنکای‌مون' : 'Senkaimon'}</strong>
        <small>{fa ? 'برای ورود به جامعه‌ی ارواح لمس کن' : 'Tap to enter Soul Society'}</small>
      </span>
    </button>
  );
};

// rising reishi motes and black butterflies
const Ambience: React.FC = () => {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current!, x = c.getContext('2d')!;
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    let w = 0, h = 0, raf = 0;
    const size = () => { w = c.width = innerWidth; h = c.height = innerHeight; };
    size(); addEventListener('resize', size);
    const make = (n: number) => Array.from({ length: n }, () => ({ x: Math.random(), y: Math.random(), s: 0.4 + Math.random(), p: Math.random() * 9 }));
    const motes = make(45), flies = make(4);
    const draw = (t: number) => {
      x.clearRect(0, 0, w, h);
      for (const m of motes) {
        const y = (((m.y - t * 0.00003 * m.s) % 1) + 1) % 1;
        x.fillStyle = m.p > 4.5 ? '#46d9ff88' : '#ff4d6688';
        x.beginPath(); x.arc(m.x * w + Math.sin(t / 900 + m.p) * 12, y * h, m.s * 1.6, 0, 7); x.fill();
      }
      for (const f of flies) {
        const flap = Math.abs(Math.sin(t / 110 + f.p)) * 0.8 + 0.2;
        x.save();
        x.translate((((f.x + t * 0.000025 * f.s) % 1.2) - 0.1) * w, f.y * h + Math.sin(t / 700 + f.p) * 40);
        x.scale(f.s, f.s); x.rotate(0.4);
        x.fillStyle = '#000'; x.shadowColor = '#c04dff'; x.shadowBlur = 14;
        for (const side of [-1, 1]) {
          x.beginPath();
          x.ellipse(side * 7 * flap, -4, 8 * flap, 6, side * -0.6, 0, 7);
          x.ellipse(side * 5 * flap, 5, 5 * flap, 4, side * 0.6, 0, 7);
          x.fill();
        }
        x.restore();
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
