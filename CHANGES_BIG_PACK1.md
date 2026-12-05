# Big update, pack 1 (combat depth): new ability types

## Added (14 types, 14 new cards; ids ab_<family>_<type>)
- Quincy, Schrift letters (9): The Heat, The Explode, The Thunderbolt, The Power, The Visionary (arrow family); The Glutton, The Zombie (light-blade family); The Balance, The Miracle (Gintō family).
- Quincy, Gintō: Reishi Vial (Gintō family): a cheap button that returns more reiatsu than it costs and primes the next blow.
- Arrancar, Segunda Etapa (2): Armour and Rend, in the Hierro family. They need Resurrección to be active.
- Shinigami, Reiatsu Clash (Shunpo family): takes part of the foe's reiatsu and weakens its next blows.

## How
- `data_abilities_pack1.py` holds the data. `data_abilities.py` appends it to the families before the cards are built (new types are last; old ids and the order of old types are unchanged; the Cero family still has exactly 20 types).
- No new button, engine action, collection or migration. Cards are race-locked and join the race's drop pools by rarity.
- Only spec keys the engine already reads are used.

## Not built, on purpose (already in the code, found while reading it)
- Konpaku two-life PvP: `KONPAKU` + `lives` already work in duels (engine.py, service_combat.py).
- Canon blade moves: ~20 canon blades already have BLADE_STYLE, release calls, blade technique / extra / ultimate (data_zanpakuto.py).
- Gintō as a mechanic: the Gintō family already exists.

## Tests
`test_big_pack1.py` (14 tests). Full suite: 975 tests OK (961 before), compileall OK.

## Deploy note
The new cards enter the drop pools as soon as this is deployed. There is no flag for it.
