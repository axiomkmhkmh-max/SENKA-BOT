import React, { useEffect, useState } from 'react';
import { Crown, Eye } from 'lucide-react';
import type { HallOfFameCategory, Lang } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import { fetchHallOfFame } from './api.js';
import type { ClientState, HallResponse } from './types.js';
import { SectionArtwork } from './SectionArtwork.js';

interface HallOfFameViewProps {
  state: ClientState;
  lang: Lang;
  copy: CopyDict;
  onInspectPlayer: (userId: string) => void;
}

export const HallOfFameView: React.FC<HallOfFameViewProps> = ({
  state,
  lang,
  copy,
  onInspectPlayer,
}) => {
  const [category, setCategory] = useState<HallOfFameCategory>('strongest');
  const [season, setSeason] = useState<number | 'all'>('all');
  const [data, setData] = useState<HallResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetchHallOfFame(category, season)
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [category, season]);

  return (
    <div className="space-y-5">
      {/* Monumental Temple Header */}
      <div className="overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218]">
        <SectionArtwork section="hall_of_fame" className="min-h-[190px]">
          <div className="flex h-full flex-col justify-end p-5 sm:p-6">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-[#c82832]">
              <Crown className="h-4 w-4" />
              <span>{lang === 'fa' ? 'تالار افتخارات سنکا' : 'SOUL SOCIETY ARCHIVE'}</span>
            </div>
            <h1 className="mt-1 font-display text-2xl font-bold text-[#eceae4] sm:text-3xl">
              {copy.hall.title}
            </h1>
            <p className="mt-1 max-w-2xl text-xs text-[#a8b0bd] sm:text-sm">{copy.hall.subtitle}</p>
          </div>
        </SectionArtwork>
      </div>

      {/* Category & Season Filters */}
      <div className="space-y-3 rounded-2xl border border-[#252b37] bg-[#0f1218] p-4">
        <div className="flex flex-wrap gap-1.5">
          {state.catalog.hallCategories.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => setCategory(c.id)}
              className={`min-h-[36px] rounded-lg px-3 text-xs font-medium transition-colors ${
                category === c.id
                  ? 'bg-[#9e1c24] text-[#eceae4]'
                  : 'border border-[#252b37] bg-[#161a23] text-[#a8b0bd] hover:text-[#eceae4]'
              }`}
            >
              {lang === 'fa' ? c.label_fa : c.label_en}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#252b37] pt-3">
          <div className="flex flex-wrap gap-1.5">
            {(['all', 4, 3, 2, 1, 0] as const).map((s) => (
              <button
                key={String(s)}
                type="button"
                onClick={() => setSeason(s)}
                className={`min-h-[34px] rounded-lg px-2.5 text-[11px] font-semibold ${
                  season === s
                    ? 'bg-[#eceae4] text-[#08090c]'
                    : 'border border-[#252b37] bg-[#08090c] text-[#a8b0bd]'
                }`}
              >
                {s === 'all'
                  ? copy.hall.seasonAll
                  : s === 0
                    ? copy.hall.eternal
                    : `${copy.hall.seasonLabel} ${fmtNum(s, lang)}`}
              </button>
            ))}
          </div>
          {data?.eligibility && (
            <p className="text-[11px] text-[#a8b0bd]">{data.eligibility[lang]}</p>
          )}
        </div>
      </div>

      {/* Champion Monuments Grid */}
      {loading ? (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-36 animate-pulse rounded-2xl border border-[#252b37] bg-[#0f1218]" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {(data?.records || []).map((rec) => (
            <div
              key={rec.id}
              className="flex flex-col justify-between rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 transition-colors hover:border-[#a8b0bd]/50"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <span className="font-mono-num text-xs font-bold text-[#c82832]">
                    #{fmtNum(rec.rank, lang)} ·{' '}
                    {rec.season === 0
                      ? copy.hall.eternal
                      : `${copy.hall.seasonLabel} ${fmtNum(rec.season, lang)}`}
                  </span>
                  <span className="text-[11px] text-[#a8b0bd]">{rec.achievedAt}</span>
                </div>
                <h3 className="mt-1.5 font-display text-lg font-bold text-[#eceae4]">{rec.name}</h3>
                <p className="text-xs text-[#a8b0bd]">
                  {lang === 'fa' ? rec.title_fa : rec.title_en} · {rec.guild}
                </p>
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-[#252b37] pt-3">
                <div>
                  <div className="text-[11px] text-[#a8b0bd]">
                    {lang === 'fa' ? rec.statLabel_fa : rec.statLabel_en}
                  </div>
                  <div className="font-mono-num text-sm font-bold text-[#eceae4]">{rec.statValue}</div>
                </div>
                {rec.userId && (
                  <button
                    type="button"
                    onClick={() => onInspectPlayer(rec.userId!)}
                    className="flex min-h-[34px] items-center gap-1 rounded-lg border border-[#252b37] bg-[#161a23] px-2.5 text-[11px] text-[#eceae4] hover:border-[#a8b0bd]"
                  >
                    <Eye className="h-3 w-3" />
                    <span>{copy.events.inspect}</span>
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
