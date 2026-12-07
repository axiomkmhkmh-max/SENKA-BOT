import React, { useState } from 'react';

export interface Ability { key: string; name: string; note?: string; glyph: string; disabled?: boolean; use: () => void }
export interface AbilityGroup { id: string; label: string; glyph: string; hue: number; cards: Ability[] }

const tilt = (e: React.PointerEvent<HTMLButtonElement>) => {
  const r = e.currentTarget.getBoundingClientRect();
  e.currentTarget.style.setProperty('--ry', `${((e.clientX - r.left) / r.width - 0.5) * 28}deg`);
  e.currentTarget.style.setProperty('--rx', `${(0.5 - (e.clientY - r.top) / r.height) * 28}deg`);
};
const flat = (e: React.PointerEvent<HTMLButtonElement>) => {
  e.currentTarget.style.removeProperty('--rx');
  e.currentTarget.style.removeProperty('--ry');
};

export const AbilityDeck: React.FC<{ groups: AbilityGroup[]; cinematic?: boolean }> = ({ groups, cinematic }) => {
  const [id, setId] = useState(groups[0]?.id);
  const group = groups.find((g) => g.id === id) || groups[0];

  return (
    <div className="deck" style={{ '--h': group.hue } as React.CSSProperties}>
      <div className="deck-tabs">
        {groups.map((g) => (
          <button key={g.id} type="button" aria-pressed={g.id === group.id} onClick={() => setId(g.id)}
            style={{ '--h': g.hue } as React.CSSProperties}>
            <b aria-hidden="true">{g.glyph}</b>
            <span>{g.label}</span>
          </button>
        ))}
      </div>
      <div className="deck-cards" key={group.id}>
        {group.cards.map((c) => (
          <button key={c.key} type="button" className="card3d" disabled={c.disabled}
            onClick={() => {
              if (cinematic) dispatchEvent(new CustomEvent('senka-cast', { detail: { glyph: c.glyph, name: c.name, hue: group.hue } }));
              c.use();
            }}
            onPointerMove={tilt} onPointerLeave={flat} onPointerUp={flat} onPointerCancel={flat}>
            <i aria-hidden="true">{c.glyph}</i>
            <strong>{c.name}</strong>
            {c.note && <small>{c.note}</small>}
          </button>
        ))}
      </div>
    </div>
  );
};
