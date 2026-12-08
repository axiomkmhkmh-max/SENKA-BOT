import React, { useState } from 'react';
import { Compass, Flame, MapPin, ShieldAlert, Swords } from 'lucide-react';
import type { Lang, WorldRealm } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import type { ClientState } from './types.js';
import { SectionArtwork } from './SectionArtwork.js';

interface WorldMapViewProps {
  state: ClientState;
  lang: Lang;
  copy: CopyDict;
  busy: boolean;
  onTravel: (locationId: string) => Promise<void>;
  onExplore: () => Promise<void>;
  onHitBoss: () => Promise<void>;
}

export const WorldMapView: React.FC<WorldMapViewProps> = ({
  state,
  lang,
  copy,
  busy,
  onTravel,
  onExplore,
  onHitBoss,
}) => {
  const ch = state.character!;
  const currentLoc = state.derived!.location;
  const [selectedRealm, setSelectedRealm] = useState<WorldRealm>(currentLoc.realm);

  const zones = state.catalog.locations.filter((l) => l.realm === selectedRealm);
  const boss = state.world.activeBoss;
  const bossPct = Math.max(0, Math.min(100, Math.round((boss.hp / Math.max(1, boss.max_hp)) * 100)));
  const topContributors = Object.values(boss.contributors)
    .sort((a, b) => b.damage - a.damage)
    .slice(0, 4);

  return (
    <div className="space-y-5">
      {/* Header & Global World Equilibrium */}
      <div className="flex flex-wrap items-end justify-between gap-3 rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
        <div>
          <h1 className="font-display text-xl font-bold text-[#eceae4]">{copy.world.title}</h1>
          <p className="mt-0.5 text-xs text-[#a8b0bd]">{copy.world.subtitle}</p>
        </div>
        <div className="flex flex-wrap items-center gap-4 text-xs text-[#a8b0bd]">
          <span className="font-mono-num">
            {copy.world.threat}: <strong className="text-[#87917D]">{fmtNum(state.world.threat, lang)}%</strong>
          </span>
          <span className="font-mono-num">
            {copy.world.stability}: <strong className="text-[#eceae4]">{fmtNum(state.world.stability, lang)}%</strong>
          </span>
          <span className="font-mono-num">
            {copy.world.reishi}: <strong className="text-[#eceae4]">{fmtNum(state.world.reishi, lang)}%</strong>
          </span>
        </div>
      </div>

      {/* 3 Realm Selector Cards with Bespoke Artwork */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
        {state.catalog.realms.map((realm) => {
          const active = selectedRealm === realm.id;
          return (
            <button
              key={realm.id}
              type="button"
              onClick={() => setSelectedRealm(realm.id)}
              className={`overflow-hidden rounded-2xl border text-start transition-colors ${
                active ? 'border-[#87917D] ring-1 ring-[#87917D]/50' : 'border-[#252b37] hover:border-[#a8b0bd]/40'
              }`}
            >
              <SectionArtwork section={realm.id} className="h-36">
                <div className="flex h-full flex-col justify-end p-4">
                  <div className="font-display text-base font-bold text-[#eceae4]">
                    {lang === 'fa' ? realm.name_fa : realm.name_en}
                  </div>
                  <div className="text-[11px] text-[#a8b0bd]">
                    {lang === 'fa' ? realm.subtitle_fa : realm.subtitle_en}
                  </div>
                </div>
              </SectionArtwork>
            </button>
          );
        })}
      </div>

      {/* Interactive Zones of Selected Realm */}
      <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-display text-sm font-semibold text-[#eceae4]">{copy.world.zonesHeading}</h2>
          <button
            type="button"
            disabled={busy}
            onClick={onExplore}
            className="flex min-h-[40px] items-center gap-1.5 rounded-xl bg-[#4D594D] px-3.5 text-xs font-semibold text-[#eceae4] hover:bg-[#87917D] disabled:opacity-50"
          >
            <Compass className="h-3.5 w-3.5" />
            <span>{copy.world.exploreCost}</span>
          </button>
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {zones.map((loc) => {
            const isHere = ch.location === loc.id;
            const locked = ch.level < loc.level;
            return (
              <div
                key={loc.id}
                className={`flex flex-col justify-between rounded-xl border p-4 ${
                  isHere ? 'border-[#87917D] bg-[#4D594D]/10' : 'border-[#252b37] bg-[#161a23]/70'
                }`}
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <MapPin className={`h-4 w-4 shrink-0 ${isHere ? 'text-[#87917D]' : 'text-[#a8b0bd]'}`} />
                      <h3 className="text-sm font-semibold text-[#eceae4]">
                        {lang === 'fa' ? loc.fa : loc.en}
                      </h3>
                    </div>
                    <span className="font-mono-num text-[11px] text-[#a8b0bd]">
                      {copy.world.levelReq} {fmtNum(loc.level, lang)}
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs text-[#a8b0bd]">
                    {lang === 'fa' ? loc.desc_fa : loc.desc_en}
                  </p>
                  <div className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-[#a8b0bd]">
                    <span className="text-[#87917D]">
                      {copy.world.danger}: {lang === 'fa' ? loc.danger_fa : loc.danger}
                    </span>
                    <span>·</span>
                    <span>
                      {loc.enemies.map((e) => (lang === 'fa' ? e.fa : e.en)).join(' · ')}
                    </span>
                  </div>
                </div>

                <div className="mt-3 flex items-center justify-end gap-2">
                  <button
                    type="button"
                    disabled={busy || isHere || locked}
                    onClick={() => onTravel(loc.id)}
                    className={`min-h-[38px] rounded-lg px-3.5 text-xs font-semibold transition-colors ${
                      isHere
                        ? 'border border-[#87917D] text-[#eceae4]'
                        : locked
                          ? 'border border-[#252b37] text-[#687080]'
                          : 'bg-[#1f2532] text-[#eceae4] hover:bg-[#4D594D]'
                    }`}
                  >
                    {isHere ? copy.world.here : locked ? `Lv.${fmtNum(loc.level, lang)}` : copy.world.travel}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* World Boss Incursion Arena */}
      <div className="overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218]">
        <SectionArtwork section="world_boss" className="p-5 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="max-w-xl">
              <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#87917D]">
                <Flame className="h-4 w-4" />
                <span>{copy.world.worldBossHeading}</span>
              </div>
              <h2 className="mt-1 font-display text-2xl font-bold text-[#eceae4]">
                {lang === 'fa' ? boss.name_fa : boss.name_en} · Lv.{fmtNum(boss.level, lang)}
              </h2>
              <p className="mt-1 text-xs text-[#a8b0bd]">
                {lang === 'fa' ? boss.epi_fa : boss.epi_en}
              </p>
            </div>

            <button
              type="button"
              disabled={busy}
              onClick={onHitBoss}
              className="flex min-h-[46px] items-center gap-2 rounded-xl bg-[#4D594D] px-5 text-xs font-semibold text-[#eceae4] shadow-lg transition-colors hover:bg-[#87917D] disabled:opacity-50"
            >
              <Swords className="h-4 w-4" />
              <span>{copy.world.strikeBoss}</span>
            </button>
          </div>

          <div className="mt-4">
            <div className="mb-1 flex justify-between text-xs font-mono-num text-[#eceae4]">
              <span>HP</span>
              <span>
                {fmtNum(boss.hp, lang)} / {fmtNum(boss.max_hp, lang)} ({fmtNum(bossPct, lang)}%)
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#161a23]">
              <div className="h-full bg-[#87917D] transition-all" style={{ width: `${bossPct}%` }} />
            </div>
          </div>

          {topContributors.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-3 border-t border-[#252b37]/80 pt-3 text-xs text-[#a8b0bd]">
              {topContributors.map((c, idx) => (
                <span key={c.name} className="font-mono-num">
                  #{fmtNum(idx + 1, lang)} {c.name}: <strong className="text-[#eceae4]">{fmtNum(c.damage, lang)}</strong>
                </span>
              ))}
            </div>
          )}
        </SectionArtwork>
      </div>

      {/* Dimensional Rifts & Active Invasions */}
      <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
        <h2 className="mb-3 flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
          <ShieldAlert className="h-4 w-4 text-[#87917D]" />
          <span>{copy.events.worldEventsTitle}</span>
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {state.events.map((ev) => {
            const pct = Math.min(100, Math.round((ev.progress / Math.max(1, ev.goal)) * 100));
            return (
              <div key={ev.id} className="rounded-xl border border-[#252b37] bg-[#161a23]/60 p-3.5">
                <div className="text-xs font-semibold text-[#eceae4]">
                  {lang === 'fa' ? ev.title_fa : ev.title_en}
                </div>
                <p className="mt-1 text-[11px] text-[#a8b0bd]">{lang === 'fa' ? ev.desc_fa : ev.desc_en}</p>
                <div className="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-[#08090c]">
                  <div className="h-full bg-[#87917D]" style={{ width: `${pct}%` }} />
                </div>
                <div className="mt-1.5 flex justify-between font-mono-num text-[11px] text-[#a8b0bd]">
                  <span>{ev.status.toUpperCase()}</span>
                  <span>
                    {fmtNum(ev.progress, lang)}/{fmtNum(ev.goal, lang)}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
