import React, { useState } from 'react';
import {
  Flame,
  Palette,
  ScrollText,
  Send,
  Shield,
  Sparkles,
} from 'lucide-react';
import type { Lang } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import type { ClientState, NavTab } from './types.js';
import { Hero } from './Hero.js';
import { SectionArtwork } from './SectionArtwork.js';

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
      <Hero
        state={state} lang={lang} copy={copy} busy={busy} dailyDone={dailyDone}
        onBattle={() => onNavigate('battle')} onExplore={onExplore} onDaily={onClaimDaily}
      />

      <button type="button" onClick={() => onNavigate('studio')} className="group flex w-full items-center justify-between gap-4 overflow-hidden rounded-2xl border border-[#39433D] bg-[radial-gradient(circle_at_85%_20%,#7C897833,transparent_35%),linear-gradient(110deg,#171C19,#0B0F0C)] p-4 text-left transition hover:border-[#87917D]">
        <span className="flex min-w-0 items-center gap-3">
          <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-[#87917D]/50 bg-[#39463B]/40 text-[#B9C1BD]"><Palette className="h-5 w-5" /></span>
          <span className="min-w-0"><span className="block text-[10px] tracking-[0.22em] text-[#87917D]">SENKA CREATION LAB</span><span className="mt-1 block truncate text-sm font-semibold text-[#E7E8DF]">{lang === 'fa' ? 'کارگاه طراحی شخصیت و زانپاکوتو' : 'Character & Zanpakutō Studio'}</span><span className="mt-1 block text-[11px] text-[#AAB3A8]">{lang === 'fa' ? 'پروفایل، اسکین و کاتانای اختصاصی خودت را بساز' : 'Create your own profile, skin and custom blade'}</span></span>
        </span>
        <span className="shrink-0 text-xs text-[#B9C1BD]">{lang === 'fa' ? 'ورود' : 'ENTER'} →</span>
      </button>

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
            className="block w-full overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218] text-start transition-colors hover:border-[#4D594D]/70"
          >
            <SectionArtwork section="world_boss" className="p-4 sm:p-5">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#87917D]">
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
                <span className="shrink-0 rounded-lg border border-[#4D594D] bg-[#4D594D]/20 px-3 py-1.5 text-xs font-semibold text-[#eceae4]">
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
                  <div className="h-full bg-[#87917D]" style={{ width: `${bossHpPct}%` }} />
                </div>
              </div>
            </SectionArtwork>
          </button>

          {/* Active Missions */}
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
                <ScrollText className="h-4 w-4 text-[#87917D]" />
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
                          ? 'bg-[#4D594D] text-[#eceae4] hover:bg-[#87917D]'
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
                className="min-h-[42px] flex-1 rounded-xl border border-[#252b37] bg-[#08090c] px-3 text-xs text-[#eceae4] placeholder:text-[#687080] focus:border-[#87917D] focus:outline-none"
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
