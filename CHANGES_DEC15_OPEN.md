# Open items of Dec 15

- Shinji / Sakanade Bankai (`kit_sakanade.py`): Enemy Conversion is the design's. The text stops there, so three more powers were
  CHOSEN here: Inverted Blow (450%, -20% foe accuracy), Reversed Body (+50% dodge, -30% damage taken), Inversion Collapse (550%,
  35% pierce, -40% foe attack). Edit `BANKAI_ADD` to change them.
- Duel Hadō, lowered again (`dec21_patch.py`): `DUEL_HADO_CAP_K` 1.0 -> 0.7, band 0.9..1.8 -> 0.6..1.2 plain blows. A Hadō in a duel is now
  worth 60%..120% of a plain attack of its caster (x chant bonus) and may take at most 70% of the normal blow cap. Outside duels unchanged.
  "Hadō percent" was read as: Hadō's duel damage is a percentage of a plain blow. If the owner meant something else, tell me.

**Tests have not been run.** Run: `python -m unittest test_kit_sakanade test_dec21 test_nov26_requests`
(test_dec21 and test_nov26_requests assert the old Hadō numbers; they need the new values.)
