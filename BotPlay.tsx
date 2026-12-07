import React, { useEffect, useState } from 'react';
import { play } from './sfx.js';
import { HitFx } from './Spectacle.js';

// sorts the bot's own battle buttons into technique groups
const GROUPS: Array<[string, number, RegExp]> = [
  ['斬', 350, /^(atk|hvy|gx|gt|sg|t\d|ks\d|f\d|sk)/],
  ['鬼', 25, /^(kd|bk|ch)/],
  ['守', 195, /^(df|gc|pot|mv|rt|sd)/],
];
const groupOf = (data: string) => {
  const act = /^ba:[^.]+\.([a-z0-9]+)/.exec(data)?.[1];
  return act ? GROUPS.find((g) => g[2].test(act)) : undefined;
};

type Screen = { fight?: any; text?: string; rows?: Array<Array<{ label: string; data: string }>> };

// Telegram HTML: keep only plain formatting tags, drop everything else
const clean = (s: string) => s.replace(/<(?!\/?(b|i|u|s|code)>)[^>]*>/g, '');

export const BotPlay: React.FC<{ initData: string; onChange: () => void; lobby?: boolean }> = ({ initData, onChange, lobby }) => {
  const [screen, setScreen] = useState<Screen>({});
  const [alert, setAlert] = useState('');
  const [busy, setBusy] = useState(false);

  const run = async (body: { entry?: string; data?: string }) => {
    setBusy(true);
    play('slash');
    try {
      const res = await fetch('/bot-api/act', {
        method: 'POST', body: JSON.stringify(body),
        headers: { Authorization: `tma ${initData}`, 'Content-Type': 'application/json' },
      });
      if (!res.ok) throw new Error(String(res.status));
      const out = await res.json();
      setAlert(out.alert || ''); window.setTimeout(() => setAlert(''), 3500);
      if (out.text) setScreen(out);
      if (!out.fight) onChange();
    } catch (e) {
      setAlert(`خطا (${(e as Error).message})`);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    const on = (e: Event) => void run({ entry: (e as CustomEvent<string>).detail });
    addEventListener('senka-entry', on);
    return () => removeEventListener('senka-entry', on);
  });
  const shown = !!(screen.text || screen.fight);

  return (
    <section className={lobby ? (shown ? 'play sheet' : 'play-hidden') : 'play'}>
      {!lobby && <div className="play-tabs">
        {[['bs', '斬', 'نبرد'], ['gch', '召', 'احضار'], ['bag', '装', 'تجهیز']].map(([entry, kanji, label]) => (
          <button key={entry} type="button" disabled={busy} onClick={() => run({ entry })}><b aria-hidden="true">{kanji}</b><span>{label}</span></button>
        ))}
      </div>}
      {lobby && shown && <button type="button" className="sheet-x" aria-label="Close" onClick={() => setScreen({})}>✕</button>}
      {alert && <p className={lobby ? 'lb-toast' : 'bot-msg'} role="status">{alert}</p>}
      {screen.fight && (
        <div className="arena">
          <HitFx sid={screen.fight.sid} mine={screen.fight.a.hp} foe={screen.fight.b.hp} />
          {['a', 'b'].map((k) => {
            const f = screen.fight[k];
            return (
              <div key={k} className={`fighter ${k}`}>
                <strong>{f.name}</strong>
                <span style={{ '--v': `${(100 * f.hp) / f.maxHp}%` } as React.CSSProperties}>{f.hp}</span>
                <span className="re" style={{ '--v': `${(100 * f.re) / (f.maxRe || 1)}%` } as React.CSSProperties}>{f.re}</span>
                {f.gauge >= 100 && <em>卍</em>}
              </div>
            );
          })}
        </div>
      )}
      {screen.text && <div className="play-text" dir="auto" dangerouslySetInnerHTML={{ __html: clean(screen.text) }} />}
      {screen.rows?.map((row, i) => (
        <div className="play-row" key={i}>
          {row.map((b, j) => (
            <button key={j} type="button" disabled={busy} onClick={() => run({ data: b.data })}
              className={groupOf(b.data) ? 'tech' : ''} data-k={groupOf(b.data)?.[0]}
              style={{ '--h': groupOf(b.data)?.[1] } as React.CSSProperties}>{b.label}</button>
          ))}
        </div>
      ))}
    </section>
  );
};
