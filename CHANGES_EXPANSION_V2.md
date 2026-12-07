# SENKA Expansion v2.0 — implementation report

## Scope and honesty
The "Roadmap v2.0" document was NOT supplied (not in the zip, not in the message). Only the titles of features 1-5 were
known, so each was designed from the existing code. Features 6-15 have no specification: NOT implemented (blocked).

## Implemented (each with tests; full suite 1165 tests OK)
1. Combo Chain + Guard-Break — data_combo.py, engine_combo.py (hooks in engine._deal / do_action / can / advance-free), render, keyboard.
   Chain +1 per landed action different from the last (max 3), +5/10/15% damage, applied once after mitigation and before every hit cap.
   Whiff or a crit taken breaks it. Heavy strike or full chain shatters a Guard: no halving, Guard locked for 1 own turn, -4% Reiatsu.
   Players only (elite dungeon enemies opt in with foe["cc"]); bosses excluded. Kill switch: COMBO["enabled"].
2. Ability Loadout Pre-Fight Selection — service_abilities.set_prefight / effective_picks / consume_prefight, button `abq`.
   One-fight override (abil.pre, 30 min TTL), re-validated against owned cards on every build, consumed atomically at fight start.
   No second ownership system; saved picks untouched.
3. Weapon Forge Level Abilities — data_expansion.FORGE_PASSIVES, derived from the existing weapon_plus (no migration):
   +3 crit 2%, +5 pierce 4%, +7 combo bonus 2%/stack, +10 guard breaks one stack earlier. Shown in the forge panel.
4. Dungeon Elite Challenge — start_dungeon(..., elite=True), button 💀 next to each difficulty (`dgs did.diff.e`).
   Enemies x1.25 and chain/guard-break; clear gives +25% DP once per dungeon per day, inside the existing daily DP cap.
5. Tactical Duel Rules — formats std / pure (no Kidō, no release) / blitz (12 turns, HP share, 3% draw band; friendly only).
   Intents: "pure duel" / "blitz duel". Chosen at challenge, stored on the battle doc; ranked requires ranked_ok (checked at challenge and at settlement).

## Not implemented
Features 6-15 (no specification). No world-event / scheduler / economy changes were made, so those areas were not touched or tested.

## Balance note
Combo Chain is a real damage increase (up to +15% for players, more with forge +7). Review before release; disable via COMBO["enabled"].

## Data safety / deployment
No migration, no new collections, no new env vars, no new indexes. New fields appear lazily (abil.pre, battle.fmt, dungeon.elite,
x.cc_*). Old battles in progress load fine (lazy defaults, tested). Existing forge +7/+10 weapons get passives immediately.
Deploy: replace/add the files in this zip, push to Railway as usual.

## Known gaps
- Pre-fight pick is consumed when the fight object is built (build_player), not when the first action is taken.
- Format is not shown on the duel panel itself, only on the invite card.
- Callback-duplication relies on existing mechanisms (pvp_act rev check, pve_settle claim); not re-audited feature by feature.

## Follow-up (Dec 7)
- Ranked duels now allowed for ALL formats incl. blitz (draws still move no rating / Battle Rank). "blitz duel" is ranked by default.
- Level cap 650 -> 1000 (config.GAME_DEFAULTS level_max). stat_max 350 -> 450 so total stat points at 1000 (2198) stay below 5 x stat_max (2250).
  Existing players keep their level/XP/points. NOTE: if an admin ever saved `level_max` / `stat_max` in the game settings doc, that stored
  value overrides the default: set them again in the admin panel ("سقف لول" / "سقف هر استت").
- Level cap raised again: 1000 -> 2000. New setting pts_max_level=1000: levels above 1000 give no stat points (invariant total < 5 x stat_max kept).
