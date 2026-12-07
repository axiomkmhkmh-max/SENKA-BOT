import React, { useState } from 'react';
import { Award, Check, Copy, Flame, Plus, Sparkles, Swords } from 'lucide-react';
import type { Lang, StatKey } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import type { ClientState } from './types.js';
import { ProfileAvatar, SectionArtwork } from './SectionArtwork.js';

interface CharacterPowersViewProps {
  state: ClientState;
  lang: Lang;
  copy: CopyDict;
  busy: boolean;
  onUpgradeStat: (stat: StatKey) => Promise<void>;
  onTrainBlade: () => Promise<void>;
  onEvolve: () => Promise<void>;
  onLearnKido: (kind: 'had' | 'bak', num: number) => Promise<void>;
  onEquipFrame: (frameId: string) => Promise<void>;
}

export const CharacterPowersView: React.FC<CharacterPowersViewProps> = ({
  state,
  lang,
  copy,
  busy,
  onUpgradeStat,
  onTrainBlade,
  onEvolve,
  onLearnKido,
  onEquipFrame,
}) => {
  const [subTab, setSubTab] = useState<'profile' | 'powers' | 'achievements'>('profile');
  const [copied, setCopied] = useState(false);

  const ch = state.character!;
  const d = state.derived!;
  const raceDef = state.catalog.races.find((r) => r.key === ch.race)!;
  const relLabel = state.catalog.releaseNames[ch.race]?.[lang] || 'Bankai';

  const handleCopyCard = async () => {
    const text = `SENKA · ${ch.name} | ${d.raceName} (${d.title}) · Lv.${ch.level} · Power ${d.power} · Rating ${ch.rating} (${d.rank})`;
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Ignore clipboard failures in restricted iframes
    }
  };

  return (
    <div className="space-y-5">
      {/* Sub-navigation */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#252b37] bg-[#0f1218] p-4">
        <div className="flex items-center gap-3">
          <ProfileAvatar name={ch.name} race={d.raceName} frame={ch.activeFrame} size="md" />
          <div>
            <h1 className="font-display text-lg font-bold text-[#eceae4]">
              {ch.name} · Lv.{fmtNum(ch.level, lang)}
            </h1>
            <p className="text-xs text-[#a8b0bd]">
              {d.raceName} · {d.title} · {d.rank}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {(['profile', 'powers', 'achievements'] as const).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setSubTab(t)}
              className={`min-h-[38px] rounded-lg px-3 text-xs font-medium ${
                subTab === t
                  ? 'bg-[#9e1c24] text-[#eceae4]'
                  : 'border border-[#252b37] bg-[#161a23] text-[#a8b0bd]'
              }`}
            >
              {t === 'profile'
                ? copy.character.profileTab
                : t === 'powers'
                  ? copy.character.powersTab
                  : copy.character.achievementsTab}
            </button>
          ))}
        </div>
      </div>

      {subTab === 'profile' && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Stat Allocation */}
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5 lg:col-span-6">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="font-display text-sm font-semibold text-[#eceae4]">
                {copy.character.statPoints}:{' '}
                <span className="font-mono-num text-[#c82832]">{fmtNum(ch.points, lang)}</span>
              </h2>
              <button
                type="button"
                onClick={handleCopyCard}
                className="flex min-h-[34px] items-center gap-1.5 rounded-lg border border-[#252b37] bg-[#161a23] px-2.5 text-xs text-[#eceae4]"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-[#c82832]" /> : <Copy className="h-3.5 w-3.5" />}
                <span>{copied ? copy.character.copied : copy.character.shareCard}</span>
              </button>
            </div>

            <div className="space-y-2.5">
              {state.catalog.statsList.map((stat) => {
                const bonus = d.equipBonuses.stats[stat] || 0;
                return (
                  <div
                    key={stat}
                    className="flex items-center justify-between rounded-xl border border-[#252b37] bg-[#161a23]/70 px-3.5 py-2.5"
                  >
                    <div>
                      <div className="text-xs font-semibold text-[#eceae4]">
                        {state.catalog.statIcons[stat]} {state.catalog.statLabels[stat][lang]}
                      </div>
                      <div className="font-mono-num text-xs text-[#a8b0bd]">
                        {fmtNum(ch.stats[stat], lang)}
                        {bonus > 0 ? ` (+${fmtNum(bonus, lang)} Gear)` : ''}
                      </div>
                    </div>
                    <button
                      type="button"
                      disabled={busy || ch.points <= 0}
                      onClick={() => onUpgradeStat(stat)}
                      className="flex min-h-[38px] items-center gap-1 rounded-lg bg-[#9e1c24] px-3 text-xs font-semibold text-[#eceae4] hover:bg-[#c82832] disabled:opacity-40"
                    >
                      <Plus className="h-3.5 w-3.5" />
                      <span>{copy.character.allocate}</span>
                    </button>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Five-Stage Evolution Path */}
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5 lg:col-span-6">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="font-display text-sm font-semibold text-[#eceae4]">
                {copy.character.evolutionPath}
              </h2>
              {d.nextEvoLevel ? (
                <button
                  type="button"
                  disabled={busy || ch.level < d.nextEvoLevel || ch.coins < (d.nextEvoCost || 0)}
                  onClick={onEvolve}
                  className="min-h-[38px] rounded-lg bg-[#9e1c24] px-3 text-xs font-semibold text-[#eceae4] hover:bg-[#c82832] disabled:opacity-45"
                >
                  {copy.character.advanceStage} (Lv.{fmtNum(d.nextEvoLevel, lang)} · {fmtNum(d.nextEvoCost || 0, lang)} 🪙)
                </button>
              ) : (
                <span className="text-xs font-semibold text-[#eceae4]">{copy.character.maxStage}</span>
              )}
            </div>
            <div className="space-y-2">
              {raceDef.evo.map((stage, idx) => {
                const unlocked = ch.evo >= idx;
                const reqLv = state.catalog.levelGates[idx] || 1;
                return (
                  <div
                    key={stage.en}
                    className={`rounded-xl border px-3.5 py-2.5 ${
                      unlocked
                        ? 'border-[#c82832]/60 bg-[#9e1c24]/10'
                        : 'border-[#252b37] bg-[#161a23]/50 opacity-70'
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-[#eceae4]">
                        {fmtNum(idx + 1, lang)}. {lang === 'fa' ? stage.fa : stage.en}
                      </span>
                      <span className="font-mono-num text-[11px] text-[#a8b0bd]">
                        Lv.{fmtNum(reqLv, lang)}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11px] text-[#a8b0bd]">
                      {lang === 'fa' ? stage.desc_fa : stage.desc_en}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {subTab === 'powers' && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Zanpakutō Shrine */}
          <div className="overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218] lg:col-span-5">
            <SectionArtwork section="zanpakuto" className="h-56">
              <div className="flex h-full flex-col justify-end p-5">
                <div className="text-[11px] uppercase tracking-widest text-[#c82832]">
                  {copy.character.jinzenTitle}
                </div>
                <h2 className="mt-1 font-display text-2xl font-bold text-[#eceae4]">
                  {lang === 'fa' ? ch.zanpakutoName_fa : ch.zanpakutoName_en}
                </h2>
                <p className="mt-1 text-xs text-[#a8b0bd]">
                  {copy.dashboard.shikai}: {ch.shikaiUnlocked ? copy.dashboard.unlocked : copy.dashboard.sealed} ·{' '}
                  {relLabel}: {ch.bankaiUnlocked ? copy.dashboard.unlocked : copy.dashboard.sealed}
                </p>
              </div>
            </SectionArtwork>
            <div className="space-y-3 p-5">
              <div className="flex justify-between font-mono-num text-xs text-[#a8b0bd]">
                <span>{copy.dashboard.zanpakutoBond}</span>
                <span className="text-[#eceae4]">{fmtNum(ch.bond, lang)} / {fmtNum(500, lang)}</span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-[#161a23]">
                <div className="h-full bg-[#c82832]" style={{ width: `${Math.min(100, (ch.bond / 500) * 100)}%` }} />
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={onTrainBlade}
                className="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl bg-[#9e1c24] text-xs font-semibold text-[#eceae4] hover:bg-[#c82832] disabled:opacity-50"
              >
                <Flame className="h-4 w-4" />
                <span>
                  {copy.character.jinzenBtn} · {fmtNum(120 + ch.bond * 3, lang)} 🪙
                </span>
              </button>
            </div>
          </div>

          {/* Kidō Spellbook */}
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5 lg:col-span-7">
            <h2 className="mb-3 flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
              <Sparkles className="h-4 w-4 text-[#c82832]" />
              <span>{copy.character.kidoGrimoire}</span>
            </h2>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <div className="text-xs font-semibold text-[#a8b0bd]">{copy.battle.hadoHeading}</div>
                {state.catalog.hadoSpells.map((sp) => {
                  const known = ch.kido.had.includes(sp.num);
                  const cost = sp.num * 35 + 150;
                  return (
                    <div
                      key={sp.num}
                      className="flex items-center justify-between rounded-xl border border-[#252b37] bg-[#161a23]/60 px-3 py-2"
                    >
                      <div>
                        <div className="text-xs font-semibold text-[#eceae4]">
                          #{fmtNum(sp.num, lang)} {lang === 'fa' ? sp.fa : sp.en}
                        </div>
                        <div className="font-mono-num text-[11px] text-[#a8b0bd]">×{sp.mult}</div>
                      </div>
                      <button
                        type="button"
                        disabled={busy || known || ch.coins < cost}
                        onClick={() => onLearnKido('had', sp.num)}
                        className={`min-h-[34px] rounded-lg px-2.5 text-[11px] font-semibold ${
                          known ? 'border border-[#252b37] text-[#a8b0bd]' : 'bg-[#9e1c24] text-[#eceae4] disabled:opacity-45'
                        }`}
                      >
                        {known ? copy.character.learned : `${copy.character.learnSpell} (${fmtNum(cost, lang)} 🪙)`}
                      </button>
                    </div>
                  );
                })}
              </div>

              <div className="space-y-2">
                <div className="text-xs font-semibold text-[#a8b0bd]">{copy.battle.bakudoHeading}</div>
                {state.catalog.bakudoSpells.map((sp) => {
                  const known = ch.kido.bak.includes(sp.num);
                  const cost = sp.num * 35 + 150;
                  return (
                    <div
                      key={sp.num}
                      className="flex items-center justify-between rounded-xl border border-[#252b37] bg-[#161a23]/60 px-3 py-2"
                    >
                      <div>
                        <div className="text-xs font-semibold text-[#eceae4]">
                          #{fmtNum(sp.num, lang)} {lang === 'fa' ? sp.fa : sp.en}
                        </div>
                        <div className="font-mono-num text-[11px] text-[#a8b0bd]">Shield ×{sp.shield}</div>
                      </div>
                      <button
                        type="button"
                        disabled={busy || known || ch.coins < cost}
                        onClick={() => onLearnKido('bak', sp.num)}
                        className={`min-h-[34px] rounded-lg px-2.5 text-[11px] font-semibold ${
                          known ? 'border border-[#252b37] text-[#a8b0bd]' : 'bg-[#9e1c24] text-[#eceae4] disabled:opacity-45'
                        }`}
                      >
                        {known ? copy.character.learned : `${copy.character.learnSpell} (${fmtNum(cost, lang)} 🪙)`}
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      {subTab === 'achievements' && (
        <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
          <h2 className="mb-3 flex items-center gap-2 font-display text-sm font-semibold text-[#eceae4]">
            <Award className="h-4 w-4 text-[#c82832]" />
            <span>{copy.character.framesHeading}</span>
          </h2>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
            {d.achievements.map((ach) => {
              const active = ch.activeFrame === ach.frameId;
              return (
                <div
                  key={ach.id}
                  className={`flex flex-col justify-between rounded-xl border p-4 ${
                    ach.unlocked ? 'border-[#a8b0bd]/40 bg-[#161a23]' : 'border-[#252b37] bg-[#08090c] opacity-70'
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-[#eceae4]">
                        {lang === 'fa' ? ach.name_fa : ach.name_en}
                      </span>
                      <span className="font-mono-num text-[11px] text-[#a8b0bd]">
                        {fmtNum(ach.current, lang)}/{fmtNum(ach.target, lang)}
                      </span>
                    </div>
                    <p className="mt-1 text-[11px] text-[#a8b0bd]">
                      {lang === 'fa' ? ach.desc_fa : ach.desc_en}
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={busy || !ach.unlocked || active}
                    onClick={() => onEquipFrame(ach.frameId)}
                    className={`mt-3 min-h-[36px] rounded-lg text-xs font-semibold ${
                      active
                        ? 'border border-[#c82832] text-[#eceae4]'
                        : ach.unlocked
                          ? 'bg-[#9e1c24] text-[#eceae4] hover:bg-[#c82832]'
                          : 'border border-[#252b37] text-[#687080]'
                    }`}
                  >
                    {active
                      ? copy.character.activeFrame
                      : ach.unlocked
                        ? copy.character.equipFrame
                        : copy.character.lockedFrame}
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
