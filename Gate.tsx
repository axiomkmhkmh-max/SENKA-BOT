import React, { useState } from 'react';
import { play } from './sfx.js';

const tg = () => (window as any).Telegram?.WebApp;
const buzz = (s: 'light' | 'heavy') => tg()?.HapticFeedback?.impactOccurred?.(s);

// entrance: a katana leaves its saya, then one diagonal cut splits the screen
export const Gate: React.FC = () => {
  const [phase, setPhase] = useState<'idle' | 'draw' | 'cut' | 'gone'>('idle');
  const fa = (tg()?.initDataUnsafe?.user?.language_code || 'fa') === 'fa';
  const go = () => {
    if (phase !== 'idle') return;
    setPhase('draw'); play('gate');
    window.setTimeout(() => { buzz('heavy'); play('slash'); setPhase('cut'); }, 1000);
    window.setTimeout(() => setPhase('gone'), 1800);
  };
  if (phase === 'gone') return null;
  return (
    <button type="button" className={`kg ${phase}`} onClick={go} aria-label="SENKA">
      {(['top', 'bottom'] as const).map((p) => <span key={p} className={`kg-half ${p}`}><i>斬</i></span>)}
      <svg className="kg-sword" viewBox="0 0 600 70" aria-hidden="true">
        <defs>
          <linearGradient id="kst" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#fff" /><stop offset=".45" stopColor="#cfd5dd" />
            <stop offset=".5" stopColor="#6b7480" /><stop offset="1" stopColor="#2a2f38" />
          </linearGradient>
          <pattern id="kwrap" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="14" height="14" fill="#0c0c0f" /><rect width="14" height="3" fill="#d4182a" /><rect width="3" height="14" fill="#d4182a" />
          </pattern>
        </defs>
        <path d="M150 27H575L596 33L575 38H150Z" fill="url(#kst)" />
        <path d="M156 33.5C230 31 300 36 380 33S520 33 572 34" stroke="#fff" strokeOpacity=".75" strokeWidth="1.4" fill="none" />
        <rect className="kg-sheen" x="150" y="27" width="46" height="11" fill="#fff" />
        <rect x="20" y="23" width="118" height="19" rx="5" fill="url(#kwrap)" />
        <rect x="8" y="21" width="16" height="23" rx="4" fill="#d4182a" />
        <ellipse cx="144" cy="32.5" rx="7" ry="20" fill="#0c0c0f" /><ellipse cx="144" cy="32.5" rx="3" ry="14" fill="#d4182a" />
        <g className="kg-saya">
          <path d="M160 22H590Q600 32.5 590 43H160Z" fill="#0b0b0e" />
          <rect x="160" y="22" width="9" height="21" fill="#d4182a" />
          <path d="M174 26H585" stroke="#fff" strokeOpacity=".16" strokeWidth="2" />
        </g>
      </svg>
      <svg className="kg-cut" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        <line x1="-2" y1="66" x2="102" y2="34" pathLength="1" />
      </svg>
      <span className="kg-text">
        <b>SENKA</b>
        <small>{fa ? 'برای کشیدن کاتانا لمس کن' : 'Tap to draw the katana'}</small>
      </span>
    </button>
  );
};
