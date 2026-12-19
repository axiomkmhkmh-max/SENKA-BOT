# Dec 19: race balance, weapon gate, Shinigami split

## Race balance (data_race_rules.py)
- balance_sim (5x110 duels) showed PvP had drifted: Shinigami 71%, Visored 72%, Hollow 31%, Arrancar 35%.
- PvP column of RACE_CONTEXT_DMG re-tuned: shinigami 1.28, quincy 1.39, hollow 1.06, arrancar 2.03, fullbringer 0.99, human 1.52, visored 1.04.
  Every race now 46-55% (noise of the sim). Re-check with `python balance_sim.py 100`.
- PvE / boss columns not touched (the sim cannot tell races apart there: everyone wins ~100%).

## Weapon gate (handlers_core.py)
- A player who had not chosen a race weapon (new race, split, old blade) could still start fights through pressure (prs), war (wf),
  Xmas hunt (xms), tower (twg), level boss (lbg), awakening trial (awkgo) and Final Judgment (fjs), and fought bare-handed.
  These codes are now in FIGHT_CODES, so the choice panel comes first.

## Shinigami split (service_respec.py, main.py)
- One-time migration `shinigami_split_v1`: every Shinigami is moved to the race with the fewest players (Shinigami included), so the crowd
  spreads evenly over Shinigami, Quincy, Hollow, Arrancar, Fullbringer and Human. Visored stays Gauntlet-only.
- Owner and admin (OWNER_ID, DEC14_ADMIN_ID) stay Shinigami.
- Same result as a race change: new race base, all allocated stat points come back as free points, new home, Kidō cleared for races
  without it, race weapon (pending choice at the same colour/forge/bond) and race armour follow. Race-change cooldown starts now.
- Each moved player gets one private message with a button to the weapon choice (flag `split_notice`).
- Tests: test_shinigami_split.py.
