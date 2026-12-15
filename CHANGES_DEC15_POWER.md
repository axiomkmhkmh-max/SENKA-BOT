# Zanpakuto power pack (Dec 15)

New file `znp_power_pack.py`, installed last by `dec12_patch.install()`. No core file is edited. Every number is a knob at the top of the file.

## What changed
- **Bond is a damage stat.** At bond 500 every blow of a blade fighter deals +100% (`BOND_DMG_MAX`), through `mods["dmg"]`, so abilities, Bankai and
  finishers grow too, not only the Zanjutsu part. In duels the duel `mult_cap` (3.0) still bounds all damage perks together.
- **Bond grows with every fight.** PvE win +1 extra (the core already gave +1), PvE loss +1, duel win +3, duel loss +1. Tournament training,
  draws, pair-capped and new-account duels give nothing.
- **Bankai x2** (`BANKAI_K`): the Bankai form of every technique, second / extra ability and finisher, plus the Bankai / Horn phase powers of
  Zangetsu, Zanka no Tachi and Benihime. Katen Kyokotsu's scripted Bankai acts are not scaled. The panel text of the kit blades does not show the
  doubled numbers (it describes the base tables).
- **Benihime** guards also hit: Normal Tactical Defense, Shikai Blood Mist Shield / Shibari / Nake, Bankai Reconstruction / Body Modification /
  Spatial Reconstruction now carry a damage multiplier. Her heals and shields are unchanged.
- **Duel Hado**: `HADO_DUEL_CAP_K` 1.0 -> 1.5, band 0.9..1.8 -> 1.4..4.0, per-blow share cap (`dec21_patch.HADO_DUEL_HP_SHARE`) 8% -> 25%.
  The general duel one-blow cap (`DUEL["hit_cap"]` 25%) still applies to every blow.
- **Nozarashi** (Kenpachi): new paid Legendary blade, level 55, 20M coins. Technique (heavy), second ability (Battle Fury), third ability (Gaping Wound),
  finisher, own Bankai scene. The source names no Bankai, so the generic Bankai line is used.

## Not changed
- Moon Raid (`moon_on` is False by default in config; see CHANGES_DEC15_MOON.md). No code change without the symptom.
- Zangetsu's kit already exists on main (`engine_kit.py`, `kit_zangetsu_mythic.py`). If a live bot does not show it, the deployed build is older.

**Tests have not been run** (no way to run the bot or the test suite from here). Before merging, run:

    python -m unittest test_dec21 test_dec22 test_zangetsu_kit test_benihime_kit test_kit_blades test_blade_extra test_bankai_scene test_duel_rules

Some of these assert the old Hado numbers (`test_dec21.test_duel_hado_knobs`) and the old Bankai numbers; update them if they fail for that reason.
