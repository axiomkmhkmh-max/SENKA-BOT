import React, { useEffect, useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import type { Lang, RaceKey, StatKey, WorldRealm } from './data.js';
import type { BattleState } from './engine.js';
import { COPY } from './i18n.js';
import { apiRequest, bootstrapSession } from './api.js';
import type { ClientState, NavTab } from './types.js';
import { ArsenalEconomyView } from './ArsenalEconomyView.js';
import { BattleView } from './BattleView.js';
import { CharacterPowersView } from './CharacterPowersView.js';
import { DashboardView } from './DashboardView.js';
import { GuildView, EventsSocialView } from './GuildEventsView.js';
import { HallOfFameView } from './HallOfFameView.js';
import { LeaderboardView } from './LeaderboardView.js';
import { BottomNav, TopBar } from './Navigation.js';
import { PlayerInspectModal } from './PlayerInspectModal.js';
import { RegistrationView } from './RegistrationView.js';
import { StudioView } from './StudioView.js';
import { WorldMapView } from './WorldMapView.js';

export const App: React.FC = () => {
  const [state, setState] = useState<ClientState | null>(null);
  const [mode, setMode] = useState<'telegram' | 'preview'>('preview');
  const [activeTab, setActiveTab] = useState<NavTab>('dashboard');
  const [lastBattle, setLastBattle] = useState<BattleState | null>(null);
  const [inspectTarget, setInspectTarget] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState<{ msg: string; kind: 'ok' | 'err' } | null>(null);
  const [bootError, setBootError] = useState<string | null>(null);

  useEffect(() => {
    bootstrapSession()
      .then((res) => {
        setState(res.state);
        setMode(res.mode);
      })
      .catch((err) => {
        setBootError(err instanceof Error ? err.message : 'Failed to initialize SENKA.');
      });
  }, []);

  const lang: Lang = state?.user.lang || 'en';
  const copy = COPY[lang];

  useEffect(() => {
    document.documentElement.dir = lang === 'fa' ? 'rtl' : 'ltr';
    document.documentElement.lang = lang;
  }, [lang]);

  const notify = (msg: string, kind: 'ok' | 'err' = 'ok') => {
    setToast({ msg, kind });
    window.setTimeout(() => {
      setToast((curr) => (curr?.msg === msg ? null : curr));
    }, 3400);
  };

  const runAction = async <T extends { state?: ClientState; message?: string }>(
    fn: () => Promise<T>,
    successMsg?: (res: T) => string | null
  ): Promise<T | null> => {
    setBusy(true);
    try {
      const res = await fn();
      if (res.state) setState(res.state);
      const custom = successMsg ? successMsg(res) : res.message || null;
      if (custom) notify(custom, 'ok');
      return res;
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Action failed.', 'err');
      return null;
    } finally {
      setBusy(false);
    }
  };

  if (bootError) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#08090c] p-6 text-center text-[#eceae4]">
        <div className="max-w-md rounded-2xl border border-[#4D594D]/60 bg-[#0f1218] p-6">
          <h1 className="font-display text-lg font-bold">SENKA</h1>
          <p className="mt-2 text-xs text-[#a8b0bd]">{bootError}</p>
        </div>
      </div>
    );
  }

  if (!state) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#08090c] text-[#eceae4]">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-[#252b37] border-t-[#87917D]" />
        <p className="mt-3 font-display text-xs tracking-widest text-[#a8b0bd]">SENKA · SOULS AWAKENED</p>
      </div>
    );
  }

  const ch = state.character;

  return (
    <div className="min-h-screen bg-[#08090c] text-[#eceae4]">
      <TopBar
        state={state}
        activeTab={activeTab}
        onTab={setActiveTab}
        onToggleLang={() =>
          runAction(() =>
            apiRequest('/api/player/lang', { method: 'POST', body: { lang: lang === 'en' ? 'fa' : 'en' } })
          )
        }
        copy={copy}
        lang={lang}
        mode={mode}
      />

      {toast && (
        <div className="fixed top-16 inset-x-0 z-50 mx-auto flex max-w-md justify-center px-4 pointer-events-none">
          <div
            className={`pointer-events-auto rounded-xl border px-4 py-2.5 text-xs font-medium shadow-2xl ${
              toast.kind === 'err'
                ? 'border-[#87917D] bg-[#4D594D] text-[#eceae4]'
                : 'border-[#a8b0bd]/40 bg-[#0f1218] text-[#eceae4]'
            }`}
          >
            {toast.msg}
          </div>
        </div>
      )}

      {!ch ? (
        <RegistrationView
          state={state}
          lang={lang}
          copy={copy}
          busy={busy}
          onRegister={async (payload) => {
            await runAction(() => apiRequest('/api/player/register', { method: 'POST', body: payload }));
          }}
        />
      ) : (
        <main className="mx-auto max-w-7xl px-3 pt-4 pb-24 sm:px-5 xl:pb-10">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.18 }}
            >
              {activeTab === 'dashboard' && (
                <DashboardView
                  state={state}
                  lang={lang}
                  copy={copy}
                  busy={busy}
                  onNavigate={setActiveTab}
                  onExplore={async () => {
                    const res = await runAction<{ ok: boolean; message: string; encounterStarted?: boolean; state: ClientState }>(
                      () => apiRequest('/api/explore', { method: 'POST' }),
                      (r) => r.message
                    );
                    if (res?.encounterStarted) setActiveTab('battle');
                  }}
                  onClaimDaily={async () => {
                    await runAction<{ ok: boolean; dailyResult: { coins: number; streak: number }; state: ClientState }>(
                      () => apiRequest('/api/daily', { method: 'POST' }),
                      (r) => `+${r.dailyResult.coins} Coins (Streak ${r.dailyResult.streak})`
                    );
                  }}
                  onClaimQuest={async (questId) => {
                    await runAction<{ ok: boolean; gainedXp: number; gainedCoins: number; state: ClientState }>(
                      () => apiRequest('/api/quests/claim', { method: 'POST', body: { questId } }),
                      (r) => `+${r.gainedXp} XP, +${r.gainedCoins} Coins`
                    );
                  }}
                  onCommand={async (text) => {
                    const res = await runAction<{ ok: boolean; intent: string | null; reply: string; state?: ClientState }>(
                      () => apiRequest('/api/command', { method: 'POST', body: { text } })
                    );
                    if (!res) return null;
                    if (res.intent === 'battle') setActiveTab('battle');
                    else if (res.intent === 'map') setActiveTab('world');
                    else if (res.intent === 'summon' || res.intent === 'bag') setActiveTab('arsenal');
                    else if (res.intent === 'ranking') setActiveTab('leaderboard');
                    return res.reply;
                  }}
                />
              )}

              {activeTab === 'world' && (
                <WorldMapView
                  state={state}
                  lang={lang}
                  copy={copy}
                  busy={busy}
                  onTravel={async (locationId) => {
                    await runAction(
                      () => apiRequest('/api/player/travel', { method: 'POST', body: { locationId } }),
                      () => (lang === 'fa' ? 'سفر انجام شد.' : 'Traveled to zone.')
                    );
                  }}
                  onExplore={async () => {
                    const res = await runAction<{ ok: boolean; message: string; encounterStarted?: boolean; state: ClientState }>(
                      () => apiRequest('/api/explore', { method: 'POST' }),
                      (r) => r.message
                    );
                    if (res?.encounterStarted) setActiveTab('battle');
                  }}
                  onHitBoss={async () => {
                    await runAction<{ ok: boolean; hit: { damage: number; killed: boolean }; state: ClientState }>(
                      () => apiRequest('/api/world/boss/hit', { method: 'POST' }),
                      (r) =>
                        r.hit.killed
                          ? `Boss Defeated! (${r.hit.damage} DMG)`
                          : `Struck World Boss for ${r.hit.damage} DMG`
                    );
                  }}
                />
              )}

              {activeTab === 'battle' && (
                <BattleView
                  state={state}
                  lastBattle={lastBattle}
                  lang={lang}
                  copy={copy}
                  busy={busy}
                  onClearLastBattle={() => setLastBattle(null)}
                  onStartBattle={async (modeKind, opponentId) => {
                    const res = await runAction<{ ok: boolean; battle: BattleState; state: ClientState }>(() =>
                      apiRequest('/api/combat/start', { method: 'POST', body: { mode: modeKind, opponentId } })
                    );
                    if (res?.battle) setLastBattle(res.battle);
                  }}
                  onAction={async (sid, action, num) => {
                    const res = await runAction<{ ok: boolean; battle: BattleState; state: ClientState }>(() =>
                      apiRequest('/api/combat/action', { method: 'POST', body: { sid, action, num } })
                    );
                    if (res?.battle) setLastBattle(res.battle);
                  }}
                  onFlee={async () => {
                    setLastBattle(null);
                    await runAction(() => apiRequest('/api/combat/flee', { method: 'POST' }));
                  }}
                />
              )}

              {activeTab === 'character' && (
                <CharacterPowersView
                  state={state}
                  lang={lang}
                  copy={copy}
                  busy={busy}
                  onUpgradeStat={async (stat: StatKey) => {
                    await runAction(() =>
                      apiRequest('/api/player/upgrade', { method: 'POST', body: { stat, amount: 1 } })
                    );
                  }}
                  onTrainBlade={async () => {
                    await runAction<{ ok: boolean; training: { bondGained: number }; state: ClientState }>(
                      () => apiRequest('/api/powers/train', { method: 'POST' }),
                      (r) => `Blade Bond +${r.training.bondGained}`
                    );
                  }}
                  onEvolve={async () => {
                    await runAction<{ ok: boolean; evolution: { stageName: string }; state: ClientState }>(
                      () => apiRequest('/api/powers/evolve', { method: 'POST' }),
                      (r) => `Ascended: ${r.evolution.stageName}`
                    );
                  }}
                  onLearnKido={async (kind, num) => {
                    await runAction(
                      () => apiRequest('/api/powers/learn-kido', { method: 'POST', body: { kind, num } }),
                      () => `Mastered Kidō #${num}`
                    );
                  }}
                  onEquipFrame={async (frameId) => {
                    await runAction(() =>
                      apiRequest('/api/player/frame', { method: 'POST', body: { frameId } })
                    );
                  }}
                />
              )}

              {activeTab === 'arsenal' && (
                <ArsenalEconomyView
                  state={state}
                  lang={lang}
                  copy={copy}
                  busy={busy}
                  onEquipOrUse={async (kind, id) => {
                    await runAction<{ ok: boolean; message: string; state: ClientState }>(
                      () => apiRequest('/api/inventory/equip', { method: 'POST', body: { kind, id } }),
                      (r) => r.message
                    );
                  }}
                  onBuyShop={async (kind, id) => {
                    await runAction(
                      () => apiRequest('/api/shop/buy', { method: 'POST', body: { kind, id, qty: 1 } }),
                      () => (lang === 'fa' ? 'خرید انجام شد.' : 'Purchase complete.')
                    );
                  }}
                  onForge={async () => {
                    await runAction<{ ok: boolean; success: boolean; weaponPlus: number; state: ClientState }>(
                      () => apiRequest('/api/forge', { method: 'POST' }),
                      (r) => (r.success ? `${copy.arsenal.forgeSuccess} (+${r.weaponPlus})` : copy.arsenal.forgeFail)
                    );
                  }}
                  onSummon={async (count) => {
                    const res = await runAction<{ ok: boolean; pulls: Array<{ char: { name_en: string; rarity: string } }>; state: ClientState }>(
                      () => apiRequest('/api/gacha/summon', { method: 'POST', body: { count } }),
                      () => null
                    );
                    if (res?.pulls) dispatchEvent(new CustomEvent('senka-summon', { detail: res.pulls }));
                  }}
                  onToggleParty={async (charId) => {
                    await runAction(() => apiRequest('/api/party/toggle', { method: 'POST', body: { charId } }));
                  }}
                  onListMarket={async (itemId, price) => {
                    await runAction(
                      () => apiRequest('/api/market/list', { method: 'POST', body: { itemId, price } }),
                      () => 'Item listed on Soul Market.'
                    );
                  }}
                  onBuyMarket={async (listingId) => {
                    await runAction<{ ok: boolean; itemName: string; state: ClientState }>(
                      () => apiRequest('/api/market/buy', { method: 'POST', body: { listingId } }),
                      (r) => `Purchased ${r.itemName}`
                    );
                  }}
                />
              )}

              {activeTab === 'guild' && (
                <GuildView
                  state={state}
                  lang={lang}
                  copy={copy}
                  busy={busy}
                  onCreateGuild={async (name, tag, realm: WorldRealm) => {
                    await runAction(() => apiRequest('/api/guilds/create', { method: 'POST', body: { name, tag, realm } }));
                  }}
                  onJoinGuild={async (guildId) => {
                    await runAction(() => apiRequest('/api/guilds/join', { method: 'POST', body: { guildId } }));
                  }}
                  onLeaveGuild={async () => {
                    await runAction(() => apiRequest('/api/guilds/leave', { method: 'POST' }));
                  }}
                  onDepositGuild={async () => {
                    await runAction(
                      () => apiRequest('/api/guilds/deposit', { method: 'POST', body: { amount: 250 } }),
                      () => '+250 Coins contributed to Squad Treasury'
                    );
                  }}
                />
              )}

              {activeTab === 'events' && (
                <EventsSocialView
                  state={state}
                  lang={lang}
                  copy={copy}
                  busy={busy}
                  onClaimQuest={async (questId) => {
                    await runAction(() => apiRequest('/api/quests/claim', { method: 'POST', body: { questId } }));
                  }}
                  onClaimBounty={async (bountyId) => {
                    await runAction<{ ok: boolean; reward: { coins: number }; state: ClientState }>(
                      () => apiRequest('/api/bounties/claim', { method: 'POST', body: { bountyId } }),
                      (r) => `Bounty Cleared (+${r.reward.coins} Coins)`
                    );
                  }}
                  onClaimEvent={async (eventId) => {
                    await runAction(() => apiRequest('/api/events/claim', { method: 'POST', body: { eventId } }));
                  }}
                  onInspectPlayer={(uid) => setInspectTarget(uid)}
                  onStartDuel={async (opponentId) => {
                    const res = await runAction<{ ok: boolean; battle: BattleState; state: ClientState }>(() =>
                      apiRequest('/api/combat/start', { method: 'POST', body: { mode: 'duel', opponentId } })
                    );
                    if (res?.battle) {
                      setLastBattle(res.battle);
                      setActiveTab('battle');
                    }
                  }}
                />
              )}

              {activeTab === 'studio' && (
                <StudioView
                  state={state}
                  lang={lang}
                  busy={busy}
                  onSave={async (draft) => {
                    await runAction(
                      () => apiRequest('/api/player/studio', { method: 'POST', body: draft }),
                      () => (lang === 'fa' ? 'طراحی با موفقیت ذخیره شد.' : 'Your design has been saved.')
                    );
                  }}
                />
              )}

              {activeTab === 'hall' && (
                <HallOfFameView
                  state={state}
                  lang={lang}
                  copy={copy}
                  onInspectPlayer={(uid) => setInspectTarget(uid)}
                />
              )}

              {activeTab === 'leaderboard' && (
                <LeaderboardView
                  state={state}
                  lang={lang}
                  copy={copy}
                  onInspectPlayer={(uid) => setInspectTarget(uid)}
                />
              )}
            </motion.div>
          </AnimatePresence>
        </main>
      )}

      {ch && <BottomNav activeTab={activeTab} onTab={setActiveTab} copy={copy} />}

      {ch && (
        <PlayerInspectModal
          targetUserId={inspectTarget}
          viewerUserId={ch.userId}
          lang={lang}
          copy={copy}
          onClose={() => setInspectTarget(null)}
          onDuel={async (opponentId) => {
            const res = await runAction<{ ok: boolean; battle: BattleState; state: ClientState }>(() =>
              apiRequest('/api/combat/start', { method: 'POST', body: { mode: 'duel', opponentId } })
            );
            if (res?.battle) {
              setLastBattle(res.battle);
              setActiveTab('battle');
            }
          }}
        />
      )}
    </div>
  );
};
