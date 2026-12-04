# Audit P0 (Dec 4)
1. Bount Seal: `bnt` button added to the attack panel (handlers_combat._act_rows; locale key a_bnt already existed in fa/en).
   Soul stacks now start at 0 in tower, battlefield, trials, Final Judgment and Hogyoku duels (service_combat.pve_start), so the Seal cannot be spammed where stacks are never settled.
2. Final Judgment:
   - live admin setting `fj_open` (config.GAME_DEFAULTS, default 0 = closed; admin_fa label). `service_final_judgment.is_open()` reads it; the module constant FJ_OPEN stays False as hard default.
   - battle-menu entry "The Final Judgment" shown only while the event is open.
   - an attempt whose fight document expired (2h TTL) now resumes from the last started encounter with its carried HP/Reiatsu (attempt field `last`) instead of becoming "spent".
   - stage 3 description fixed to "The Silent Zone" (abilities are not sealed any more).
3. Xcution: member damage bonus (rank x surge x boss, up to ~x1.26) is capped at x1.05 in duels (data_gangs.XCUTION_DUEL_DMG_CAP, engine.new_state). PvE keeps the full bonus.
Tests: test_audit_p0.py (new); test_final_judgment_service.py and test_nov26_requests.py updated to the new rules.
No data migration. No player data touched.
4. Final Judgment stage rewards: stages 1-9 now pay coins (50 + 3*level) * stage, once per stage per attempt (atomic `paid_stages` marker). Coins only, no artifacts or items; stage 10 still pays The Almighty. A payout error never costs progress.
5. Test suite: 951 tests, 0 errors. The 23 old errors were only missing aiogram/motor/pymongo on the test box: new helper `_testenv.py` (stubs those packages only when they are really not installed) is imported first by test_bankai_gauge, test_pack1, test_shop_card_cap, test_update_nov21, test_update_nov19, test_update_nov19b. test_shop_card_cap now raises the DuplicateKeyError class the service imports at call time. test_update_nov19b "higher colour is stronger" compares inside one stat (Hoho has a deliberate x1.3 boost); item data was NOT changed.
