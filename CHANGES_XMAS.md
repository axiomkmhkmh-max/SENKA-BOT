# THE LAST CHRISTMAS — "When the snow remembers your name."

Automatic event: 25 Dec 00:00:00 → 26 Dec 00:00:00 in `EVENT_TIMEZONE` (IANA name, e.g. `Asia/Tehran`; unset/unknown = UTC). Year auto-detected. No admin command needed.

## Architecture
- `data_xmas.py` pure rules/data · `service_xmas.py` MongoDB service + `tick()` · `handlers_xmas.py` UI (`/xmas`, «کریستمس», menu ▸ ماجراجویی).
- Scheduler: one call `service_xmas.tick()` inside the existing `scheduler.tick` (already single-instance via DB lease).
- State lives only in MongoDB: `xmas_events` (`_id` = `xmas:<year>`, unique → created once), `xmas_members`, `xmas_rewards` (ledger), `xmas_history`, `xmas_claims`.
- Lifecycle: active → finalizing → ended (or `missed` if the bot never ran that day). Restart-safe, late-start-safe, late-end-safe.
- Payouts: `_grant()` writes a marker in the same atomic update that pays → idempotent; ledger rows resume after a crash.

## Gameplay
- Frozen World: 4 zones; enemies are fought with the real PvE engine (`pve_start` with `dungeon={"xmas":…}`), shared enemy pool + Corruption per zone.
- World Corruption → stronger enemies, slower pacifying, King takes less damage, ordinary-world enemies tougher/drops slightly better (`mods_for` hook, neutral outside the event), decides the ending.
- Silent King: shared HP, damage through the same engine as the world boss (`build_player` + `E._deal`), 4 phases gated by 3 Ice Seals (75/50/25%), frost attacks add Chill (cuts Reiatsu), Damage and Support roles.
- Forgotten Gifts (cooldown, per-player cap, finite shared pool, hidden-enemy fights), Secret Missions (3 distinct per player, saved in Mongo), Frost Shard shop, milestone tiers, leaderboard.
- Gear (permanent, kept after the event): Silent Frost (Legendary sword), King's Crown (Mythic ring), Frozen Heart (Legendary necklace), Winter Mantle (Legendary armour) + two cosmetics. Effects applied in `service_combat.build_player` using existing engine mods.
- Endings: MIRACLE / THE KING'S RETURN / ETERNAL WINTER, stored in `xmas_history`, shown to everyone.

## Files
New: data_xmas.py, service_xmas.py, handlers_xmas.py, test_xmas.py, CHANGES_XMAS.md
Changed: config.py, database.py, data_items.py, service_combat.py, service_worldcore.py, scheduler.py, handlers_combat.py, handlers_core.py, handlers_panels.py, intents.py, cmdlist.py, admin_fa.py, locale_fa.py, locale_en.py, requirements.txt (+tzdata)
