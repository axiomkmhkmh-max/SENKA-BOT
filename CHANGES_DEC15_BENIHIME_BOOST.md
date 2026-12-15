# Benihime Bankai boost (Dec 15)

Owner request: "Bankai: dog-strong HP regen and high damage, but tactical."

Changes (all in `kit_benihime.py` unless noted; switch `BANKAI_BOOST = False` restores the plain design-text numbers):

| Skill | Design text | Now | Cost / cooldown |
|---|---|---|---|
| Per-turn regen (`dec21_patch.BENIHIME_BANKAI_REGEN`) | 5% | **8%** | - |
| Crimson Restructuring | 300%, foe DEF -25% | **380%, foe DEF -30%** | cost 12% -> 14%, cooldown 2 -> 3 |
| Reconstruction | heal 35% | **heal 50%** | cost 15% -> 18%, cooldown 3 -> 4 |
| Body Modification | +30% attack, +25% defence | same | cooldown 3 -> 4 |
| Spatial Reconstruction | foe shield -50% | same | unchanged |
| Absolute Reconstruction (once) | 450%, pierce 30%, heal 25% | **550%, pierce 35%, heal 35%** | unchanged |

Why it is "tactical": the Bankai is once per fight and only 4 own turns long. Reconstruction (cooldown 4) can be used once,
so the player must choose when to mend; the strong hits cost more Reiatsu and recharge slower; the finisher is once only.
The panel text now shows the cooldowns and the real regen number.

Not changed: costs/cooldowns of normal and Shikai phases, the Broken Moon raid (see CHANGES_DEC15_MOON.md; still waiting for the symptom).

**Tests have not been run** (no way to run them here). Run:

    python -m unittest test_benihime_kit test_benihime test_kit_blades test_dec21
