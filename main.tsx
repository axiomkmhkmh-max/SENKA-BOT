import React from 'react';
import ReactDOM from 'react-dom/client';
import { SenkaApp } from './SenkaApp.js';
import { SenkaGate } from './SenkaGate.js';
import './senka.css';

// tilt the pressed slab toward the finger
document.addEventListener('pointerdown', (e) => {
  const el = (e.target as Element).closest<HTMLElement>('.tile,.daily,.panel button');
  if (!el) return;
  const r = el.getBoundingClientRect();
  el.style.setProperty('--ry', `${((e.clientX - r.left) / r.width - 0.5) * 12}deg`);
  el.style.setProperty('--rx', `${(0.5 - (e.clientY - r.top) / r.height) * 12}deg`);
});

ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><SenkaApp /><SenkaGate /></React.StrictMode>);
