# Dec 14 pack (branch dec14-content)

## Content
- **22 new dungeons** (`dec14_content.DUNGEONS14`, levels 18-260, all five difficulties, keys + key recipes + lite keys through the existing passes).
- **34 new world events** (`dec14_content.EVENTS14`), each with a name, description, war story, point table, enemy/drop/XP/coin multipliers and win/loss effect. The war sides reuse an existing event (`like`).
- **131 new items** (`dec14_items`): 24 potions, 20 charms (3 Konpaku), 12 books, 28 relics, 37 accessories, 10 cosmetics. Common-Rare ones appear in Urahara's shop, all tradeable ones also join the shared drop pool.
- Everything is added at start-up in memory by `dec14_patch.install()` (called from `dec12_patch.install()` between dec13 and the lite-key pass). Nothing renumbers an older id.

## Admin gift (one time)
`dec14_patch.grant_gifts(bot)` runs once from `main.py`:
- Admin `8268866362` gets the three new Hitsugaya sets (Shikai, Daiguren Bankai, Tenth Division Captain; 15 items), every older Hitsugaya piece in the catalogue (`ac_160`, `ac_225`, `ac_226`, `ac_475`), the Ice relic artifact (only if he holds no other artifact) and two weaker sets: Rangiku Matsumoto (6) and Kisuke Urahara (6).
- All gift items are untradeable, usable at level 1, never drop and are never sold.
- A private message listing everything goes to the admin and to the owner `8766176697`.
- Marker `dec14_admin_gifts_v1` in `migrations`. If the admin has no character yet, nothing is written, the owner is told once, and the next start tries again.
- Change the people with env vars `DEC14_ADMIN_ID` / `DEC14_OWNER_ID`.

## Not changed
Hyōrinmaru the blade stays owner-only (`znp_lock.DEFAULT_OWNER_ONLY`); `/znplock hyorinmaru off` or an edit there would open it to others.

## Tests
`python -m unittest test_dec14` (13 tests, including a fake-database run of the gift). The two `test_kit_blades.Katen` failures were already there.
