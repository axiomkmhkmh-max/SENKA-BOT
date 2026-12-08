import React, { useState } from 'react';
import { Hammer, Package, ShoppingBag, Sparkles, Store, Swords } from 'lucide-react';
import type { Lang } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import type { ClientState } from './types.js';
import { SectionArtwork } from './SectionArtwork.js';

interface ArsenalEconomyViewProps {
  state: ClientState;
  lang: Lang;
  copy: CopyDict;
  busy: boolean;
  onEquipOrUse: (kind: 'item' | 'weapon', id: string) => Promise<void>;
  onBuyShop: (kind: 'item' | 'weapon', id: string) => Promise<void>;
  onForge: () => Promise<void>;
  onSummon: (count: 1 | 10) => Promise<void>;
  onToggleParty: (charId: string) => Promise<void>;
  onListMarket: (itemId: string, price: number) => Promise<void>;
  onBuyMarket: (listingId: string) => Promise<void>;
}

export const ArsenalEconomyView: React.FC<ArsenalEconomyViewProps> = ({
  state,
  lang,
  copy,
  busy,
  onEquipOrUse,
  onBuyShop,
  onForge,
  onSummon,
  onToggleParty,
  onListMarket,
  onBuyMarket,
}) => {
  const [tab, setTab] = useState<'bag' | 'forge' | 'shop' | 'summon' | 'market'>('bag');
  const [listItemId, setListItemId] = useState('mat_reishi');
  const [listPrice, setListPrice] = useState('120');

  const ch = state.character!;
  const d = state.derived!;
  const forgeCost = 200 + ch.weaponPlus * 180;
  const forgeRate = Math.round(Math.max(0.35, 0.9 - ch.weaponPlus * 0.06) * 100);
  const ownedItems = Object.entries(state.inventory).filter(([, qty]) => qty > 0);
  const gachaEntries = Object.entries(state.gacha.chars);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#252b37] bg-[#0f1218] p-4">
        <div className="flex flex-wrap gap-1.5">
          {(
            [
              ['bag', copy.arsenal.bagTab, <Package className="h-3.5 w-3.5" key="b" />],
              ['forge', copy.arsenal.forgeTab, <Hammer className="h-3.5 w-3.5" key="f" />],
              ['shop', copy.arsenal.shopTab, <ShoppingBag className="h-3.5 w-3.5" key="s" />],
              ['summon', copy.arsenal.summonTab, <Sparkles className="h-3.5 w-3.5" key="g" />],
              ['market', copy.arsenal.marketTab, <Store className="h-3.5 w-3.5" key="m" />],
            ] as const
          ).map(([id, label, icon]) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              className={`flex min-h-[38px] items-center gap-1.5 rounded-lg px-3 text-xs font-medium ${
                tab === id
                  ? 'bg-[#9e1c24] text-[#eceae4]'
                  : 'border border-[#252b37] bg-[#161a23] text-[#a8b0bd]'
              }`}
            >
              {icon}
              <span>{label}</span>
            </button>
          ))}
        </div>
        <div className="font-mono-num text-xs font-semibold text-[#eceae4]">
          {fmtNum(ch.coins, lang)} Coins
        </div>
      </div>

      {/* Inventory */}
      {tab === 'bag' && (
        <div className="space-y-4">
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
            <h2 className="mb-3 font-display text-sm font-semibold text-[#eceae4]">
              Zanpakutō & Spirit Weapons
            </h2>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
              {ch.ownedWeapons.map((wid) => {
                const w = state.catalog.weapons[wid];
                if (!w) return null;
                const equipped = ch.weaponId === wid;
                return (
                  <div
                    key={wid}
                    className={`flex items-center justify-between rounded-xl border p-3.5 ${
                      equipped ? 'border-[#c82832] bg-[#9e1c24]/10' : 'border-[#252b37] bg-[#161a23]/60'
                    }`}
                  >
                    <div>
                      <div className="text-xs font-semibold text-[#eceae4]">
                        {lang === 'fa' ? w.name_fa : w.name_en} {equipped ? `+${fmtNum(ch.weaponPlus, lang)}` : ''}
                      </div>
                      <div className="mt-0.5 font-mono-num text-[11px] text-[#a8b0bd]">
                        {w.rarity} · ATK {fmtNum(w.attack, lang)} · {w.element}
                      </div>
                    </div>
                    <button
                      type="button"
                      disabled={busy || equipped}
                      onClick={() => onEquipOrUse('weapon', wid)}
                      className={`min-h-[36px] rounded-lg px-3 text-xs font-semibold ${
                        equipped ? 'border border-[#c82832] text-[#eceae4]' : 'bg-[#1f2532] text-[#eceae4] hover:bg-[#9e1c24]'
                      }`}
                    >
                      {equipped ? copy.arsenal.equipped : copy.arsenal.equip}
                    </button>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
            <h2 className="mb-3 font-display text-sm font-semibold text-[#eceae4]">{copy.arsenal.bagTab}</h2>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
              {ownedItems.map(([id, qty]) => {
                const item = state.catalog.items[id];
                if (!item) return null;
                const isEquipped =
                  ch.equippedArmorId === id ||
                  ch.equippedAccessoryId === id ||
                  ch.equippedArtifactId === id;
                const actionable = item.category !== 'material';
                return (
                  <div
                    key={id}
                    className="flex items-center justify-between gap-2 rounded-xl border border-[#252b37] bg-[#161a23]/60 p-3.5"
                  >
                    <div className="min-w-0">
                      <div className="truncate text-xs font-semibold text-[#eceae4]">
                        {lang === 'fa' ? item.name_fa : item.name_en} ×{fmtNum(qty, lang)}
                      </div>
                      <div className="mt-0.5 text-[11px] text-[#a8b0bd]">
                        {lang === 'fa' ? item.desc_fa : item.desc_en}
                      </div>
                    </div>
                    {actionable && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => onEquipOrUse('item', id)}
                        className={`min-h-[36px] shrink-0 rounded-lg px-3 text-xs font-semibold ${
                          isEquipped
                            ? 'border border-[#c82832] text-[#eceae4]'
                            : 'bg-[#1f2532] text-[#eceae4] hover:bg-[#9e1c24]'
                        }`}
                      >
                        {item.category === 'potion'
                          ? copy.arsenal.use
                          : isEquipped
                            ? copy.arsenal.equipped
                            : copy.arsenal.equip}
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Soul Forge */}
      {tab === 'forge' && (
        <div className="overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218]">
          <SectionArtwork section="legendary_weapons" className="p-5 sm:p-6">
            <div className="max-w-lg space-y-3">
              <div className="text-xs font-semibold uppercase tracking-widest text-[#c82832]">
                {copy.arsenal.forgeTab}
              </div>
              <h2 className="font-display text-2xl font-bold text-[#eceae4]">
                {lang === 'fa' ? d.weapon.name_fa : d.weapon.name_en} (+{fmtNum(ch.weaponPlus, lang)})
              </h2>
              <p className="text-xs text-[#a8b0bd]">
                ATK {fmtNum(Math.round(d.weapon.attack * (1 + 0.06 * ch.weaponPlus)), lang)} · {d.weapon.rarity} ·{' '}
                Success Chance {fmtNum(forgeRate, lang)}%
              </p>
              <div className="flex flex-wrap items-center gap-3 pt-2">
                <button
                  type="button"
                  disabled={busy || ch.weaponPlus >= 10 || ch.coins < forgeCost || (state.inventory.mat_reishi || 0) < 1}
                  onClick={onForge}
                  className="flex min-h-[46px] items-center gap-2 rounded-xl bg-[#9e1c24] px-5 text-xs font-semibold text-[#eceae4] hover:bg-[#c82832] disabled:opacity-45"
                >
                  <Hammer className="h-4 w-4" />
                  <span>
                    {copy.arsenal.forgeBtn} · {fmtNum(forgeCost, lang)} Coins + 1 Reishi Shard
                  </span>
                </button>
              </div>
            </div>
          </SectionArtwork>
        </div>
      )}

      {/* Urahara Shop */}
      {tab === 'shop' && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
            <h2 className="mb-3 font-display text-sm font-semibold text-[#eceae4]">Weapons</h2>
            <div className="space-y-2.5">
              {state.catalog.shopWeapons.map((w) => {
                const owned = ch.ownedWeapons.includes(w.id);
                return (
                  <div
                    key={w.id}
                    className="flex items-center justify-between rounded-xl border border-[#252b37] bg-[#161a23]/60 p-3"
                  >
                    <div>
                      <div className="text-xs font-semibold text-[#eceae4]">
                        {lang === 'fa' ? w.name_fa : w.name_en}
                      </div>
                      <div className="font-mono-num text-[11px] text-[#a8b0bd]">
                        {w.rarity} · ATK {fmtNum(w.attack, lang)} · Lv.{fmtNum(w.level_req, lang)}
                      </div>
                    </div>
                    <button
                      type="button"
                      disabled={busy || owned || ch.level < w.level_req || ch.coins < w.base_price}
                      onClick={() => onBuyShop('weapon', w.id)}
                      className="min-h-[36px] rounded-lg bg-[#9e1c24] px-3 text-xs font-semibold text-[#eceae4] disabled:opacity-45"
                    >
                      {owned ? copy.arsenal.equipped : `${fmtNum(w.base_price, lang)} Coins`}
                    </button>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
            <h2 className="mb-3 font-display text-sm font-semibold text-[#eceae4]">Armor, Relics & Supplies</h2>
            <div className="space-y-2.5">
              {Object.values(state.catalog.items).map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-[#252b37] bg-[#161a23]/60 p-3"
                >
                  <div>
                    <div className="text-xs font-semibold text-[#eceae4]">
                      {lang === 'fa' ? item.name_fa : item.name_en}
                    </div>
                    <div className="text-[11px] text-[#a8b0bd]">
                      {lang === 'fa' ? item.desc_fa : item.desc_en}
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={busy || ch.coins < item.base_price}
                    onClick={() => onBuyShop('item', item.id)}
                    className="min-h-[36px] shrink-0 rounded-lg bg-[#9e1c24] px-3 text-xs font-semibold text-[#eceae4] disabled:opacity-45"
                  >
                    {fmtNum(item.base_price, lang)} Coins
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Spirit Summon (Gacha & Party) */}
      {tab === 'summon' && (
        <div className="space-y-4">
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="font-display text-lg font-bold text-[#eceae4]">{copy.arsenal.summonTab}</h2>
                <p className="mt-1 font-mono-num text-xs text-[#a8b0bd]">
                  Pulls: {fmtNum(state.gacha.pulls, lang)} · Rare Pity {fmtNum(state.gacha.pityRare, lang)}/10 ·
                  Legendary Pity {fmtNum(state.gacha.pityLegend, lang)}/50 · Mythic Pity {fmtNum(state.gacha.pityMythic, lang)}/150
                </p>
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={busy || ch.coins < 1500}
                  onClick={() => onSummon(1)}
                  className="min-h-[44px] rounded-xl bg-[#161a23] border border-[#252b37] px-4 text-xs font-semibold text-[#eceae4] hover:border-[#c82832] disabled:opacity-45"
                >
                  {copy.arsenal.summon1} (1,500 Coins)
                </button>
                <button
                  type="button"
                  disabled={busy || ch.coins < 13500}
                  onClick={() => onSummon(10)}
                  className="min-h-[44px] rounded-xl bg-[#9e1c24] px-4 text-xs font-semibold text-[#eceae4] hover:bg-[#c82832] disabled:opacity-45"
                >
                  {copy.arsenal.summon10} (13,500 Coins)
                </button>
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-5">
            <h3 className="mb-3 flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
              <Swords className="h-4 w-4 text-[#c82832]" />
              <span>{copy.arsenal.partyHeading}</span>
            </h3>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
              {gachaEntries.map(([cid, copies]) => {
                const c = state.catalog.charById[cid];
                if (!c) return null;
                const inParty = ch.party.includes(cid);
                return (
                  <button
                    key={cid}
                    type="button"
                    disabled={busy}
                    onClick={() => onToggleParty(cid)}
                    className={`flex items-center justify-between rounded-xl border p-3 text-start transition-colors ${
                      inParty ? 'border-[#c82832] bg-[#9e1c24]/15' : 'border-[#252b37] bg-[#161a23]/60'
                    }`}
                  >
                    <div>
                      <div className="text-xs font-semibold text-[#eceae4]">
                        {lang === 'fa' ? c.name_fa : c.name_en}
                      </div>
                      <div className="font-mono-num text-[11px] text-[#a8b0bd]">
                        {c.rarity} · {c.role} · ×{fmtNum(copies, lang)}
                      </div>
                    </div>
                    <span className="text-xs font-semibold text-[#eceae4]">
                      {inParty ? 'IN PARTY' : 'ADD'}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Soul Market */}
      {tab === 'market' && (
        <div className="space-y-4">
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
            <p className="mb-3 text-xs text-[#a8b0bd]">{copy.arsenal.tradeNote}</p>
            <div className="flex flex-wrap gap-2">
              <select
                value={listItemId}
                onChange={(e) => setListItemId(e.target.value)}
                className="min-h-[42px] rounded-xl border border-[#252b37] bg-[#08090c] px-3 text-xs text-[#eceae4]"
              >
                {ownedItems.map(([id, qty]) => (
                  <option key={id} value={id}>
                    {lang === 'fa' ? state.catalog.items[id]?.name_fa : state.catalog.items[id]?.name_en} (×{qty})
                  </option>
                ))}
              </select>
              <input
                type="number"
                min={20}
                max={500000}
                value={listPrice}
                onChange={(e) => setListPrice(e.target.value)}
                className="min-h-[42px] w-28 rounded-xl border border-[#252b37] bg-[#08090c] px-3 font-mono-num text-xs text-[#eceae4]"
              />
              <button
                type="button"
                disabled={busy || ownedItems.length === 0}
                onClick={() => onListMarket(listItemId, Number(listPrice))}
                className="min-h-[42px] rounded-xl bg-[#9e1c24] px-4 text-xs font-semibold text-[#eceae4] disabled:opacity-45"
              >
                {copy.arsenal.listItem}
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {state.marketListings.map((m) => {
              const item = state.catalog.items[m.itemId];
              return (
                <div
                  key={m.id}
                  className="flex items-center justify-between rounded-xl border border-[#252b37] bg-[#0f1218] p-4"
                >
                  <div>
                    <div className="text-xs font-semibold text-[#eceae4]">
                      {item ? (lang === 'fa' ? item.name_fa : item.name_en) : m.itemId} ×{fmtNum(m.qty, lang)}
                    </div>
                    <div className="text-[11px] text-[#a8b0bd]">Seller: {m.sellerName}</div>
                  </div>
                  <button
                    type="button"
                    disabled={busy || m.sellerId === ch.userId || ch.coins < m.price}
                    onClick={() => onBuyMarket(m.id)}
                    className="min-h-[38px] rounded-lg bg-[#9e1c24] px-3 text-xs font-semibold text-[#eceae4] disabled:opacity-45"
                  >
                    {fmtNum(m.price, lang)} Coins
                  </button>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
