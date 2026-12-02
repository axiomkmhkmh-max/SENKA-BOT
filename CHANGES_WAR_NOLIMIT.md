# War: no limits

- `data_war.py`: `WAR_FIGHT_CAP = 0` (0 = unlimited battlefield fights per war; was 40).
- `service_war.py`: "left" is unlimited when the cap is 0; the atomic fight-count filter is skipped.
- `handlers_war.py`: the panel shows "Fights: unlimited" instead of the counter.
- `engine.py`: Hadō's 45% max-HP hit cap is skipped when `state["war_free"]` is set.
- `service_combat.py`: war fights start with plain damage rules (`duel_rules=False`, no duel hit caps / damage share) and set `war_free`, so Hadō and sword blows are uncapped on the battlefield.

To restore the old cap: set `WAR_FIGHT_CAP = 40` in `data_war.py`.
