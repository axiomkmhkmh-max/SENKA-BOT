import React, { useState } from 'react';
import { plain } from './noEmoji.js';

const RARITY = ['Common', 'Uncommon', 'Rare', 'Epic', 'Legendary', 'Mythic'];
const RARITY_FA = ['معمولی', 'غیرمعمول', 'کمیاب', 'حماسی', 'افسانه‌ای', 'اسطوره‌ای'];
const KINDS: [string, string, string][] = [['', 'همه', 'All'], ['weapon', 'سلاح', 'Weapons'], ['armor', 'زره', 'Armor'], ['accessory', 'زیور', 'Accessories'], ['other', 'سایر', 'Other']];
const MAIN = ['weapon', 'armor', 'accessory'];

export const InventoryView: React.FC<{ items: any[]; fa: boolean; busy: boolean; onOpen: (data: string) => void }> = ({ items, fa, busy, onOpen }) => {
  const [kind, setKind] = useState('');
  const [byName, setByName] = useState(false);
  const [q, setQ] = useState('');
  const rank = (r: string) => RARITY.indexOf(r);
  const list = items
    .filter((i) => (!kind || (kind === 'other' ? !MAIN.includes(i.kind) : i.kind === kind)) && plain(i.name).toLowerCase().includes(q.trim().toLowerCase()))
    .sort((a, b) => (byName ? 0 : rank(b.rarity) - rank(a.rarity)) || a.name.localeCompare(b.name, fa ? 'fa' : 'en'));
  return (
    <section className="panel">
      <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={fa ? 'جستجوی آیتم' : 'Search items'} />
      <div className="chips">
        {KINDS.map(([k, f, e]) => <button key={k} className={kind === k ? 'on' : ''} onClick={() => setKind(k)}>{fa ? f : e}</button>)}
        <button onClick={() => setByName(!byName)}>{byName ? (fa ? 'ترتیب: نام' : 'By name') : (fa ? 'ترتیب: کمیابی' : 'By rarity')}</button>
      </div>
      {!list.length && <p>{items.length ? (fa ? 'آیتمی با این فیلتر نیست.' : 'No item matches.') : (fa ? 'کوله خالی است. از نبرد یا فروشگاه آیتم بگیر.' : 'Your bag is empty.')}</p>}
      {list.map((i) => (
        <details key={i.id} className={`item r${rank(i.rarity)}`}>
          <summary><b>{plain(i.name)}</b><small>{fa ? RARITY_FA[rank(i.rarity)] ?? i.rarity : i.rarity} | ×{i.qty}</small></summary>
          <p>{plain(i.desc)}</p>
          {Object.entries(i.stats).map(([k, v]) => <p className="stat" key={k}><span>{k}</span><b>{String(v)}</b></p>)}
          <button disabled={busy} onClick={() => onOpen(i.open)}>{fa ? 'مدیریت آیتم' : 'Manage item'}</button>
        </details>
      ))}
    </section>
  );
};
