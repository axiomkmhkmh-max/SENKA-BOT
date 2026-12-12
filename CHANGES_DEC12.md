# Dec 12 batch (branch dec12-balance)

## Done in this branch
- Ranked duels only: both fighters get x5 HP (`dec12_patch.DUEL_HP_K`). The hit cap stays a share of max HP (25% / Zanka Bankai 50%), so the cap in raw numbers grows with the pool and a strong build is no longer clipped. Heals, shields, DoT and regen stay on the old pool (`engine._hb` via `hpk`). Friendly duels, the Gotei training duel, Hogyoku rounds and war shadows are untouched.
- Wild enemies, dungeon foes and bosses made by `service_combat.make_enemy`: HP x1.25 (`dec12_patch.PVE_HP_K`), damage unchanged.
- Wheels: new `10 spins` button on the wheel page and after a result (`wsx`). It runs ten normal spins in a row (same price tiers, free daily spins first, pity per spin) and shows one summary. `service_wheels.spin(..., cooldown=False)` skips the 2 s tap cooldown for spins 2-10 only.
- `main.py` calls `dec12_patch.install()` once after the seed, before the handlers are imported.

## Tuning
Change `DUEL_HP_K` / `PVE_HP_K` at the top of `dec12_patch.py`. Set a knob to 1.0 to switch it off.

## Not in this branch yet
Boss / Mawashi flat damage for ranked rules, the new level-scaled dungeon, weekly / monthly Division missions with the unknown-level mission, Gotei quest rewards by level, Crafting item info.
