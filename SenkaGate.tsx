import React, { useState } from 'react';
import { play } from './sfx.js';

const tg = () => (window as any).Telegram?.WebApp;

// one door leaf: lacquered wood, metal bands, studs and half of the central seal
const Leaf = ({ side }: { side: 'l' | 'r' }) => (
  <svg className={`leaf ${side}`} viewBox="0 0 200 600" preserveAspectRatio="none" aria-hidden="true">
    <defs>
      <linearGradient id={`wood-${side}`} x1="0" x2="1"><stop offset="0" stopColor="#08080a" /><stop offset=".5" stopColor="#25272d" /><stop offset="1" stopColor="#0d0e11" /></linearGradient>
      <linearGradient id={`metal-${side}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#f1f2f5" /><stop offset=".45" stopColor="#7b8089" /><stop offset="1" stopColor="#2e3036" /></linearGradient>
    </defs>
    <rect width="200" height="600" fill={`url(#wood-${side})`} />
    {[28, 66, 104, 142, 180].map((x) => <path key={x} d={`M${x} 0V600`} stroke="#000" strokeWidth="3" opacity=".6" />)}
    {[60, 180, 420, 540].map((y) => (
      <g key={y}><rect y={y - 11} width="200" height="22" fill={`url(#metal-${side})`} />
        {[18, 58, 98, 138, 178].map((x) => <circle key={x} cx={x} cy={y} r="5" fill="#d9dbe0" stroke="#222" />)}</g>
    ))}
    <g transform={`translate(${side === 'l' ? 200 : 0} 300)`} fill="none" stroke={`url(#metal-${side})`}>
      <circle r="92" strokeWidth="10" /><circle r="68" strokeWidth="2" />
      {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => <path key={a} d="M0 -64L9 -20L0 0L-9 -20Z" fill="#c9ccd3" transform={`rotate(${a})`} />)}
    </g>
  </svg>
);

export const SenkaGate: React.FC = () => {
  const [state, setState] = useState<'shut' | 'open' | 'gone'>('shut');
  if (state === 'gone') return null;
  const open = () => {
    if (state !== 'shut') return;
    setState('open');
    play('gate');
    tg()?.HapticFeedback?.impactOccurred?.('heavy');
    window.setTimeout(() => setState('gone'), 2100);
  };
  return (
    <button type="button" dir="ltr" className={`gate ${state}`} onClick={open} aria-label="باز کردن دروازه">
      <span className="world">
        <span className="light" />
        <Leaf side="l" /><Leaf side="r" />
        <span className="roof" /><span className="floor" />
      </span>
      <span className="title"><b>SENKA</b><span dir="rtl">برای گشودن دروازه لمس کن</span></span>
    </button>
  );
};
