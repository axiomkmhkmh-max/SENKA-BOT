# Dec 26, batch 5: counterplay (not run: see the PR note)

Four new ability types, each with ONE clear answer written on its card ("source" line). No new button, no new engine action, no migration:
they are normal types of existing families (cards `ab_<family>_<type>`, race-locked, levelled with the family), and everything they do
already exists in `engine._ab_run` / `_ab_defend` / `_ab_turn_start`.

| Move | Family (races) | What it does | The answer |
|---|---|---|---|
| Shunpo: Behind (`ura_step`) | Shunpo (Shinigami) | next PHYSICAL blow misses, counter x2.2 | hit with an ability / Hadō, not a plain strike |
| Bakudō: Snare Mine (`bakudo_mine`) | Shunpo (Shinigami) | a mine on the current gap, x2.8 at your next turn | change the gap (Shunpo, retreat) |
| Hirenkyaku: Behind (`hiren_behind`) | Hirenkyaku (Quincy) | same as Shunpo: Behind, counter x2.0 | same |
| Reishi Mine (`reishi_mine`) | Light Blade (Quincy) | same as the Snare Mine, x2.4 | same |

Files: `data_abilities_pack2.py` (new), `data_abilities_pack1.py` (appends the new types at its end), `test_dec26_pack5.py` (pure data tests).
The cards enter the existing ability-card loot like every other type of the family.
