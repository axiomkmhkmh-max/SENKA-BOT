# Captain kits: Senbonzakura, Nozarashi, Ashisogi Jizō, Sakanade

- New `kit_captains.py`, imported at the end of `kit_patch.py`.
- Nozarashi and Ashisogi Jizō are new blades: level 50, Legendary, free. Change in `kit_captains.py` if they should be paid.
- Damage and buff percentages follow the design. Costs, cooldowns and missing durations are choices made here.
- Approximations: wrong target = foe miss chance; "all enemies" = one target; Perfect Adaptation = stacking damage
  reduction when hurt; Customized Countermeasure = damage reduction; own-accuracy bonuses and Mayuri's smaller passive
  chances (poison proc, poison resist, control resist, skill weaken) are left out; Mad Beast is one 600% hit.
- Sakanade's Bankai has only Enemy Conversion (the design text is cut off).
- Kyōka Suigetsu is not changed yet (it has its own five-button kit).

**Tests have not been run.** Run:

    python -m unittest discover -p "test_*.py"
