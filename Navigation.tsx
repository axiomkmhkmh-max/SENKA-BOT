import React, { useState } from 'react';
import {
  Compass,
  Crown,
  Flame,
  Home,
  Languages,
  Menu,
  Package,
  Shield,
  Sparkles,
  Swords,
  Trophy,
  Users,
  X,
} from 'lucide-react';
import type { Lang } from './data.js';
import type { CopyDict } from './i18n.js';
import { fmtNum } from './i18n.js';
import type { ClientState, NavTab } from './types.js';

interface NavigationProps {
  state: ClientState;
  activeTab: NavTab;
  onTab: (tab: NavTab) => void;
  onToggleLang: () => void;
  copy: CopyDict;
  lang: Lang;
  mode: 'telegram' | 'preview';
}

export const TopBar: React.FC<NavigationProps> = ({
  state,
  activeTab,
  onTab,
  onToggleLang,
  copy,
  lang,
  mode,
}) => {
  const ch = state.character;
  const en = state.derived?.energy;

  const desktopTabs: Array<{ id: NavTab; label: string }> = [
    { id: 'studio', label: copy.nav.studio },
    { id: 'dashboard', label: copy.nav.dashboard },
    { id: 'world', label: copy.nav.world },
    { id: 'battle', label: copy.nav.battle },
    { id: 'character', label: copy.nav.character },
    { id: 'arsenal', label: copy.nav.arsenal },
    { id: 'guild', label: copy.nav.guild },
    { id: 'events', label: copy.nav.events },
    { id: 'hall', label: copy.nav.hall },
    { id: 'leaderboard', label: copy.nav.leaderboard },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-[#252b37] bg-[#08090c]/95 backdrop-blur-md">
      <div className="mx-auto flex h-13 max-w-7xl items-center justify-between gap-2 px-3 sm:px-5">
        {/* Left: Wordmark */}
        <button
          type="button"
          onClick={() => onTab('dashboard')}
          className="flex min-h-[44px] items-center gap-2.5 text-start focus:outline-none"
        >
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#4D594D]/60 bg-[#4D594D]/15 text-[#eceae4]">
            <Swords className="h-4 w-4 text-[#87917D]" />
          </div>
          <div className="leading-tight">
            <div className="font-display text-sm font-bold tracking-widest text-[#eceae4]">
              {copy.brandTitle}
            </div>
            <div className="hidden text-[11px] text-[#a8b0bd] sm:block">
              {mode === 'telegram' ? copy.auth.telegramBadge : copy.auth.previewBadge}
            </div>
          </div>
        </button>

        {/* Center: Desktop Nav */}
        {ch && (
          <nav className="hidden items-center gap-1 xl:flex" aria-label="Primary navigation">
            {desktopTabs.map((t) => {
              const active = activeTab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => onTab(t.id)}
                  className={`min-h-[36px] whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors ${
                    active
                      ? 'bg-[#4D594D] text-[#eceae4]'
                      : 'text-[#a8b0bd] hover:bg-[#161a23] hover:text-[#eceae4]'
                  }`}
                >
                  {t.label}
                </button>
              );
            })}
          </nav>
        )}

        {/* Right: Resources + Language */}
        <div className="flex items-center gap-2">
          {ch && en && (
            <div className="hidden items-center gap-3 text-xs text-[#a8b0bd] sm:flex">
              <span className="font-mono-num">
                EN {fmtNum(en.en, lang)}/{fmtNum(en.max, lang)}
              </span>
              <span className="text-[#252b37]">·</span>
              <span className="font-mono-num text-[#eceae4]">
                {fmtNum(ch.coins, lang)} 🪙
              </span>
            </div>
          )}

          <button
            type="button"
            onClick={onToggleLang}
            aria-label="Switch language"
            className="flex min-h-[40px] items-center gap-1.5 rounded-lg border border-[#252b37] bg-[#0f1218] px-2.5 text-xs font-medium text-[#eceae4] transition-colors hover:border-[#a8b0bd]/50"
          >
            <Languages className="h-3.5 w-3.5 text-[#a8b0bd]" />
            <span>{lang === 'en' ? 'فا' : 'EN'}</span>
          </button>
        </div>
      </div>
    </header>
  );
};

export const BottomNav: React.FC<{
  activeTab: NavTab;
  onTab: (tab: NavTab) => void;
  copy: CopyDict;
}> = ({ activeTab, onTab, copy }) => {
  const [moreOpen, setMoreOpen] = useState(false);

  const primary: Array<{ id: NavTab; label: string; icon: React.ReactNode }> = [
    { id: 'dashboard', label: copy.nav.dashboard, icon: <Home className="h-4 w-4" /> },
    { id: 'world', label: copy.nav.world, icon: <Compass className="h-4 w-4" /> },
    { id: 'battle', label: copy.nav.battle, icon: <Swords className="h-4 w-4" /> },
    { id: 'hall', label: copy.nav.hall, icon: <Crown className="h-4 w-4" /> },
  ];

  const secondary: Array<{ id: NavTab; label: string; icon: React.ReactNode }> = [
    { id: 'studio', label: copy.nav.studio, icon: <Sparkles className="h-4 w-4" /> },
    { id: 'character', label: copy.nav.character, icon: <Sparkles className="h-4 w-4" /> },
    { id: 'arsenal', label: copy.nav.arsenal, icon: <Package className="h-4 w-4" /> },
    { id: 'guild', label: copy.nav.guild, icon: <Users className="h-4 w-4" /> },
    { id: 'events', label: copy.nav.events, icon: <Flame className="h-4 w-4" /> },
    { id: 'leaderboard', label: copy.nav.leaderboard, icon: <Trophy className="h-4 w-4" /> },
  ];

  const isSecondaryActive = secondary.some((s) => s.id === activeTab);

  return (
    <>
      {moreOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/70 backdrop-blur-xs xl:hidden"
          onClick={() => setMoreOpen(false)}
        >
          <div
            className="absolute inset-x-0 bottom-16 mx-auto max-w-md rounded-t-2xl border border-[#252b37] bg-[#0f1218] p-4 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-3 flex items-center justify-between border-b border-[#252b37] pb-2">
              <span className="font-display text-sm font-semibold text-[#eceae4]">{copy.nav.more}</span>
              <button
                type="button"
                onClick={() => setMoreOpen(false)}
                className="flex h-9 w-9 items-center justify-center rounded-lg text-[#a8b0bd] hover:bg-[#161a23]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2">
              {secondary.map((item) => {
                const active = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      onTab(item.id);
                      setMoreOpen(false);
                    }}
                    className={`flex min-h-[46px] items-center gap-2.5 rounded-xl border px-3 text-xs font-medium transition-colors ${
                      active
                        ? 'border-[#87917D] bg-[#4D594D]/20 text-[#eceae4]'
                        : 'border-[#252b37] bg-[#161a23] text-[#a8b0bd] hover:text-[#eceae4]'
                    }`}
                  >
                    <span className={active ? 'text-[#87917D]' : 'text-[#a8b0bd]'}>{item.icon}</span>
                    <span className="truncate">{item.label}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}

      <nav
        className="fixed inset-x-0 bottom-0 z-40 border-t border-[#252b37] bg-[#08090c]/95 pb-safe backdrop-blur-md xl:hidden"
        aria-label="Mobile navigation"
      >
        <div className="mx-auto grid max-w-2xl grid-cols-5">
          {primary.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onTab(item.id);
                  setMoreOpen(false);
                }}
                className={`flex min-h-[52px] flex-col items-center justify-center gap-1 px-1 text-[11px] font-medium transition-colors ${
                  active ? 'text-[#eceae4]' : 'text-[#a8b0bd]'
                }`}
              >
                <span className={active ? 'text-[#87917D]' : ''}>{item.icon}</span>
                <span className="truncate max-w-full">{item.label}</span>
              </button>
            );
          })}
          <button
            type="button"
            onClick={() => setMoreOpen((v) => !v)}
            className={`flex min-h-[52px] flex-col items-center justify-center gap-1 px-1 text-[11px] font-medium transition-colors ${
              moreOpen || isSecondaryActive ? 'text-[#eceae4]' : 'text-[#a8b0bd]'
            }`}
          >
            <span className={moreOpen || isSecondaryActive ? 'text-[#87917D]' : ''}>
              {isSecondaryActive ? <Shield className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </span>
            <span className="truncate">{copy.nav.more}</span>
          </button>
        </div>
      </nav>
    </>
  );
};
