import React, { useState } from 'react';
import {
  Compass,
  Flame,
  Gift,
  ScrollText,
  Send,
  Shield,
  Sparkles,
  Swords,
} from 'lucide-react';
import type { Lang } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import type { ClientState, NavTab } from './types.js';
import { ProfileAvatar, SectionArtwork } from './SectionArtwork.js';

interface DashboardViewProps {
  state: ClientState;
  lang: Lang;
  copy: CopyDict;
  busy: boolean;
  onNavigate: (tab: NavTab) => void;
  onExplore: () => Promise<void>;
  onClaimDaily: () => Promise<void>;
  onClaimQuest: (questId: string) => Promise<void>;
  onCommand: (text: string) => Promise<string | null>;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  state,
  lang,
  copy,
  busy,
  onNavigate,
  onExplore,
  onClaimDaily,
  onClaimQuest,
  onCommand,
}) => {
  const [cmdText, setCmdText] = useState('');
  const [cmdReply, setCmdReply] = useState<string | null>(null);

  const ch = state.character!;
  const d = state.derived!;
  const today = new Date().toISOString().slice(0, 10);
  const dailyDone = state.daily?.day === today;
  const xpPct = Math.min(100, Math.round((ch.xp / Math.max(1, d.xpNeed)) * 100));
  const boss = state.world.activeBoss;
  const bossHpPct = Math.max(0, Math.min(100, Math.round((boss.hp / Math.max(1, boss.max_hp)) * 100)));
  const relLabel = state.catalog.releaseNames[ch.race]?.[lang] || copy.dashboard.bankai;

  const submitCommand = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!cmdText.trim()) return;
    const reply = await onCommand(cmdText.trim());
    if (reply) setCmdReply(reply);
    setCmdText('');
  };

  return (
    <div className="space-y-5">
      {/* Primary Hero Sanctum Banner */}
      <div className="overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218]">
        <SectionArtwork section="dashboard" className="min-h-[210px] sm:min-h-[240px]">
          <div className="flex h-full flex-col justify-between p-4 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex items-center gap-3.5">
                <ProfileAvatar name={ch.name} race={d.raceName} frame={ch.activeFrame} size="lg" />
                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-widest text-[#c82832]">
                    {copy.dashboard.heroEyebrow}
                  </div>
                  <h1 className="font-display text-xl font-bold text-[#eceae4] sm:text-2xl">
                    {ch.name}
                  </h1>
                  <p className="text-xs text-[#a8b0bd]">
                    {d.raceName} · {d.title} · {d.guild ? d.guild.name : copy.dashboard.noGuild}
                  </p>
                </div>
              </div>

              <div className="flex flex-col items-end text-end">
                <span className="font-mono-num text-sm font-semibold text-[#eceae4]">
                  Lv. {fmtNum(ch.level, lang)}
                </span>
                <span className="text-xs text-[#a8b0bd]">{d.rank}</span>
                <span className="mt-0.5 text-[11px] text-[#a8b0bd]">
                  {lang === 'fa' ? d.location.fa : d.location.en}
                </span>
              </div>
            </div>

            {/* Vital Progress Bars & Primary Combat Stats */}
            <div className="mt-5 grid grid-cols-1 gap-4 lg:grid-cols-12 lg:items-end">
              <div className="space-y-2 lg:col-span-7">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-[#a8b0bd]">EXP</span>
                  <span className="font-mono-num text-[#eceae4]">
                    {fmtNum(ch.xp, lang)} / {fmtNum(d.xpNeed, lang)} ({fmtNum(xpPct, lang)}%)
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-[#161a23]">
                  <div
                    className="h-full rounded-full bg-[#c82832] transition-all"
                    style={{ width: `${xpPct}%` }}
                  />
                </div>
                <div className="flex flex-wrap items-center gap-x-4 gap-y-1 pt-1 text-xs text-[#a8b0bd]">
                  <span className="font-mono-num">
                    HP <strong className="text-[#eceae4]">{fmtNum(d.hp, lang)}</strong>
                  </span>
                  <span className="font-mono-num">
                    RE <strong className="text-[#eceae4]">{fmtNum(d.reiatsu, lang)}</strong>
                  </span>
                  <span className="font-mono-num">
                    EN <strong className="text-[#eceae4]">{fmtNum(d.energy.en, lang)}/{fmtNum(d.energy.max, lang)}</strong>
                  </span>
                  <span className="font-mono-num">
                    🪙 <strong className="text-[#eceae4]">{fmtNum(ch.coins, lang)}</strong>
                  </span>
                </div>
              </div>

              <div className="flex flex-wrap gap-2 lg:col-span-5 lg:justify-end">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onNavigate('battle')}
                  className="flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-xl bg-[#9e1c24] px-4 text-xs font-semibold text-[#eceae4] transition-colors hover:bg-[#c82832] sm:flex-none"
                >
                  <Swords className="h-4 w-4" />
                  <span>{copy.dashboard.enterBattle}</span>
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={onExplore}
                  className="flex min-h-[44px] flex-1 items-center justify-center gap-2 rounded-xl border border-[#2b3240] bg-[#161a23]/90 px-4 text-xs font-semibold text-[#eceae4] transition-colors hover:border-[#a8b0bd]/50 sm:flex-none"
                >
                  <Compass className="h-4 w-4 text-[#a8b0bd]" />
                  <span>{copy.dashboard.exploreRealm}</span>
                </button>
                <button
                  type="button"
                  disabled={busy || dailyDone}
                  onClick={onClaimDaily}
                  className="flex min-h-[44px] items-center justify-center gap-2 rounded-xl border border-[#2b3240] bg-[#0f1218]/90 px-3.5 text-xs font-medium text-[#eceae4] transition-colors hover:border-[#a8b0bd]/50 disabled:opacity-50"
                >
                  <Gift className="h-4 w-4 text-[#c82832]" />
                  <span>{dailyDone ? copy.dashboard.dailyClaimed : copy.dashboard.dailyTribute}</span>
                </button>
              </div>
            </div>
          </div>
        </SectionArtwork>
      </div>

      {/* Key Metrics Strip (No pill clutter, hairline borders) */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded-xl border border-[#252b37] bg-[#0f1218] p-3.5">
          <div className="text-[11px] text-[#a8b0bd]">{copy.dashboard.combatPower}</div>
          <div className="mt-1 font-mono-num text-xl font-bold text-[#eceae4]">
            {fmtNum(d.power, lang)}
          </div>
          <div className="mt-0.5 text-[11px] text-[#a8b0bd]">
            {lang === 'fa' ? d.weapon.name_fa : d.weapon.name_en} (+{fmtNum(ch.weaponPlus, lang)})
          </div>
        </div>

        <div className="rounded-xl border border-[#252b37] bg-[#0f1218] p-3.5">
          <div className="text-[11px] text-[#a8b0bd]">{copy.dashboard.pvpRating}</div>
          <div className="mt-1 font-mono-num text-xl font-bold text-[#eceae4]">
            {fmtNum(ch.rating, lang)}
          </div>
          <div className="mt-0.5 text-[11px] text-[#a8b0bd]">
            {fmtNum(ch.pvpW, lang)}W · {fmtNum(ch.pvpL, lang)}L
          </div>
        </div>

        <div className="rounded-xl border border-[#252b37] bg-[#0f1218] p-3.5">
          <div className="text-[11px] text-[#a8b0bd]">{copy.dashboard.zanpakutoBond}</div>
          <div className="mt-1 font-mono-num text-xl font-bold text-[#eceae4]">
            {fmtNum(ch.bond, lang)} / {fmtNum(500, lang)}
          </div>
          <div className="mt-0.5 text-[11px] text-[#a8b0bd]">
            {lang === 'fa' ? ch.zanpakutoName_fa : ch.zanpakutoName_en}
          </div>
        </div>

        <div className="rounded-xl border border-[#252b37] bg-[#0f1218] p-3.5">
          <div className="text-[11px] text-[#a8b0bd]">
            {copy.dashboard.shikai} / {relLabel}
          </div>
          <div className="mt-1 text-base font-bold text-[#eceae4]">
            {ch.bankaiUnlocked
              ? relLabel
              : ch.shikaiUnlocked
                ? copy.dashboard.shikai
                : copy.dashboard.sealed}
          </div>
          <div className="mt-0.5 text-[11px] text-[#a8b0bd]">
            {ch.shikaiUnlocked ? copy.dashboard.unlocked : copy.dashboard.sealed} · {ch.bankaiUnlocked ? copy.dashboard.unlocked : copy.dashboard.sealed}
          </div>
        </div>
      </div>

      {/* World Boss Incursion Card + Active Missions */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="space-y-5 lg:col-span-7">
          {/* Active World Boss Banner */}
          <button
            type="button"
            onClick={() => onNavigate('world')}
            className="block w-full overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218] text-start transition-colors hover:border-[#9e1c24]/70"
          >
            <SectionArtwork section="world_boss" className="p-4 sm:p-5">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#c82832]">
                    <Flame className="h-3.5 w-3.5" />
                    <span>{copy.dashboard.worldBossAlert}</span>
                  </div>
                  <div className="mt-1 font-display text-lg font-bold text-[#eceae4]">
                    {lang === 'fa' ? boss.name_fa : boss.name_en} · Lv.{fmtNum(boss.level, lang)}
                  </div>
                  <p className="mt-0.5 text-xs text-[#a8b0bd]">
                    {lang === 'fa' ? boss.epi_fa : boss.epi_en}
                  </p>
                </div>
                <span className="shrink-0 rounded-lg border border-[#9e1c24] bg-[#9e1c24]/20 px-3 py-1.5 text-xs font-semibold text-[#eceae4]">
                  {copy.world.strikeBoss}
                </span>
              </div>
              <div className="mt-3">
                <div className="mb-1 flex justify-between text-[11px] font-mono-num text-[#a8b0bd]">
                  <span>HP</span>
                  <span>
                    {fmtNum(boss.hp, lang)} / {fmtNum(boss.max_hp, lang)} ({fmtNum(bossHpPct, lang)}%)
                  </span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-[#161a23]">
                  <div className="h-full bg-[#c82832]" style={{ width: `${bossHpPct}%` }} />
                </div>
              </div>
            </SectionArtwork>
          </button>

          {/* Active Missions */}
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
                <ScrollText className="h-4 w-4 text-[#c82832]" />
                <span>{copy.dashboard.missionsHeading}</span>
              </h2>
              <button
                type="button"
                onClick={() => onNavigate('events')}
                className="text-xs text-[#a8b0bd] hover:text-[#eceae4]"
              >
                {copy.nav.events}
              </button>
            </div>
            <div className="space-y-2.5">
              {state.quests.slice(0, 5).map((q) => {
                const ready = q.progress >= q.count && !q.claimed;
                return (
                  <div
                    key={q.id}
                    className="flex items-center justify-between gap-3 rounded-xl border border-[#252b37] bg-[#161a23]/60 px-3.5 py-2.5"
                  >
                    <div className="min-w-0">
                      <div className="truncate text-xs font-semibold text-[#eceae4]">
                        {lang === 'fa' ? q.name_fa : q.name_en}
                      </div>
                      <div className="mt-0.5 font-mono-num text-[11px] text-[#a8b0bd]">
                        {fmtNum(q.progress, lang)}/{fmtNum(q.count, lang)} · +{fmtNum(q.xp, lang)} XP · +{fmtNum(q.coins, lang)} 🪙
                      </div>
                    </div>
                    <button
                      type="button"
                      disabled={busy || !ready}
                      onClick={() => onClaimQuest(q.id)}
                      className={`min-h-[36px] shrink-0 rounded-lg px-3 text-xs font-semibold transition-colors ${
                        ready
                          ? 'bg-[#9e1c24] text-[#eceae4] hover:bg-[#c82832]'
                          : 'border border-[#252b37] text-[#a8b0bd] opacity-60'
                      }`}
                    >
                      {q.claimed ? copy.dashboard.claimed : copy.dashboard.claim}
                    </button>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Right Column: Recent Activity + Word Command Console */}
        <div className="space-y-5 lg:col-span-5">
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
            <h2 className="mb-3 flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
              <Sparkles className="h-4 w-4 text-[#a8b0bd]" />
              <span>{copy.dashboard.activityHeading}</span>
            </h2>
            <div className="space-y-2">
              {state.activity.slice(0, 6).map((act) => (
                <div
                  key={act.id}
                  className="rounded-lg border border-[#252b37]/80 bg-[#08090c] px-3 py-2 text-xs text-[#a8b0bd]"
                >
                  {lang === 'fa' ? act.text_fa : act.text_en}
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
            <h2 className="mb-2 flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
              <Shield className="h-4 w-4 text-[#a8b0bd]" />
              <span>SENKA CLI</span>
            </h2>
            <form onSubmit={submitCommand} className="flex gap-2">
              <input
                type="text"
                value={cmdText}
                onChange={(e) => setCmdText(e.target.value)}
                placeholder={copy.dashboard.wordCommandHint}
                className="min-h-[42px] flex-1 rounded-xl border border-[#252b37] bg-[#08090c] px-3 text-xs text-[#eceae4] placeholder:text-[#687080] focus:border-[#c82832] focus:outline-none"
              />
              <button
                type="submit"
                disabled={busy}
                className="flex min-h-[42px] items-center gap-1.5 rounded-xl bg-[#161a23] border border-[#252b37] px-3.5 text-xs font-semibold text-[#eceae4] hover:border-[#a8b0bd]"
              >
                <Send className="h-3.5 w-3.5" />
                <span>{copy.dashboard.sendCommand}</span>
              </button>
            </form>
            {cmdReply && (
              <pre className="mt-2.5 whitespace-pre-wrap rounded-xl border border-[#252b37] bg-[#08090c] p-3 text-xs text-[#eceae4]">
                {cmdReply}
              </pre>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
