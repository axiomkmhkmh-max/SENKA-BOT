import React from 'react';

// cinematic entrance: kanji reveal, wordmark, rising embers, then a two-panel curtain opens onto the lobby
const EMBERS = Array.from({ length: 18 }, (_, i) => ({
  x: `${(i * 53 + 11) % 100}%`, s: `${2 + ((i * 7) % 4)}px`, t: `${6 + ((i * 5) % 7)}s`, d: `-${(i * 37) % 9}s`, c: i % 3 === 0 ? '#f0701a' : '#d8ae52',
}));

export const Intro: React.FC<{ leaving: boolean; error: string; fa: boolean; onRetry: () => void }> = ({ leaving, error, fa, onRetry }) => (
  <div className={`splash${leaving ? ' is-out' : ''}`} role="status" aria-live="polite">
    <i className="sp-panel l" /><i className="sp-panel r" />
    <div className="sp-embers" aria-hidden="true">
      {EMBERS.map((e, i) => (
        <i key={i} style={{ '--x': e.x, '--s': e.s, '--t': e.t, '--d': e.d, '--c': e.c } as React.CSSProperties} />
      ))}
    </div>
    <div className="sp-core">
      <p className="sp-kanji" aria-hidden="true">戦火</p>
      <b className="sp-word">SENKA</b>
      <span className="sp-rule"><u /><i /><u /></span>
      <small className="sp-sub">{fa ? 'ورود به دنیای سنکا' : 'ENTERING THE WORLD OF SENKA'}</small>
      {error
        ? <div className="sp-err"><p>{error}</p><button type="button" onClick={onRetry}>{fa ? 'تلاش دوباره' : 'Try again'}</button></div>
        : <span className="sp-bar" aria-hidden="true" />}
    </div>
  </div>
);
