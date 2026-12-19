"""Dec 19: Divine tier hooks (items in data_divine.py).

"Divine" is a seventh colour above Mythic. install() first teaches the shared colour tables about it (extend_tables), then registers
the items into data_items (after every random pool is built, so they never enter one) and wraps two loot functions. Nothing else drops,
sells or trades them. Two sources only, both brutally rare:
  * the top level-band boss (service_adventure.level_boss_loot): LEVEL_BOSS_CHANCE per kill (2 kills a day at most);
  * a world boss kill, only for the NUMBER ONE damage dealer and only for a top-tier boss (service_world.boss_loot):
    WORLD_BOSS_CHANCE. It replaces that fighter's normal gear roll.
One uniform pick over all 180 items, so one specific item is another 1/180 on top of the odds below. Every number is a knob here.

Tables that are mutated in place (lists / dicts): data_weapons.RARITIES / RARITY_FA / RARITY_ICON, data_extras.RARITY_MULT,
data_wheels.RARITY_ICON. Tables that are tuples cannot be mutated and are edited in their own file (data_wish.RARITIES). A table that is
missing is skipped and logged, never fatal.
"""
import logging
import random
import sys

from data_divine import DIVINE_ITEM_IDS, DIVINE_ITEMS, RARITY, RARITY_FA, RARITY_ICON

log = logging.getLogger("senka.dec27")

LEVEL_BOSS_CHANCE = 0.005    # per top-band level boss kill (0.5%)
WORLD_BOSS_CHANCE = 0.02     # rank-1 damage dealer of a top-tier world boss kill (2%)
WORLD_BOSS_MIN_TIER = 0.9    # boss tier (0..1) from which the world boss can drop one
RARITY_MULT_DIVINE = 4.0     # data_extras.RARITY_MULT: Mythic is 3.0
_installed = False


def roll_divine(chance, rng=random):
    """One random Divine item id with probability `chance`, else None. Pure."""
    return rng.choice(DIVINE_ITEM_IDS) if rng.random() < chance else None


def extend_tables() -> list:
    """Adds "Divine" to the shared colour tables once. Returns the names of the tables that were changed."""
    done = []

    def touch(modname, attr, fn):
        try:
            mod = __import__(modname)
            if fn(getattr(mod, attr)):
                done.append(f"{modname}.{attr}")
        except Exception:
            log.exception("divine: %s.%s not extended", modname, attr)

    def add_list(lst):
        if RARITY in lst:
            return False
        lst.append(RARITY)
        return True

    def add_key(value):
        def fn(d):
            if RARITY in d:
                return False
            d[RARITY] = value
            return True
        return fn

    touch("data_weapons", "RARITIES", add_list)
    touch("data_weapons", "RARITY_FA", add_key(RARITY_FA))
    touch("data_weapons", "RARITY_ICON", add_key(RARITY_ICON))
    touch("data_extras", "RARITY_MULT", add_key(RARITY_MULT_DIVINE))
    touch("data_wheels", "RARITY_ICON", add_key(RARITY_ICON))
    return done


def register():
    """Adds the 180 items to data_items once; returns how many were added."""
    import data_items as I
    added = 0
    for x in DIVINE_ITEMS:
        if x["_id"] not in I.ALL:
            I.ITEMS.append(x)
            I.ALL[x["_id"]] = x
            added += 1
    return added


def _rebind(old, new, name):
    for mod in list(sys.modules.values()):
        try:
            if getattr(mod, name, None) is old:
                setattr(mod, name, new)
        except Exception:
            pass


def install() -> bool:
    global _installed
    if _installed:
        return False
    log.info("divine tables extended: %s", extend_tables())
    register()
    import service_adventure as SA
    import service_world as SW
    from data_extras2 import LEVEL_BOSSES
    from service_economy import inv_add

    orig_lb = SA.level_boss_loot

    async def level_boss_loot(uid, band, *a, **kw):
        out = await orig_lb(uid, band, *a, **kw)
        if band == len(LEVEL_BOSSES) - 1:
            iid = roll_divine(LEVEL_BOSS_CHANCE)
            if iid:
                await inv_add(uid, iid, 1, force=True)  # boss loot is never lost to a full bag
                out["items"] = list(out.get("items", [])) + [iid]
        return out

    level_boss_loot.__wrapped__ = orig_lb
    _rebind(orig_lb, level_boss_loot, "level_boss_loot")
    SA.level_boss_loot = level_boss_loot

    orig_bl = SW.boss_loot

    def boss_loot(tier, rank, last, main, killed, removed, rng=random):
        if killed and rank == 0 and tier >= WORLD_BOSS_MIN_TIER:
            iid = roll_divine(WORLD_BOSS_CHANCE, rng)
            if iid:
                return iid
        return orig_bl(tier, rank, last, main, killed, removed, rng)

    boss_loot.__wrapped__ = orig_bl
    _rebind(orig_bl, boss_loot, "boss_loot")
    SW.boss_loot = boss_loot
    _installed = True
    log.info("dec27 divine tier installed: %d items, level boss %.2f%%, world boss %.2f%%", len(DIVINE_ITEMS),
             LEVEL_BOSS_CHANCE * 100, WORLD_BOSS_CHANCE * 100)
    return True
