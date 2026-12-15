# Aizen / Kyōka Suigetsu: design text of Dec 15

New `kyoka_patch.py`, installed from `dec21_patch.install()`. No core file edited.

Kyōka keeps its own five buttons (engine ks1..ks5). Their damage is NOT replaced by the design percentages: the kit was tuned in
several rounds and already hits harder than the text, which asks for "much stronger" powers. Added from the design:

- Shikai lasts 5 actions (was 4), then a 3 turn cooldown (`SHIKAI_T = 6`, `SHIKAI_CD = 9`, same counting as engine_kit).
- Absolute Manipulator: normal 15% dodge + 15% less damage; Shikai 25% dodge + 20% less damage. The engine already gives Kyōka
  +10% / +25% dodge, so only the difference is added (`EXTRA_DODGE`, `EXTRA_RED`).
- Master of Illusions: each illusion that lands on the foe during Kyōka's Shikai lowers its accuracy another 5%, up to 3 times;
  cleared when the Shikai ends; the foe's total miss chance never passes 65%.

Not done: the Shikai heal stays 5% per turn (`data_balance.KYOKA_HEAL_SHARE`); the text says 15% but balance cut it on purpose.
"Wrong target" stays the existing miss chance. Shinji's Bankai text is still cut off after Enemy Conversion.

**Tests have not been run.** Run: `python -m unittest test_kyoka_patch test_dec21 test_final_judgment_kyoka`
