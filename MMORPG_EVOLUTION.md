# SENKA MMORPG Evolution — Implementation Baseline

> Scope: deepen and connect the existing game systems into one persistent MMORPG loop. This document is an implementation contract, not a claim that the features below are already shipped.

## Non-negotiable compatibility rules

- Preserve every existing player record and identifier: user IDs, character IDs, level, XP, coins, stats, race, inventory item IDs, equipment, Zanpakuto ownership/bond, artifacts, guild membership/territory, rating, Battle Rank, season/tournament history and world state.
- Add fields and collections only. Never rename, reset, repurpose or bulk-rewrite legacy fields without a separately tested, reversible migration.
- Reuse the current services and sources of truth. No parallel currency, second guild system, duplicate territory ladder, duplicate world-boss system or replacement inventory.
- Every player-facing button must resolve to a real action with server-side validation, atomic writes where contention is possible, bilingual fa/en text and tests.
- Keep Telegram callback payloads within the existing 64-byte limit.
- Any reward path must be idempotent and protected by daily/weekly caps and anti-farm rules.
- New content must work in both private chats and supported group flows; failures must return a useful message, never silently do nothing.

## Existing systems discovered on main

| Domain | Existing implementation to extend | Evolution target |
|---|---|---|
| Combat | `engine.py`, `service_combat.py`, `handlers_combat.py`, Bleach ability/race/Zanpakuto modules | Tactical action economy, readable status effects, counters/interrupts, role synergies, encounter-specific mechanics and balance simulations |
| Dungeons | `data_races.py`, `service_combat.py`, `data_expansion.py` Elite mode, `service_dungeonshop.py` | Branching encounters, affixes, encounter objectives, boss phases, group scaling and meaningful repeat rewards |
| Party / Raid | Existing summoned-character party bonus; Moon Raid, Abyss Raid, Espada/Hollow raid and world boss flows | One consistent group UX, role coordination, contribution accounting, encounter telegraphs and anti-carry rewards; do not replace existing raid collections |
| World | `data_world.py`, `service_worldcore.py`, `service_world.py`, `service_worldstate.py`, `service_territory_war.py` | Persistent region state, exploration consequences, event chains, local threats and world chronicle integration |
| Progression / gear | `service_player.py`, race evolution/awakening, disciplines/frontier, crafting/forge, artifacts, Battle Rank | Build diversity, equipment set interactions, mastery earned through play and transparent progression previews |
| Economy | `service_economy.py`, crafting, player market, auctions, dungeon points/shop | Resource sinks/sources audit, regional supply, player orders and inflation controls using existing coins/items |
| Guild / social | `service_social.py`, guild quests, territory and territory war, parties/mentorship/trade | Guild projects, contribution roles, group contracts and social rewards connected to existing guild IDs |
| Visual / UX | `service_aiimage.py`, `handlers_panels.py`, Mini App views | Consistent encounter cards, clear state/phase/loot feedback, cached art and accessible text fallback |

## Critical integration finding

The existing branch `expansion/infinite-world-visual` contains additive Infinite World work (regions, expeditions, Nemesis, personal domain, specializations, raids and an integration adapter). It is **576 commits behind current main** and diverged from it. It must not be merged wholesale or treated as current production code. Its useful ideas and isolated modules must be selectively ported onto current main after a fresh compatibility review.

## Delivery sequence

### Phase 0 — Baseline and safety
- Inventory current handlers, services, Mongo schemas, scheduled jobs, reward paths and callback codes.
- Map each existing feature to its source of truth and identify unreachable panels, dead buttons and silent failures.
- Add regression tests for existing player records and legacy IDs before changing behavior.
- Produce a dependency map so no new feature duplicates existing world, raid, guild, market or progression systems.

### Phase 1 — Combat and encounter foundation
- Extend the existing engine rather than create a second combat engine.
- Standardize encounter state: phase, telegraph, enemy intent, active effects, participant contribution and settlement status.
- Add deterministic pure-rule tests and simulation tests for race/build parity, action balance, survival and encounter length.
- Keep canon-specific release mechanics and race restrictions intact.

### Phase 2 — Dungeon evolution
- Add reusable encounter definitions and affix rules to current dungeon data.
- Support optional branches/objectives and distinct elite/boss phases without changing existing dungeon IDs or drop tables.
- Make rewards settle once, after a verified clear; preserve current DP, inventory and XP services.

### Phase 3 — Party and Raid cohesion
- Build on existing party and raid collections; do not create a competing raid hub.
- Standardize join/leave, member caps, role selection, action contribution, disconnect handling, phase telegraphs and settlement.
- Add group scaling and contribution-aware rewards with anti-AFK/anti-farm safeguards.

### Phase 4 — Living world and exploration
- Connect travel/exploration to existing locations, Reishi, world events, regional mastery and Chronicle.
- Region danger/resources must influence actual encounter selection and rewards, not only panel text.
- Port compatible Infinite World ideas selectively; discard stale assumptions and duplicate mechanics.

### Phase 5 — Character builds and equipment depth
- Extend existing disciplines, race evolution, awakenings, forge, crafting, artifacts and weapon mastery.
- Add meaningful trade-offs and saved loadouts only where current data supports safe additive fields.
- Never grant hidden power from cosmetic/storage-only upgrades.

### Phase 6 — Economy and guild endgame
- Connect regional materials and crafting to the existing market, auctions, guild quests and territory.
- Add guild projects/contracts as extensions of current guild IDs and contribution records.
- Add explicit sinks, caps and telemetry to prevent runaway currency/item generation.

### Phase 7 — UX, images and release
- Ensure every new panel is reachable from current menus and has working callbacks.
- Use Persian and English locale parity tests.
- Reuse the existing AI image cache/provider; keep image generation lazy and quota-aware.
- Run compile/import checks, focused tests, full available test suite and a staging Mongo integration pass before asking for merge/deploy.

## Definition of done

A phase is not complete because files or buttons exist. It is complete only when:
1. the full player flow is reachable;
2. every action validates ownership, level, location, cooldown and state server-side;
3. writes/rewards are atomic or idempotent;
4. legacy player data and IDs remain unchanged;
5. fa/en locale keys and callback limits pass;
6. tests cover success, failure, concurrency and replay;
7. a PR summary states exactly what changed and what remains unverified.
