# Open items of Dec 15

- Shinji / Sakanade Bankai (`kit_sakanade.py`): Enemy Conversion is the design's. The text stops there, so three more powers were
  CHOSEN here: Inverted Blow (450%, -20% foe accuracy), Reversed Body (+50% dodge, -30% damage taken), Inversion Collapse (550%,
  35% pierce, -40% foe attack). Edit `BANKAI_ADD` to change them.
- Duel Hadō, lowered again (`dec21_patch.py`): the band went 0.9..1.8 -> 0.6..1.2 plain blows. In a duel a Hadō is now worth
  60%..120% of a plain attack of its caster (x the chant bonus). `DUEL_HADO_CAP_K` stays 1.0. Outside duels unchanged.
  "Hadō percent" was read as: Hadō's duel damage is a percentage of a plain blow. If the owner meant something else, tell me.

**Tests have not been run.** Run: `python -m unittest test_kit_sakanade test_dec21`
