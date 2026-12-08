import React, { useEffect, useRef, useState } from 'react';
import { play } from './sfx.js';
import { HitFx } from './Spectacle.js';
import { Sheet } from './Sheet.js';
import { plain } from './noEmoji.js';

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
const TITLES: Record<string, [string, string]> = { bs: ['نبرد', 'Battle'], gch: ['احضار روح', 'Soul summon'], bag: ['تجهیزات', 'Equipment'], rnk: ['رتبه‌بندی', 'Leaderboard'], brk: ['تالار افتخارات', 'Hall of Fame'] };

// Telegram HTML: keep only plain formatting tags, drop everything else, no emoji
const clean = (s: string) => plain(s.replace(/<(?!\/?(b|i|u|s|code)>)[^>]*>/g, ''));

export const BotPlay: React.FC<{ initData: string; onChange: () => void; lobby?: boolean }> = ({ initData, onChange, lobby }) => {
  const [screen, setScreen] = useState<Screen>({});
  const [entry, setEntry] = useState('');
  const [alert, setAlert] = useState('');
  const [busy, setBusy] = useState(false);
  const wasShown = useRef(false);
  const fa = document.documentElement.lang !== 'en';
  const shown = !!(screen.text || screen.fight);

  const say = (m: string) => { setAlert(m); window.setTimeout(() => setAlert(''), 3200); };
  const shut = () => { setScreen({}); setEntry(''); };

  const run = async (body: { entry?: string; data?: string }, sound: 'tap' | 'slash' = 'tap') => {
    if (busy) return;
    setBusy(true);
    play(sound);
    try {
      const res = await fetch('/bot-api/act', {
        method: 'POST', body: JSON.stringify(body),
        headers: { Authorization: `tma ${initData}`, 'Content-Type': 'application/json' },
      });
      if (!res.ok) throw new Error(String(res.status));
      const out = await res.json();
      const msg = plain(out.alert).trim();
      if (out.alert && !msg && !out.text) say(fa ? 'کمی صبر کن و دوباره بزن' : 'Give it a second and try again');
      else if (msg) say(msg);
      if (out.text) {
        if (body.entry) setEntry(body.entry);
        setScreen(out);
      }
      if (!out.fight) onChange();
    } catch (e) {
      play('error');
      say(`${fa ? 'خطا در ارتباط با ربات' : 'Could not reach the bot'} (${(e as Error).message})`);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    const onEntry = (e: Event) => void run({ entry: (e as CustomEvent<string>).detail });
    const onClose = () => shut();
    addEventListener('senka-entry', onEntry);
    addEventListener('senka-close', onClose);
    return () => { removeEventListener('senka-entry', onEntry); removeEventListener('senka-close', onClose); };
  });

  // tell the lobby when a sheet opens or closes so it can highlight the right tab and drop its own panels
  useEffect(() => {
    if (shown && !wasShown.current) dispatchEvent(new CustomEvent('senka-open', { detail: entry }));
    if (!shown && wasShown.current) dispatchEvent(new CustomEvent('senka-shut'));
    wasShown.current = shown;
  }, [shown, entry]);

  if (!lobby) {
    return (
      <section className="play">
        <div className="play-tabs">
          {[['bs', '斬', 'نبرد'], ['gch', '召', 'احضار'], ['bag', '装', 'تجهیز']].map(([e, kanji, label]) => (
            <button key={e} type="button" disabled={busy} onClick={() => run({ entry: e })}><b aria-hidden="true">{kanji}</b><span>{label}</span></button>
          ))}
        </div>
        {alert && <p className="bot-msg" role="status">{alert}</p>}
        {screen.text && <div className="play-text" dir="auto" dangerouslySetInnerHTML={{ __html: clean(screen.text) }} />}
        {screen.rows?.map((row, i) => (
          <div className="play-row" key={i}>
            {row.map((b, j) => <button key={j} type="button" disabled={busy} onClick={() => run({ data: b.data })}>{plain(b.label).trim() || b.label}</button>)}
          </div>
        ))}
      </section>
    );
  }

  const title = TITLES[entry] ? TITLES[entry][fa ? 0 : 1] : (fa ? 'نبرد' : 'Battle');
  return (
    <>
      {busy && <div className="lb-bar" aria-hidden="true" />}
      {alert && <p className="lb-toast" role="status">{alert}</p>}
      {shown && (
        <Sheet title={title} onClose={() => { play('close'); shut(); }}>
          {screen.fight && (
            <div className="arena">
              <HitFx sid={screen.fight.sid} mine={screen.fight.a.hp} foe={screen.fight.b.hp} />
              {(['a', 'b'] as const).map((k) => {
                const f = screen.fight[k];
                const pct = (v: number, m: number) => `${Math.max(0, Math.min(100, (100 * v) / (m || 1)))}%`;
                return (
                  <div key={k} className={`fighter ${k}`}>
                    <strong dir="auto">{plain(f.name)}</strong>
                    <div className="bar hp" style={{ '--v': pct(f.hp, f.maxHp) } as React.CSSProperties}><i /><span>{f.hp} / {f.maxHp}</span></div>
                    <div className="bar re" style={{ '--v': pct(f.re, f.maxRe) } as React.CSSProperties}><i /><span>{f.re} / {f.maxRe}</span></div>
                    {f.gauge >= 100 && <em>卍</em>}
                  </div>
                );
              })}
            </div>
          )}
          {screen.text && <div className="bp-text" dir="auto" dangerouslySetInnerHTML={{ __html: clean(screen.text) }} />}
          {screen.rows?.map((row, i) => (
            <div className="bp-row" key={i}>
              {row.map((b, j) => {
                const g = groupOf(b.data);
                return (
                  <button key={j} type="button" className="bp-btn" disabled={busy} data-k={g?.[0]}
                    onClick={() => run({ data: b.data }, g ? 'slash' : 'tap')}>{plain(b.label).trim() || b.label}</button>
                );
              })}
            </div>
          ))}
        </Sheet>
      )}
    </>
  );
};
