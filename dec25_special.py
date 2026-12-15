"""Dec 25: two SPECIAL dungeons. Their keys cannot be bought with coins and common materials: each key is crafted from scarce items
(Legendary / Mythic relics, a Mythic egg, Mythic materials).

  * ember_forge      «کوره‌ی شعله‌ی نخست»  Forge of the First Flame, level 160, 8 stages  (the fire of the Kagutsuchi blade)
  * moonless_hollow  «هالِ شب بی‌ماه»  Moonless Hollow, level 230, 9 stages         (the shadow of the Yomi no Tsuki blade)

Same method as dec13_patch (nothing renumbers an older id, everything is added in memory at start-up): the dungeon entries, enemies and
boss, five key items each (dec13_patch.key_item) and key recipes. The recipes differ from the normal ones in the inputs only: a recipe
input may name a category (`cat`), a minimum colour (`t`, 0 Common .. 5 Mythic) and a material group (`g`); data_crafting.plan_inputs
already understands all three. One recipe per difficulty, normal included (a special dungeon has no other source of keys).

Installed by dec12_patch.install() AFTER dec12c_patch on purpose: the lite-key pass of dec12c only covers dungeons that exist when it runs,
so these keys never get a cheap twin.

Knobs: SPECIAL (the dungeons), KEY_NEEDS (the scarce inputs per difficulty), KEY_COIN_BASE (coins = base x (difficulty + 1) x the dungeon's k).
Drops of a full clear are the ordinary dungeon-special items of the difficulty (data_items.DG_SPECIAL); exclusive loot is a follow-up.
"""
import logging

log = logging.getLogger("senka.dec25")

DIFFS = ["normal", "hard", "nightmare", "abyss", "legendary"]

# id: (fa, en, level, stages, boss (fa, en), enemies [(fa, en)], key price multiplier k)
SPECIAL = {
    "ember_forge": ("کوره‌ی شعله‌ی نخست", "Forge of the First Flame", 160, 8,
                    ("فرمانروای خاکستر گداخته", "The Ember Sovereign"),
                    [("آهنگر خاکستری", "Cinder Smith"), ("هالوی سرباره", "Slag Hollow"), ("شعله‌ی سرگردان", "Wandering Flame")], 28),
    "moonless_hollow": ("هالِ شب بی‌ماه", "Moonless Hollow", 230, 9,
                        ("نگهبان خسوف", "The Eclipse Warden"),
                        [("سایه‌ی بی‌ماه", "Moonless Shade"), ("رهگذر خسوف", "Eclipse Walker"), ("پژواک تاریکی", "Echo of the Dark")], 40),
}

KEY_COIN_BASE = 3000   # coins of a key = KEY_COIN_BASE x (difficulty index + 1) x k   (the normal keys use 300 x difficulty x k)
# scarce inputs per difficulty index. cat: item kind (default material), t: minimum colour (3 Epic, 4 Legendary, 5 Mythic), g: material group
KEY_NEEDS = {
    0: [{"cat": "relic", "n": 1, "t": 3}, {"g": "any", "n": 6, "t": 3}],
    1: [{"cat": "relic", "n": 1, "t": 4}, {"g": "any", "n": 8, "t": 3}],
    2: [{"cat": "relic", "n": 2, "t": 4}, {"g": "any", "n": 1, "t": 5}, {"g": "any", "n": 8, "t": 4}],
    3: [{"cat": "relic", "n": 1, "t": 5}, {"g": "any", "n": 2, "t": 5}, {"g": "any", "n": 8, "t": 4}],
    4: [{"cat": "relic", "n": 2, "t": 5}, {"cat": "egg", "n": 1, "t": 5}, {"g": "any", "n": 3, "t": 5}, {"g": "any", "n": 8, "t": 4}],
}
_installed = False


# ---- pure data builders (tests call these) -------------------------------------------------------------------------------------
def key_recipes(dungeon_id: str, key_ids: dict, k: int) -> list:
    """The five key recipes (normal .. legendary) of one special dungeon."""
    return [{"id": f"key_{dungeon_id}_{idx}", "type": "key", "out": key_ids[idx], "dungeon": dungeon_id, "diff": DIFFS[idx],
             "coins": KEY_COIN_BASE * (idx + 1) * k, "in": [dict(r) for r in KEY_NEEDS[idx]]} for idx in range(5)]


# ---- hooks ---------------------------------------------------------------------------------------------------------------------
def _install_dungeons():
    import data_crafting as C
    import data_items as I
    import data_races as R
    import service_crafting as SCR
    from data_weapons import PRICE, RARITIES
    from dec13_patch import key_item

    new_recipes = []
    for d, (fa, en, lvl, stages, boss, foes, k) in SPECIAL.items():
        if d in R.DUNGEONS:
            continue
        R.DUNGEONS[d] = {"fa": fa, "en": en, "level": lvl, "stages": stages}
        R.DUNGEON_ENEMIES[d] = {"race": None, "boss": boss, "enemies": foes}
        for lst in {id(I.DUNGEON_IDS): I.DUNGEON_IDS, id(C.DUNGEON_IDS): C.DUNGEON_IDS}.values():
            if d not in lst:
                lst.append(d)
        C._KEY_COST_K[d] = k
        key_ids = {}
        for i in range(5):
            it = key_item(d, fa, en, i, PRICE, RARITIES)
            I.ALL[it["_id"]] = it
            I.ITEMS.append(it)
            key_ids[i] = it["_id"]
        new_recipes += key_recipes(d, key_ids, k)
    SCR.RECIPES.extend(new_recipes)
    SCR.RECIPE_BY_ID.update({r["id"]: r for r in new_recipes})


def install() -> bool:
    global _installed
    if _installed:
        return False
    try:
        _install_dungeons()
        log.info("dec25: special dungeons installed: %s", ", ".join(SPECIAL))
    except Exception:
        log.exception("dec25: special dungeons failed; they are off")
        return False
    _installed = True
    return True
