# Benihime (Urahara) → kit system

- New `kit_benihime.py`, imported at the end of `kit_patch.py`. Phases: normal / Shikai / Bankai.
- Damage, heal and buff percentages follow the design text. Costs, cooldowns and most buff durations (2 turns) are choices made here.
- Bankai: once per fight, release turn + 3 actions, no seal afterwards.
- The 5% per turn Bankai regen still comes from `dec21_patch.py`.
- The old BLADE_EXTRA / blade finisher buttons are replaced in real fights (players built by `service_combat`).

**Tests have not been run.** Run:

    python -m unittest test_benihime_kit test_benihime test_kit_blades test_zangetsu_kit test_dec21

Still open: Broken Moon raid fix.
