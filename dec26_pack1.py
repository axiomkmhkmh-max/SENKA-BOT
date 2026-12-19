"""Dec 26, batch 1: make two existing loops matter more (no new menus, nothing renumbered).

  1. Dispatch feeds the special dungeons. A long or mid mission can now bring back the SCARCE inputs that the special-dungeon keys
     are crafted from (data: dec25_special.KEY_NEEDS): Epic/Legendary relics from the 8h+ missions, Epic/Legendary materials from
     the 4-7h ones. The odds grow with the mission length and with the rarity of the character you sent. The extra item uses the
     same `item` slot the dispatch result screen already prints, so no text had to change. It only lands when the normal reward
     left that slot empty (tanks already bring a material home).
  2. Urahara's wheel gets a PITY counter. After `wheel_pity_max` spins in a row without a rare result (relic, jackpot or egg)
     the next spin is a guaranteed relic. The counter lives on the character (`wheel_pity`), is shown through wheel_state()
     (`pity`, `pity_max`) and a forced result carries `res["pity_hit"] = True` so the screen can show it.

Live knobs (all optional, read with .get, so config.GAME_DEFAULTS needs no edit; `set <key> <value>` still works once added there):
  dispatch_bonus_k   multiplier of the dispatch bonus odds (default 1.0, 0 = off)
  wheel_pity_max     spins without a rare result before a forced relic (default 25, 0 = off)

Installed by dec12_patch.install(). The pure helpers below import nothing from the game, so tests can load this file on its own.
"""
import logging
import random as _random
import sys

log = logging.getLogger("senka.dec26")

DEFAULT_PITY_MAX = 25
RARE_WHEEL_IDS = frozenset({"relic", "jackpot", "egg"})
# rarity of the sent character -> multiplier of the bonus odds
RARITY_ODDS = {"Common": 0.8, "Uncommon": 0.9, "Rare": 1.0, "Epic": 1.2, "Legendary": 1.4, "Mythic": 1.6}
BONUS_CAP = 0.5
_installed = False


# ---- pure helpers (tests call these) ------------------------------------------------------------------------------------------
def dispatch_bonus_chance(hours: float, rarity: str, k: float = 1.0) -> float:
    """Chance that a finished dispatch also brings back a scarce item. 0 for short missions."""
    if hours >= 12:
        base = 0.20
    elif hours >= 8:
        base = 0.12
    elif hours >= 4:
        base = 0.06
    else:
        return 0.0
    return max(0.0, min(BONUS_CAP, base * RARITY_ODDS.get(rarity, 1.0) * float(k)))


def dispatch_bonus_pool(hours: float):
    """(category, rarity indexes) of the bonus item: relics for 8h+, materials for 4-7h. Indexes: 0 Common .. 5 Mythic."""
    if hours >= 8:
        return "relic", [3, 3, 4]
    return "material", [3, 3, 4]


def dispatch_bonus_roll(hours: float, rarity: str, rng=_random, k: float = 1.0):
    """None, or (category, rarity indexes) when the bonus drops."""
    p = dispatch_bonus_chance(hours, rarity, k)
    if p <= 0 or rng.random() >= p:
        return None
    return dispatch_bonus_pool(hours)


def pity_forced(count: int, pity_max: int) -> bool:
    """True when this spin must be a rare one: `count` spins in a row already missed."""
    return pity_max > 0 and int(count) + 1 >= int(pity_max)


def pity_after(count: int, pid: str) -> int:
    """The counter after a spin that gave `pid`."""
    return 0 if pid in RARE_WHEEL_IDS else int(count) + 1


# ---- hooks ---------------------------------------------------------------------------------------------------------------------
def _rebind(orig, new):
    """Handlers did `from service_extras import f`: point every module's copy at the new function (same trick as dec12_patch)."""
    for mod in list(sys.modules.values()):
        try:
            if getattr(mod, getattr(orig, "__name__", ""), None) is orig:
                setattr(mod, orig.__name__, new)
        except Exception:
            pass


def _install_dispatch():
    import time

    import service_extras as X
    from data_chars import CHAR_BY_ID
    from data_extras import MISSIONS
    from database import col, game_settings
    from service_economy import inv_add

    orig = X.dispatch_claim

    async def dispatch_claim(uid: int):
        now = int(time.time())
        snap = {}
        try:
            for d in await col("dispatches").find({"user_id": uid, "active": True, "end": {"$lte": now}}).to_list(20):
                snap[d["cid"]] = d["mission"]
        except Exception:
            log.exception("dec26: dispatch snapshot failed; paying without the bonus")
        out = await orig(uid)
        try:
            k = float((await game_settings()).get("dispatch_bonus_k", 1.0))
            if k > 0:
                for res in out:
                    m = MISSIONS.get(snap.get(res.get("cid")))
                    c = CHAR_BY_ID.get(res.get("cid"))
                    if not m or not c or res.get("item"):
                        continue
                    roll = dispatch_bonus_roll(m["hours"], c["rarity"], _random, k)
                    if not roll:
                        continue
                    iid = X.pick_item(*roll)
                    if iid and await inv_add(uid, iid, 1, force=True):
                        res["item"] = iid
                        res["bonus"] = True
        except Exception:
            log.exception("dec26: dispatch bonus failed; the normal reward was already paid")
        return out

    dispatch_claim.__wrapped__ = orig
    _rebind(orig, dispatch_claim)
    X.dispatch_claim = dispatch_claim


def _install_wheel():
    import service_extras as X
    from data_extras import WHEEL
    from data_items import ALL
    from data_world import day_id
    from database import bump_counter, col, counter_get, game_settings, try_cooldown
    from service_economy import inv_add
    from service_player import add_coins, add_xp, get_char

    orig_state, orig_spin = X.wheel_state, X.wheel_spin
    by_id = {w[0]: w for w in WHEEL}

    async def wheel_state(uid: int) -> dict:
        s = await orig_state(uid)
        st = await game_settings()
        ch = await get_char(uid) or {}
        s["pity"] = int(ch.get("wheel_pity", 0) or 0)
        s["pity_max"] = int(st.get("wheel_pity_max", DEFAULT_PITY_MAX))
        return s

    async def wheel_spin(uid: int):
        """Same spin as service_extras.wheel_spin (free spin, paid extras, same prizes) plus the pity counter."""
        st = await game_settings()
        day = day_id()
        if await try_cooldown(f"wheel:cd:{uid}", 2):
            return "wait", None
        free = await bump_counter(f"wheel:{uid}:{day}", 1, 1)
        if not free:
            cap = int(st["wheel_extra_daily"])
            if cap <= 0:
                return "used", None
            if not await bump_counter(f"wheelx:{uid}:{day}", 1, cap):
                return "limit", None
            if not await add_coins(uid, -int(st["wheel_cost"]), "wheel"):
                await col("counters").update_one({"key": f"wheelx:{uid}:{day}"}, {"$inc": {"n": -1}})
                return "funds", None
        ch = await get_char(uid)
        lvl = ch["level"]
        pity_max = int(st.get("wheel_pity_max", DEFAULT_PITY_MAX))
        count = int(ch.get("wheel_pity", 0) or 0)
        pid, _w, icon, fa, en = _random.choices(WHEEL, [w[1] for w in WHEEL])[0]
        forced = pity_forced(count, pity_max) and pid not in RARE_WHEEL_IDS
        if forced:
            pid, _w, icon, fa, en = by_id["relic"]
        res = {"id": pid, "icon": icon, "fa": fa, "en": en, "free": bool(free), "coins": 0, "xp": 0, "item": None, "energy": 0,
               "pity_hit": forced}
        cr = float(st["coin_rate"])
        pick = X.pick_item
        if pid == "coins_s":
            res["coins"] = int((60 + lvl * 8) * cr)
        elif pid == "coins_l":
            res["coins"] = int((300 + lvl * 30) * cr)
        elif pid == "jackpot":
            res["coins"] = int((5000 + lvl * 150) * cr)
            res["item"] = pick("relic", [4])
        elif pid == "xp":
            res["xp"] = 60 + lvl * 12
        elif pid == "energy":
            res["energy"] = await X.add_energy(uid, 9999)
        elif pid == "potion":
            res["item"] = pick("potion", [0, 1, 1, 2])
        elif pid == "material":
            res["item"] = pick("material", [1, 2, 2, 3])
        elif pid == "egg":
            res["item"] = pick("egg", [1, 1, 2, 3])
        elif pid == "book":
            res["item"] = pick("book", [0, 1, 1, 2])
        elif pid == "relic":
            res["item"] = pick("relic", [3, 3, 4] if forced else [1, 2, 2, 3])  # the pity relic is always Epic or better
        elif pid == "key":
            keys = [i for i, x in ALL.items() if (x.get("effect") or {}).get("type") == "key" and x["effect"]["diff"] in ("normal", "hard")]
            res["item"] = _random.choice(keys)
        if res["coins"]:
            await add_coins(uid, res["coins"], "wheel")
        if res["xp"]:
            await add_xp(uid, res["xp"], "wheel")
        if res["item"]:
            await inv_add(uid, res["item"], 1, force=True)
        new_count = pity_after(count, pid)
        await col("characters").update_one({"user_id": uid}, {"$set": {"wheel_pity": new_count}})
        res["pity"], res["pity_max"] = new_count, pity_max
        return "ok", res

    wheel_state.__wrapped__, wheel_spin.__wrapped__ = orig_state, orig_spin
    _rebind(orig_state, wheel_state)
    _rebind(orig_spin, wheel_spin)
    X.wheel_state, X.wheel_spin = wheel_state, wheel_spin


def install() -> bool:
    global _installed
    if _installed:
        return False
    ok = False
    for name, fn in (("dispatch bonus", _install_dispatch), ("wheel pity", _install_wheel)):
        try:
            fn()
            ok = True
            log.info("dec26: %s installed", name)
        except Exception:
            log.exception("dec26: %s failed; that part is off", name)
    _installed = True
    return ok
