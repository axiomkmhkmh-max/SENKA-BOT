# Moon raid: announcement race (Dec 15)

- Bug: a raid is created with `announced: False`. When the last hit killed it, status became `dead` first and `settle()` wrote
  the payout `rows` (and `announced: False`) only after paying everyone. If the scheduler tick ran in between, it announced the
  dead raid with empty rows: the group said "0 fighters were rewarded" and every member got "you did too little damage for a prize".
- Fix (`service_moon_raid.act`): the kill update also sets `announced: True`; `settle()` sets it back to `False` once the rows are saved.
- The raid is still OFF by default (`moon_on` in the admin panel).
- Not changed: the owner has not said what else is broken in the raid. Tell me the symptom (screen, button, text) and I will fix that too.

Tests not run. Run: `python -m unittest test_big_moon_raid test_big_moon_ui`
