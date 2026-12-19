# Dec 26, batch 6: season goals, reputation, group weekly goal, mentor rewards (not run: see the PR note)

One new file `dec26_pack6.py`, one new test file, and `dec12_patch.py` gets `dec26_pack6` appended to its install list (last, so its wrappers are the
outermost ones on `pve_settle` / `boss_hit` / `season_add`). One new button: Extras hub -> 🏆 Season goals & reputation. Nothing existing is renumbered.

## What the player gets
- **Season goals:** 4 goals per season out of a pool of 7 (Soul Tower floors, captain trials, ghost wins, dungeons, world boss hits, PvE wins, season points).
  Each pays coins + reputation the moment it fills. All four = the season title (kept in the reputation file) + one drop.
- **Reputation:** 5 tiers (30/80/160/300/500), each pays once from the claim button (coins; items from tier 2). Never resets.
- **Group weekly goal:** the bar of the last group the player used the bot in. Target = 150 + 30 x members (3..30). Members with >= 5 points claim a reward once.
- **Mentor reward:** the master gets coins + reputation when an apprentice passes level 10, 20, 30 ... (an item every 30 levels) and a bigger bonus on graduation.

## How it counts (nothing in the game files was edited)
| Metric | Source |
|---|---|
| pve / tower / capt / dung / ghost | wrapper of `service_combat.pve_settle` |
| bosshit | wrapper of `service_world.boss_hit` (status `hit`) |
| pts | wrapper of `service_worldcore.season_add` |
| mentor milestone | wrapper of `service_player.add_xp` (only for characters that carry `mentor`) |
| graduation | wrapper of `service_mentor.share_to_apprentices` |
| home group | every registered button press in a group chat stores `characters.home_chat` (one write per 10 minutes per player) |

Collections added: `season_goals`, `reputation`, `group_goals`, `mentor_grad`. Fields added: `characters.home_chat`, `mentorships.rw`.
Knobs (game settings): `sg_on`, `sg_k`, `gg_on`, `gg_k`, `mentor_rw_on`, `mentor_coin_k`.

## Known limits (said plainly)
- The season title is shown in the goals panel only, not next to the player's name in other screens.
- Reputation tiers pay coins and items; they do not yet gate any dungeon or shop.
- Goal rewards are paid silently (no push message); the panel shows what is done. The master's mentor rewards are also silent.
- The group bar only counts players whose home group is set (one button press in the group).
