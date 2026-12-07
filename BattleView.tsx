import React, { useState } from 'react';
import { Flame, RotateCcw, Shield, Sparkles, Swords, Zap } from 'lucide-react';
import type { Lang } from './data.js';
import type { BattleState } from './engine.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import type { ClientState } from './types.js';
import { SectionArtwork } from './SectionArtwork.js';

interface BattleViewProps {
  state: ClientState;
  lastBattle: BattleState | null;
  lang: Lang;
  copy: CopyDict;
  busy: boolean;
  onStartBattle: (mode: 'wild' | 'elite' | 'tower' | 'dungeon' | 'duel', opponentId?: string) => Promise<void>;
  onAction: (sid: string, action: string, num?: number) => Promise<void>;
  onFlee: () => Promise<void>;
  onClearLastBattle: () => void;
}

export const BattleView: React.FC<BattleViewProps> = ({
  state,
  lastBattle,
  lang,
  copy,
  busy,
  onStartBattle,
  onAction,
  onFlee,
  onClearLastBattle,
}) => {
  const ch = state.character!;
  const [mode, setMode] = useState<'wild' | 'elite' | 'tower' | 'dungeon' | 'duel'>('wild');
  const [selectedRival, setSelectedRival] = useState<string>(state.rivals[0]?.userId || '');

  const battle = state.activeBattle || lastBattle;
  const sigKey = state.catalog.raceSig[ch.race];
  const sigLabel = state.catalog.sigLabels[sigKey]?.[lang] || copy.battle.actions.sig;
  const releaseLabel = state.catalog.releaseNames[ch.race]?.[lang] || 'Bankai';
  const potionCount = state.inventory.pot_hp_small || 0;

  return (
    <div className="space-y-5">
      {/* Mode Selector Header */}
      <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-xl font-bold text-[#eceae4]">{copy.battle.title}</h1>
            <p className="mt-0.5 text-xs text-[#a8b0bd]">
              {copy.battle.statsHeading}: {fmtNum(ch.wins, lang)}W · {fmtNum(ch.losses, lang)}L · {copy.battle.towerFloor}{' '}
              {fmtNum(ch.towerFloor, lang)} (Best {fmtNum(ch.towerBestFloor, lang)})
            </p>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {(['wild', 'elite', 'tower', 'dungeon', 'duel'] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMode(m)}
                className={`min-h-[38px] rounded-lg px-3 text-xs font-medium transition-colors ${
                  mode === m
                    ? 'bg-[#9e1c24] text-[#eceae4]'
                    : 'border border-[#252b37] bg-[#161a23] text-[#a8b0bd] hover:text-[#eceae4]'
                }`}
              >
                {copy.battle.modes[m]}
              </button>
            ))}
          </div>
        </div>

        {!state.activeBattle && (
          <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-[#252b37] pt-4">
            {mode === 'duel' && (
              <select
                value={selectedRival}
                onChange={(e) => setSelectedRival(e.target.value)}
                aria-label={copy.battle.pickOpponent}
                className="min-h-[44px] rounded-xl border border-[#252b37] bg-[#08090c] px-3 text-xs text-[#eceae4]"
              >
                {state.rivals.map((r) => (
                  <option key={r.userId} value={r.userId}>
                    {r.name} · Lv.{r.level} · {r.rating}
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              disabled={busy}
              onClick={() => {
                onClearLastBattle();
                onStartBattle(mode, mode === 'duel' ? selectedRival : undefined);
              }}
              className="flex min-h-[46px] items-center gap-2 rounded-xl bg-[#9e1c24] px-5 text-xs font-semibold text-[#eceae4] transition-colors hover:bg-[#c82832] disabled:opacity-50"
            >
              <Swords className="h-4 w-4" />
              <span>
                {copy.battle.startBattle} · {copy.battle.modes[mode]}
              </span>
            </button>
          </div>
        )}
      </div>

      {/* Live Battle Stage */}
      {battle && (
        <div className="space-y-4">
          <div className="overflow-hidden rounded-2xl border border-[#252b37] bg-[#0f1218]">
            <SectionArtwork section="battle" className="p-4 sm:p-6">
              <div className="mb-4 flex items-center justify-between text-xs text-[#a8b0bd]">
                <span className="font-mono-num uppercase tracking-wider text-[#eceae4]">
                  {copy.battle.modes[battle.kind]} · {copy.battle.turn} {fmtNum(battle.turn, lang)}
                </span>
                {battle.status === 'active' && (
                  <button
                    type="button"
                    disabled={busy}
                    onClick={onFlee}
                    className="rounded-lg border border-[#252b37] bg-[#08090c]/80 px-2.5 py-1 text-[11px] text-[#a8b0bd] hover:text-[#eceae4]"
                  >
                    {copy.battle.actions.flee}
                  </button>
                )}
              </div>

              {/* Combatant Bars */}
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {/* Player */}
                <div className="rounded-xl border border-[#252b37] bg-[#08090c]/85 p-4">
                  <div className="flex items-center justify-between">
                    <span className="font-display text-base font-bold text-[#eceae4]">{battle.a.name}</span>
                    <span className="font-mono-num text-xs text-[#a8b0bd]">Lv.{fmtNum(battle.a.level, lang)}</span>
                  </div>

                  {/* HP */}
                  <div className="mt-2.5">
                    <div className="mb-1 flex justify-between font-mono-num text-[11px] text-[#a8b0bd]">
                      <span>HP {battle.a.shield > 0 ? `(+${fmtNum(battle.a.shield, lang)} Shield)` : ''}</span>
                      <span className="text-[#eceae4]">
                        {fmtNum(battle.a.hp, lang)} / {fmtNum(battle.a.max_hp, lang)}
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-[#161a23]">
                      <div
                        className="h-full bg-[#c82832] transition-all"
                        style={{ width: `${Math.max(0, Math.min(100, (battle.a.hp / Math.max(1, battle.a.max_hp)) * 100))}%` }}
                      />
                    </div>
                  </div>

                  {/* Reiatsu & Release Gauge */}
                  <div className="mt-2.5 grid grid-cols-2 gap-3">
                    <div>
                      <div className="mb-1 flex justify-between font-mono-num text-[11px] text-[#a8b0bd]">
                        <span>Reiatsu</span>
                        <span>{fmtNum(battle.a.re, lang)}</span>
                      </div>
                      <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#161a23]">
                        <div
                          className="h-full bg-[#a8b0bd]"
                          style={{ width: `${Math.max(0, Math.min(100, (battle.a.re / Math.max(1, battle.a.max_re)) * 100))}%` }}
                        />
                      </div>
                    </div>
                    <div>
                      <div className="mb-1 flex justify-between font-mono-num text-[11px] text-[#a8b0bd]">
                        <span>{copy.battle.spiritGauge}</span>
                        <span className={battle.a.x.gauge >= 100 ? 'font-bold text-[#c82832]' : ''}>
                          {fmtNum(battle.a.x.gauge, lang)}%
                        </span>
                      </div>
                      <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#161a23]">
                        <div
                          className="h-full bg-[#9e1c24]"
                          style={{ width: `${Math.min(100, battle.a.x.gauge)}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </div>

                {/* Enemy */}
                <div className="rounded-xl border border-[#252b37] bg-[#08090c]/85 p-4">
                  <div className="flex items-center justify-between">
                    <span className="font-display text-base font-bold text-[#eceae4]">{battle.b.name}</span>
                    <span className="font-mono-num text-xs text-[#a8b0bd]">Lv.{fmtNum(battle.b.level, lang)}</span>
                  </div>
                  <div className="mt-2.5">
                    <div className="mb-1 flex justify-between font-mono-num text-[11px] text-[#a8b0bd]">
                      <span>HP</span>
                      <span className="text-[#eceae4]">
                        {fmtNum(battle.b.hp, lang)} / {fmtNum(battle.b.max_hp, lang)}
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-[#161a23]">
                      <div
                        className="h-full bg-[#eceae4]/80 transition-all"
                        style={{ width: `${Math.max(0, Math.min(100, (battle.b.hp / Math.max(1, battle.b.max_hp)) * 100))}%` }}
                      />
                    </div>
                  </div>
                  {battle.b.x.charge > 0 && (
                    <div className="mt-2.5 text-xs font-semibold text-[#c82832]">
                      Cero Charging — Strike Hard or Guard
                    </div>
                  )}
                </div>
              </div>
            </SectionArtwork>
          </div>

          {/* Action Controls or Outcome Summary */}
          {battle.status === 'active' ? (
            <div className="space-y-3 rounded-2xl border border-[#252b37] bg-[#0f1218] p-4">
              {battle.a.x.gauge >= state.catalog.gaugeFull && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onAction(battle.sid, 'gx')}
                  className="flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl border border-[#c82832] bg-[#9e1c24] text-sm font-bold text-[#eceae4] shadow-lg transition-colors hover:bg-[#c82832]"
                >
                  <Flame className="h-4 w-4" />
                  <span>{releaseLabel}</span>
                </button>
              )}

              <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onAction(battle.sid, 'atk')}
                  className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-[#9e1c24] px-3 text-xs font-semibold text-[#eceae4] hover:bg-[#c82832]"
                >
                  <Swords className="h-3.5 w-3.5" />
                  <span>{copy.battle.actions.atk}</span>
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onAction(battle.sid, 'hvy')}
                  className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-[#252b37] bg-[#161a23] px-3 text-xs font-semibold text-[#eceae4] hover:border-[#c82832]"
                >
                  <Zap className="h-3.5 w-3.5 text-[#c82832]" />
                  <span>{copy.battle.actions.hvy}</span>
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onAction(battle.sid, 'df')}
                  className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-[#252b37] bg-[#161a23] px-3 text-xs font-semibold text-[#eceae4] hover:border-[#a8b0bd]"
                >
                  <Shield className="h-3.5 w-3.5 text-[#a8b0bd]" />
                  <span>{copy.battle.actions.df}</span>
                </button>
                <button
                  type="button"
                  disabled={busy || battle.a.x.cd > 0}
                  onClick={() => onAction(battle.sid, 'sig')}
                  className="flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-[#252b37] bg-[#161a23] px-3 text-xs font-semibold text-[#eceae4] disabled:opacity-45"
                >
                  <Sparkles className="h-3.5 w-3.5 text-[#c82832]" />
                  <span>
                    {sigLabel}
                    {battle.a.x.cd > 0 ? ` (${battle.a.x.cd})` : ''}
                  </span>
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onAction(battle.sid, 'chant')}
                  className="flex min-h-[44px] items-center justify-center rounded-xl border border-[#252b37] bg-[#161a23] px-3 text-xs font-semibold text-[#eceae4]"
                >
                  {copy.battle.actions.chant}
                </button>
                <button
                  type="button"
                  disabled={busy || potionCount <= 0}
                  onClick={() => onAction(battle.sid, 'pot')}
                  className="flex min-h-[44px] items-center justify-center rounded-xl border border-[#252b37] bg-[#161a23] px-3 text-xs font-semibold text-[#eceae4] disabled:opacity-45"
                >
                  {copy.battle.actions.pot} ({fmtNum(potionCount, lang)})
                </button>
              </div>

              {/* Kidō Bar */}
              <div className="grid grid-cols-1 gap-3 border-t border-[#252b37] pt-3 sm:grid-cols-2">
                <div>
                  <div className="mb-1.5 text-[11px] font-medium text-[#a8b0bd]">{copy.battle.hadoHeading}</div>
                  <div className="flex flex-wrap gap-1.5">
                    {battle.a.kido.had.map((num) => {
                      const sp = state.catalog.hadoSpells.find((s) => s.num === num);
                      if (!sp) return null;
                      return (
                        <button
                          key={num}
                          type="button"
                          disabled={busy}
                          onClick={() => onAction(battle.sid, 'kd', num)}
                          className="min-h-[36px] rounded-lg border border-[#252b37] bg-[#08090c] px-2.5 text-[11px] font-medium text-[#eceae4] hover:border-[#c82832]"
                        >
                          #{fmtNum(num, lang)} {lang === 'fa' ? sp.fa : sp.en}
                        </button>
                      );
                    })}
                  </div>
                </div>
                <div>
                  <div className="mb-1.5 text-[11px] font-medium text-[#a8b0bd]">{copy.battle.bakudoHeading}</div>
                  <div className="flex flex-wrap gap-1.5">
                    {battle.a.kido.bak.map((num) => {
                      const sp = state.catalog.bakudoSpells.find((s) => s.num === num);
                      if (!sp) return null;
                      return (
                        <button
                          key={num}
                          type="button"
                          disabled={busy}
                          onClick={() => onAction(battle.sid, 'bk', num)}
                          className="min-h-[36px] rounded-lg border border-[#252b37] bg-[#08090c] px-2.5 text-[11px] font-medium text-[#eceae4] hover:border-[#a8b0bd]"
                        >
                          #{fmtNum(num, lang)} {lang === 'fa' ? sp.fa : sp.en}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#252b37] bg-[#0f1218] p-5">
              <div>
                <h3 className={`font-display text-lg font-bold ${battle.status === 'win' ? 'text-[#eceae4]' : 'text-[#c82832]'}`}>
                  {battle.status === 'win' ? copy.battle.victory : copy.battle.defeat}
                </h3>
                {battle.rewards && (
                  <p className="mt-1 font-mono-num text-xs text-[#a8b0bd]">
                    +{fmtNum(battle.rewards.xp, lang)} XP · +{fmtNum(battle.rewards.coins, lang)} 🪙
                    {battle.rewards.dropName ? ` · Drop: ${battle.rewards.dropName}` : ''}
                    {battle.rewards.leveledUp ? ` · Level Up +${fmtNum(battle.rewards.leveledUp, lang)}!` : ''}
                  </p>
                )}
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={() => {
                  onClearLastBattle();
                  onStartBattle(battle.kind, battle.kind === 'duel' ? selectedRival : undefined);
                }}
                className="flex min-h-[44px] items-center gap-2 rounded-xl bg-[#9e1c24] px-4 text-xs font-semibold text-[#eceae4] hover:bg-[#c82832]"
              >
                <RotateCcw className="h-4 w-4" />
                <span>{copy.battle.playAgain}</span>
              </button>
            </div>
          )}

          {/* Combat Chronicle */}
          <div className="rounded-2xl border border-[#252b37] bg-[#0f1218] p-4">
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#a8b0bd]">
              {copy.battle.combatLog}
            </h3>
            <div className="max-h-48 space-y-1.5 overflow-y-auto text-xs text-[#eceae4]">
              {battle.log.map((line, i) => (
                <div key={i} className="rounded-lg bg-[#08090c] px-3 py-1.5">
                  {line}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
