import React, { useState } from 'react';
import { play } from './sfx.js';

type Screen = { text?: string; rows?: Array<Array<{ label: string; data: string }>> };

// Telegram HTML: keep only plain formatting tags, drop everything else
const clean = (s: string) => s.replace(/<(?!\/?(b|i|u|s|code)>)[^>]*>/g, '');

export const BotPlay: React.FC<{ initData: string; onChange: () => void }> = ({ initData, onChange }) => {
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
      setAlert(out.alert || '');
      if (out.text) setScreen(out);
      onChange();
    } catch (e) {
      setAlert(`خطا (${(e as Error).message})`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="play">
      <div className="play-tabs">
        {[['bs', '⚔️ نبرد'], ['gch', '🎴 احضار'], ['bag', '🎒 تجهیز']].map(([entry, label]) => (
          <button key={entry} type="button" disabled={busy} onClick={() => run({ entry })}>{label}</button>
        ))}
      </div>
      {alert && <p className="bot-msg" role="status">{alert}</p>}
      {screen.text && <div className="play-text" dir="auto" dangerouslySetInnerHTML={{ __html: clean(screen.text) }} />}
      {screen.rows?.map((row, i) => (
        <div className="play-row" key={i}>
          {row.map((b, j) => (
            <button key={j} type="button" disabled={busy} onClick={() => run({ data: b.data })}>{b.label}</button>
          ))}
        </div>
      ))}
    </section>
  );
};
