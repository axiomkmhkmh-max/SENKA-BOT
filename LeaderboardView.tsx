import React, { useEffect, useState } from 'react';
import { Eye, Search, Trophy } from 'lucide-react';
import type { Lang } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import { fetchLeaderboard } from './api.js';
import type { ClientState, LeaderboardResponse } from './types.js';

interface LeaderboardViewProps {
  state: ClientState;
  lang: Lang;
  copy: CopyDict;
  onInspectPlayer: (userId: string) => void;
}

const CATEGORIES = ['overall', 'pvp', 'power', 'level', 'guild', 'world_boss', 'tower', 'achievements'] as const;

export const LeaderboardView: React.FC<LeaderboardViewProps> = ({
  state,
  lang,
  copy,
  onInspectPlayer,
}) => {
  const [category, setCategory] = useState<string>('overall');
  const [race, setRace] = useState<string>('all');
  const [search, setSearch] = useState<string>('');
  const [page, setPage] = useState<number>(1);
  const [data, setData] = useState<LeaderboardResponse | null>(null);

  useEffect(() => {
    let active = true;
    fetchLeaderboard({ category, race, search, page })
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [category, race, search, page]);

  return (
    <div className="space-y-5">
      {/* Header & Player Standing */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
        <div>
          <h1 className="flex items-center gap-2 font-display text-xl font-bold text-[#eceae4]">
            <Trophy className="h-5 w-5 text-[#87917D]" />
            <span>{copy.leaderboard.title}</span>
          </h1>
          {data?.me && (
            <p className="mt-1 font-mono-num text-xs text-[#a8b0bd]">
              {copy.leaderboard.yourRank}: <strong className="text-[#eceae4]">#{fmtNum(data.me.rank, lang)}</strong> ·{' '}
              {data.me.nextName
                ? `${copy.leaderboard.distanceNext}: ${fmtNum(data.me.nextGap, lang)} (${data.me.nextName})`
                : '#1 Apex'}
            </p>
          )}
        </div>

        <div className="flex flex-wrap gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute top-3 start-3 h-4 w-4 text-[#a8b0bd]" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder={copy.leaderboard.searchPlaceholder}
              className="min-h-[40px] w-48 rounded-xl border border-[#252b37] bg-[#08090c] ps-9 pe-3 text-xs text-[#eceae4]"
            />
          </div>
          {category !== 'guild' && (
            <select
              value={race}
              onChange={(e) => {
                setRace(e.target.value);
                setPage(1);
              }}
              className="min-h-[40px] rounded-xl border border-[#252b37] bg-[#08090c] px-3 text-xs text-[#eceae4]"
            >
              <option value="all">{copy.leaderboard.allRaces}</option>
              {state.catalog.races.map((r) => (
                <option key={r.key} value={r.key}>
                  {lang === 'fa' ? r.name_fa : r.name_en}
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {/* Category Switcher */}
      <div className="flex flex-wrap gap-1.5">
        {CATEGORIES.map((cat) => (
          <button
            key={cat}
            type="button"
            onClick={() => {
              setCategory(cat);
              setPage(1);
            }}
            className={`min-h-[38px] rounded-lg px-3 text-xs font-medium ${
              category === cat
                ? 'bg-[#4D594D] text-[#eceae4]'
                : 'border border-[#252b37] bg-[#0f1218] text-[#a8b0bd] hover:text-[#eceae4]'
            }`}
          >
            {copy.leaderboard.categories[cat]}
          </button>
        ))}
      </div>

      {/* Top 3 Podium */}
      {data && data.podium.length > 0 && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {data.podium.map((p) => (
            <div
              key={p.id}
              className={`rounded-2xl border p-4 ${
                p.rank === 1
                  ? 'border-[#87917D] bg-gradient-to-b from-[#4D594D]/20 to-[#0f1218]'
                  : 'border-[#252b37] bg-[#0f1218]'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-mono-num text-sm font-bold text-[#87917D]">#{fmtNum(p.rank, lang)}</span>
                <span className="font-mono-num text-xs text-[#a8b0bd]">Lv.{fmtNum(p.level, lang)}</span>
              </div>
              <div className="mt-1.5 font-display text-lg font-bold text-[#eceae4]">{p.name}</div>
              <div className="mt-1 flex items-center justify-between font-mono-num text-xs text-[#a8b0bd]">
                <span>Score: {fmtNum(p.score, lang)}</span>
                {category !== 'guild' && (
                  <button
                    type="button"
                    onClick={() => onInspectPlayer(p.userId)}
                    className="flex items-center gap-1 text-[#eceae4] hover:text-[#87917D]"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    <span>{copy.events.inspect}</span>
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Ranked Table */}
      <div className="overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218]">
        <div className="divide-y divide-[#252b37]">
          {(data?.entries || []).map((row) => {
            const isMe = row.userId === state.character?.userId;
            return (
              <div
                key={row.id}
                className={`flex flex-wrap items-center justify-between gap-3 px-4 py-3 ${
                  isMe ? 'bg-[#4D594D]/15' : ''
                }`}
              >
                <div className="flex items-center gap-3">
                  <span className="w-8 font-mono-num text-xs font-bold text-[#a8b0bd]">
                    #{fmtNum(row.rank, lang)}
                  </span>
                  <div>
                    <div className="text-sm font-semibold text-[#eceae4]">{row.name}</div>
                    <div className="text-[11px] text-[#a8b0bd]">
                      Lv.{fmtNum(row.level, lang)} · {row.guildName}
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <span className="font-mono-num text-xs font-semibold text-[#eceae4]">
                    {fmtNum(row.score, lang)}
                  </span>
                  {category !== 'guild' && (
                    <button
                      type="button"
                      onClick={() => onInspectPlayer(row.userId)}
                      className="flex min-h-[34px] items-center gap-1 rounded-lg border border-[#252b37] bg-[#161a23] px-2.5 text-[11px] text-[#eceae4]"
                    >
                      <Eye className="h-3 w-3" />
                      <span>{copy.events.inspect}</span>
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {data && data.totalPages > 1 && (
          <div className="flex items-center justify-between border-t border-[#252b37] px-4 py-3 text-xs">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="min-h-[34px] rounded-lg border border-[#252b37] px-3 text-[#eceae4] disabled:opacity-40"
            >
              {copy.leaderboard.prev}
            </button>
            <span className="font-mono-num text-[#a8b0bd]">
              {fmtNum(page, lang)} / {fmtNum(data.totalPages, lang)}
            </span>
            <button
              type="button"
              disabled={page >= data.totalPages}
              onClick={() => setPage((p) => Math.min(data.totalPages, p + 1))}
              className="min-h-[34px] rounded-lg border border-[#252b37] px-3 text-[#eceae4] disabled:opacity-40"
            >
              {copy.leaderboard.next}
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
