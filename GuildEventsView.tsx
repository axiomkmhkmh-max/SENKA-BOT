import React, { useState } from 'react';
import { Coins, Crosshair, Eye, Flame, Search, Shield, Swords, Users } from 'lucide-react';
import type { Lang, WorldRealm } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import { apiRequest } from './api.js';
import type { ClientState } from './types.js';
import { SectionArtwork } from './SectionArtwork.js';

export const GuildView: React.FC<{
  state: ClientState;
  lang: Lang;
  copy: CopyDict;
  busy: boolean;
  onCreateGuild: (name: string, tag: string, realm: WorldRealm) => Promise<void>;
  onJoinGuild: (guildId: string) => Promise<void>;
  onLeaveGuild: () => Promise<void>;
  onDepositGuild: () => Promise<void>;
}> = ({ state, lang, copy, busy, onCreateGuild, onJoinGuild, onLeaveGuild, onDepositGuild }) => {
  const [name, setName] = useState('');
  const [tag, setTag] = useState('');
  const [realm, setRealm] = useState<WorldRealm>('soul_society');

  const ch = state.character!;
  const myGuild = state.derived!.guild;

  return (
    <div className="space-y-5">
      <div className="overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218]">
        <SectionArtwork section="guild_hq" className="p-5 sm:p-6">
          <h1 className="font-display text-xl font-bold text-[#eceae4] sm:text-2xl">{copy.guild.title}</h1>
          {myGuild ? (
            <div className="mt-4 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#252b37] bg-[#08090c]/85 p-4">
              <div>
                <div className="text-xs font-semibold text-[#c82832]">[{myGuild.tag}]</div>
                <div className="font-display text-lg font-bold text-[#eceae4]">{myGuild.name}</div>
                <div className="mt-1 text-xs text-[#a8b0bd]">
                  {copy.guild.territory}: {lang === 'fa' ? myGuild.territory_fa : myGuild.territory_en} · Lv.
                  {fmtNum(myGuild.level, lang)} · {copy.guild.members}: {fmtNum(myGuild.memberIds.length, lang)}
                </div>
                <div className="mt-1 font-mono-num text-xs text-[#eceae4]">
                  {copy.guild.treasury}: {fmtNum(myGuild.treasury, lang)} Coins · {copy.guild.warPoints}:{' '}
                  {fmtNum(myGuild.warPoints, lang)}
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={busy || ch.coins < 250}
                  onClick={onDepositGuild}
                  className="flex min-h-[42px] items-center gap-1.5 rounded-xl bg-[#9e1c24] px-4 text-xs font-semibold text-[#eceae4] disabled:opacity-45"
                >
                  <Coins className="h-3.5 w-3.5" />
                  <span>{copy.guild.depositBtn}</span>
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={onLeaveGuild}
                  className="min-h-[42px] rounded-xl border border-[#252b37] bg-[#161a23] px-4 text-xs font-semibold text-[#a8b0bd] hover:text-[#eceae4]"
                >
                  {copy.guild.leaveBtn}
                </button>
              </div>
            </div>
          ) : (
            <div className="mt-4 rounded-xl border border-[#252b37] bg-[#08090c]/85 p-4">
              <div className="mb-3 text-xs font-semibold text-[#eceae4]">{copy.guild.createTitle}</div>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-4">
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder={copy.guild.guildName}
                  className="min-h-[42px] rounded-xl border border-[#252b37] bg-[#0f1218] px-3 text-xs text-[#eceae4] sm:col-span-2"
                />
                <input
                  type="text"
                  value={tag}
                  onChange={(e) => setTag(e.target.value)}
                  placeholder={copy.guild.guildTag}
                  maxLength={5}
                  className="min-h-[42px] rounded-xl border border-[#252b37] bg-[#0f1218] px-3 text-xs uppercase text-[#eceae4]"
                />
                <select
                  value={realm}
                  onChange={(e) => setRealm(e.target.value as WorldRealm)}
                  className="min-h-[42px] rounded-xl border border-[#252b37] bg-[#0f1218] px-3 text-xs text-[#eceae4]"
                >
                  {state.catalog.realms.map((r) => (
                    <option key={r.id} value={r.id}>
                      {lang === 'fa' ? r.name_fa : r.name_en}
                    </option>
                  ))}
                </select>
              </div>
              <button
                type="button"
                disabled={busy || ch.coins < 500 || name.trim().length < 3 || tag.trim().length < 2}
                onClick={() => onCreateGuild(name, tag, realm)}
                className="mt-3 min-h-[42px] rounded-xl bg-[#9e1c24] px-5 text-xs font-semibold text-[#eceae4] disabled:opacity-45"
              >
                {copy.guild.createBtn}
              </button>
            </div>
          )}
        </SectionArtwork>
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {state.guilds.map((g) => {
          const isMine = ch.guildId === g.id;
          return (
            <div
              key={g.id}
              className={`flex flex-col justify-between rounded-2xl border p-4 ${
                isMine ? 'border-[#c82832] bg-[#9e1c24]/10' : 'border-[#252b37] bg-[#0f1218]'
              }`}
            >
              <div>
                <div className="flex items-center justify-between">
                  <span className="font-display text-sm font-bold text-[#eceae4]">
                    [{g.tag}] {g.name}
                  </span>
                  <span className="font-mono-num text-xs text-[#a8b0bd]">Lv.{fmtNum(g.level, lang)}</span>
                </div>
                <p className="mt-1 text-xs text-[#a8b0bd]">
                  {lang === 'fa' ? g.description_fa : g.description_en}
                </p>
                <div className="mt-2 font-mono-num text-[11px] text-[#a8b0bd]">
                  {copy.guild.territory}: {lang === 'fa' ? g.territory_fa : g.territory_en} ·{' '}
                  {copy.guild.warPoints}: {fmtNum(g.warPoints, lang)} · {copy.guild.members}:{' '}
                  {fmtNum(g.memberIds.length, lang)}
                </div>
              </div>
              {!ch.guildId && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onJoinGuild(g.id)}
                  className="mt-3 min-h-[38px] self-start rounded-lg bg-[#9e1c24] px-3.5 text-xs font-semibold text-[#eceae4]"
                >
                  {copy.guild.joinBtn}
                </button>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const EventsSocialView: React.FC<{
  state: ClientState;
  lang: Lang;
  copy: CopyDict;
  busy: boolean;
  onClaimQuest: (qid: string) => Promise<void>;
  onClaimBounty: (bid: string) => Promise<void>;
  onClaimEvent: (eid: string) => Promise<void>;
  onInspectPlayer: (uid: string) => void;
  onStartDuel: (uid: string) => Promise<void>;
}> = ({
  state,
  lang,
  copy,
  busy,
  onClaimQuest,
  onClaimBounty,
  onClaimEvent,
  onInspectPlayer,
  onStartDuel,
}) => {
  const [query, setQuery] = useState('');
  const [searchResults, setSearchResults] = useState(state.rivals);

  const runSearch = async (q: string) => {
    setQuery(q);
    try {
      const res = await apiRequest<{
        ok: boolean;
        results: Array<{ userId: string; name: string; race: any; level: number; rating: number; power: number }>;
      }>(`/api/player/search?q=${encodeURIComponent(q)}`);
      setSearchResults(res.results);
    } catch {
      // Keep existing list on transient error
    }
  };

  return (
    <div className="space-y-5">
      {/* World Events */}
      <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
        <h2 className="mb-3 flex items-center gap-2 font-display text-base font-bold text-[#eceae4]">
          <Flame className="h-4 w-4 text-[#c82832]" />
          <span>{copy.events.worldEventsTitle}</span>
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {state.events.map((ev) => {
            const pct = Math.min(100, Math.round((ev.progress / Math.max(1, ev.goal)) * 100));
            return (
              <div key={ev.id} className="flex flex-col justify-between rounded-xl border border-[#252b37] bg-[#161a23]/70 p-4">
                <div>
                  <div className="text-xs font-semibold text-[#eceae4]">
                    {lang === 'fa' ? ev.title_fa : ev.title_en}
                  </div>
                  <p className="mt-1 text-[11px] text-[#a8b0bd]">{lang === 'fa' ? ev.desc_fa : ev.desc_en}</p>
                  <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-[#08090c]">
                    <div className="h-full bg-[#c82832]" style={{ width: `${pct}%` }} />
                  </div>
                  <div className="mt-1 flex justify-between font-mono-num text-[11px] text-[#a8b0bd]">
                    <span>{ev.status.toUpperCase()}</span>
                    <span>
                      {fmtNum(ev.progress, lang)}/{fmtNum(ev.goal, lang)}
                    </span>
                  </div>
                </div>
                {ev.status === 'completed' && (
                  <button
                    type="button"
                    disabled={busy || ev.claimed}
                    onClick={() => onClaimEvent(ev.id)}
                    className="mt-3 min-h-[36px] rounded-lg bg-[#9e1c24] text-xs font-semibold text-[#eceae4] disabled:opacity-45"
                  >
                    {ev.claimed ? copy.dashboard.claimed : copy.events.claimEvent}
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Quests & Bounties */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
          <h2 className="mb-3 flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
            <Shield className="h-4 w-4 text-[#a8b0bd]" />
            <span>{copy.events.questsTitle}</span>
          </h2>
          <div className="space-y-2.5">
            {state.quests.map((q) => {
              const ready = q.progress >= q.count && !q.claimed;
              return (
                <div
                  key={q.id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-[#252b37] bg-[#161a23]/60 px-3.5 py-2.5"
                >
                  <div>
                    <div className="text-xs font-semibold text-[#eceae4]">
                      {lang === 'fa' ? q.name_fa : q.name_en}
                    </div>
                    <div className="font-mono-num text-[11px] text-[#a8b0bd]">
                      {fmtNum(q.progress, lang)}/{fmtNum(q.count, lang)} · +{fmtNum(q.xp, lang)} XP · +{fmtNum(q.coins, lang)} Coins
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={busy || !ready}
                    onClick={() => onClaimQuest(q.id)}
                    className={`min-h-[36px] rounded-lg px-3 text-xs font-semibold ${
                      ready ? 'bg-[#9e1c24] text-[#eceae4]' : 'border border-[#252b37] text-[#a8b0bd] opacity-55'
                    }`}
                  >
                    {q.claimed ? copy.dashboard.claimed : copy.dashboard.claim}
                  </button>
                </div>
              );
            })}
          </div>
        </div>

        <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
          <h2 className="mb-3 flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
            <Crosshair className="h-4 w-4 text-[#c82832]" />
            <span>{copy.events.bountiesTitle}</span>
          </h2>
          <div className="space-y-2.5">
            {state.bounties.map((b) => (
              <div
                key={b.id}
                className="flex items-center justify-between gap-2 rounded-xl border border-[#252b37] bg-[#161a23]/60 px-3.5 py-3"
              >
                <div>
                  <div className="text-xs font-semibold text-[#eceae4]">
                    {lang === 'fa' ? b.target_fa : b.target_en}
                  </div>
                  <div className="font-mono-num text-[11px] text-[#a8b0bd]">
                    Lv.{fmtNum(b.minLevel, lang)}+ · +{fmtNum(b.rewardCoins, lang)} Coins · +{fmtNum(b.rewardXp, lang)} XP
                  </div>
                </div>
                <button
                  type="button"
                  disabled={busy || b.claimedToday || (state.character?.level || 1) < b.minLevel}
                  onClick={() => onClaimBounty(b.id)}
                  className="min-h-[38px] rounded-lg bg-[#9e1c24] px-3 text-xs font-semibold text-[#eceae4] disabled:opacity-45"
                >
                  {b.claimedToday ? copy.dashboard.claimed : copy.events.claimBounty}
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Player Directory / Social Search */}
      <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <h2 className="flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
            <Users className="h-4 w-4 text-[#a8b0bd]" />
            <span>{copy.events.socialTitle}</span>
          </h2>
          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute top-3 start-3 h-4 w-4 text-[#a8b0bd]" />
            <input
              type="text"
              value={query}
              onChange={(e) => runSearch(e.target.value)}
              placeholder={copy.events.searchPlaceholder}
              className="min-h-[40px] w-full rounded-xl border border-[#252b37] bg-[#08090c] ps-9 pe-3 text-xs text-[#eceae4]"
            />
          </div>
        </div>
        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {searchResults.map((p) => (
            <div
              key={p.userId}
              className="flex items-center justify-between rounded-xl border border-[#252b37] bg-[#161a23]/60 px-3.5 py-2.5"
            >
              <div>
                <div className="text-xs font-semibold text-[#eceae4]">{p.name}</div>
                <div className="font-mono-num text-[11px] text-[#a8b0bd]">
                  Lv.{fmtNum(p.level, lang)} · {fmtNum(p.rating, lang)} · Pwr {fmtNum(p.power, lang)}
                </div>
              </div>
              <div className="flex gap-1.5">
                <button
                  type="button"
                  onClick={() => onInspectPlayer(p.userId)}
                  className="flex min-h-[34px] items-center gap-1 rounded-lg border border-[#252b37] bg-[#08090c] px-2.5 text-[11px] text-[#eceae4]"
                >
                  <Eye className="h-3 w-3" />
                  <span>{copy.events.inspect}</span>
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onStartDuel(p.userId)}
                  className="flex min-h-[34px] items-center gap-1 rounded-lg bg-[#9e1c24] px-2.5 text-[11px] font-semibold text-[#eceae4]"
                >
                  <Swords className="h-3 w-3" />
                  <span>{copy.events.duelNow}</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
