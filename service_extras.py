"""Six retention loops: Soul Tower, win chain, Dispatch, Urahara's wheel, Gotei seat ranks, Inner World.
All writes are atomic (`bump_counter`, conditional `find_one_and_update`); every limit is a live `set` key."""
import random
import time
import uuid
from datetime import datetime, timedelta, timezone

from pymongo.errors import DuplicateKeyError

from data_chars import CHAR_BY_ID
from data_extras import tower_season, tower_xp, INNER, MISSIONS, RARITY_MULT, SEATS, TOWER_BOSS_EVERY, WHEEL, seat_index
from data_items import ALL
from data_weapons import RARITIES
from database import bump_counter, col, counter_get, game_settings, try_cooldown
from data_world import day_id
from service_economy import gacha_doc, inv_add, roll_drop
from service_player import add_coins, add_xp, energy_now, get_char, week, xp_to_next

# ---- item pools by category ---------------------------------------------------------------------------
BY_CAT = {}
from data_items import merged  # noqa: E402
for _id, _it in ALL.items():
    if _it.get("category") != "weapon" and not _it.get("special") and (not _it.get("retired") or _it.get("merge_into")):
        BY_CAT.setdefault(_it["category"], {}).setdefault(_it["rarity"], []).append(merged(_id))  # same odds as before


def pick_item(cat: str, rarity_idxs, rng=random):
    """Random item of a category; falls back to neighbouring rarities when a tier is empty."""
    want = rng.choice(rarity_idxs)
    for i in sorted(range(len(RARITIES)), key=lambda k: abs(k - want)):
        pool = BY_CAT.get(cat, {}).get(RARITIES[i])
        if pool:
            return rng.choice(pool)
    return None


async def add_energy(uid: int, n: int) -> int:
    st = await game_settings()
    mx = int(st["energy_max"])
    for _ in range(4):
        ch = await get_char(uid)
        cur, _nxt, new_ts = energy_now(ch, st)
        newv = min(mx, cur + int(n))
        ts = int(time.time()) if newv >= mx else new_ts
        r = await col("characters").update_one({"user_id": uid, "energy": ch.get("energy"), "energy_ts": ch.get("energy_ts")},
                                               {"$set": {"energy": newv, "energy_ts": ts}})
        if r.modified_count:
            return newv - cur
    return 0


# ===================================================================================================
# 1. Soul Tower
# ===================================================================================================
def tower_checkpoint(best: int) -> int:
    """Runs restart at the first floor of the 5-floor block the player reached."""
    return 1 if best <= 1 else ((best - 1) // TOWER_BOSS_EVERY) * TOWER_BOSS_EVERY + 1


async def tower_info(uid: int) -> dict:
    ch = await get_char(uid)
    st = await game_settings()
    season, left_days = tower_season(st)
    t = ch.get("tower") or {}
    if season and int(t.get("season", -1)) != season:
        # a new tower season: the climb starts again from floor 1, so the milestone chests can be earned again.
        # The all-time record is kept (tower.best_all); a character with no season yet only gets stamped.
        upd = {"tower.season": season}
        if t.get("season") is not None and int(t.get("best", 0)) > 0:
            upd.update({"tower.best_all": max(int(t.get("best_all", 0)), int(t.get("best", 0))), "tower.best": 0})
        await col("characters").update_one({"user_id": uid}, {"$set": upd, "$unset": {"tower.saved": ""}} if "tower.best" in upd else {"$set": upd})
        ch = await get_char(uid)
        t = ch.get("tower") or {}
    wk = t.get("wk_best", 0) if t.get("wk") == week() else 0
    best = int(t.get("best", 0))
    saved = int(t.get("saved", 0) or 0)  # a registered floor (never beyond the next unreached one)
    start = saved if 1 <= saved <= best + 1 else tower_checkpoint(best)
    return {"best": best, "wk": wk, "start": start, "left": 0, "cap": 0,  # no daily floor cap any more
            "cost": int(st["tower_energy"]), "season_left": left_days, "best_all": max(int(t.get("best_all", 0)), best)}


async def tower_reset_start(uid: int) -> bool:
    """Option: start the next climb from floor 1 (refused while a tower fight is open). The record is kept."""
    from service_combat import active_pve
    cur = await active_pve(uid)
    if cur and (cur.get("dungeon") or {}).get("tower"):
        return False
    await col("characters").update_one({"user_id": uid}, {"$set": {"tower.saved": 1}})
    return True


async def tower_start(uid: int, lang: str):
    from service_combat import active_pve, pve_start
    from service_player import spend_energy
    st = await game_settings()
    cur = await active_pve(uid)
    if cur and (cur.get("dungeon") or {}).get("tower"):
        return "resume", cur  # the climb is already open: go back into it instead of a dead "busy" alert
    if cur:
        return "busy", None
    if await try_cooldown(f"tower:go:{uid}", 3):
        return "wait", None
    ok, _cur, _nxt = await spend_energy(uid, int(st["tower_energy"]))
    if not ok:
        return "energy", None
    info = await tower_info(uid)
    doc = await pve_start(uid, lang, dungeon={"id": "tower", "tower": True, "stage": info["start"], "total": 0, "diff": "normal"})
    return "ok", doc


TOWER_XP_MULT = 1.0  # Soul Tower XP reward multiplier (full XP again)
# Floors get 4.5% stronger each (enemy scale 1.045 ** floor) but XP used to stop growing at floor 50 (x2). Now XP keeps climbing
# by TOWER_XP_STEP per floor up to TOWER_XP_MAX, and a Warden floor (every 5th, enemy x1.5) pays TOWER_XP_WARDEN times more.
# Coins keep the old curve (x2 cap) so the economy does not move.
# (Dec 3: replaced by data_extras.tower_xp: a smooth log curve with a per-floor ceiling, see there)
from data_extras2 import TOWER_EGG_CHANCE  # noqa: E402
TOWER_DROP_CHANCE = 0.5  # chance of an item on every cleared floor (the daily cap is gone, so no floor is unpaid)


async def tower_settle(doc: dict, win: bool) -> dict:
    """Called by service_combat.pve_settle for tower fights."""
    from service_combat import _rewards, pve_start
    uid, d, state = doc["user_id"], doc["dungeon"], doc["state"]
    floor = int(d["stage"])
    gs = await game_settings()
    out = {"win": win, "xp": 0, "coins": 0, "drop": None, "levels": 0, "next": None, "dungeon_done": False,
           "tower": {"floor": floor, "paid": False, "record": False, "milestone": 0, "best": 0}}
    ch = await get_char(uid)
    t = dict(ch.get("tower") or {})
    wk = week()
    if not win:
        await col("characters").update_one({"user_id": uid}, {"$inc": {"losses": 1, "tower.runs": 1}, "$unset": {"tower.saved": ""}})
        out["tower"]["best"] = int(t.get("best", 0))
        return out
    if True:  # every cleared floor pays: the daily floor cap was removed
        xp, coins = _rewards(doc["lvl"], 1.0, gs)
        k = min(2.0, 1 + 0.02 * floor)
        xp, coins = tower_xp(xp * TOWER_XP_MULT, floor, xp_to_next(int(doc["lvl"]))), int(coins * k)
        _ch, lv, got = await add_xp(uid, xp, "tower")
        await add_coins(uid, coins, "tower")
        out.update(xp=got, coins=coins, levels=lv)
        out["tower"]["paid"] = True
        if random.random() < TOWER_DROP_CHANCE:
            iid = await roll_drop(uid, floor_idx=min(4, floor // 20))
            if await inv_add(uid, iid, 1):
                out["drop"] = iid
            else:
                out["drop_full"] = iid  # shown to the player instead of vanishing
    best = int(t.get("best", 0))
    wk_best = int(t.get("wk_best", 0)) if t.get("wk") == wk else 0
    upd = {"tower.wk": wk, "tower.wk_best": max(wk_best, floor), "tower.best": max(best, floor)}
    if floor > best:
        out["tower"]["record"] = True
        if floor % TOWER_BOSS_EVERY == 0:  # milestone: a guaranteed item + coins, once per floor ever
            bonus = 200 * floor
            await add_coins(uid, bonus, "tower_milestone")
            iid = await roll_drop(uid, source_mult=1.5, floor_idx=min(4, 1 + floor // 20))
            await inv_add(uid, iid, 1, force=True)
            out["tower"]["milestone"] = bonus
            out["tower"]["milestone_item"] = iid
            if floor % 10 == 0:  # every 10th floor: an evolution relic too, better the higher the floor
                from data_items import EVO_BY_RARITY
                pool = EVO_BY_RARITY.get(RARITIES[min(3, floor // 30)]) or EVO_BY_RARITY["Common"]
                if pool:
                    relic = random.choice(pool)
                    await inv_add(uid, relic, 1, force=True)
                    out["tower"]["relic"] = relic
                if random.random() < TOWER_EGG_CHANCE:  # Dec 4: a Legendary spirit egg now and then
                    from data_extras2 import LEGENDARY_EGGS
                    egg = random.choice(LEGENDARY_EGGS)
                    await inv_add(uid, egg, 1, force=True)
                    out["tower"]["egg"] = egg
                if floor % 50 == 0:  # every 50th floor: a Tempering Stone too
                    from data_extras2 import TEMPER_STONE
                    await inv_add(uid, TEMPER_STONE, 1, force=True)
                    out["tower"]["stone"] = True
    out["tower"]["best"] = max(best, floor)
    await col("characters").update_one({"user_id": uid}, {"$set": upd, "$inc": {"wins": 1}})
    f = state["a"]
    heal = float(gs["tower_heal"])
    nxt = await pve_start(uid, doc.get("lang", "en"), dungeon={**d, "stage": floor + 1},
                          carry={"hp": min(1.0, f["hp"] / f["max_hp"] + heal), "re": min(1.0, f["re"] / f["max_re"] + heal),
                                 "gauge": int((f.get("x") or {}).get("gauge", 0)),
                                 "shield": int(f.get("shield", 0))})  # a Bakudō barrier survives the floor change
    out["next"] = nxt["sid"]
    return out


async def tower_board(limit: int = 10):
    cur = col("characters").find({"tower.wk": week(), "tower.wk_best": {"$gt": 0}}, {"name": 1, "tower": 1, "cosmetics": 1, "seat": 1})
    return await cur.sort([("tower.wk_best", -1)]).limit(limit).to_list(limit)


# ===================================================================================================
# 2. Win chain (plain PvE fights only)
# ===================================================================================================
# Milestones of a long chain (rework): a chest of a fixed colour and coins. Past the last one, every
# CHAIN_MILESTONE_EVERY more wins pays the last milestone again.
CHAIN_MILESTONES = {50: (2, 2000), 100: (3, 5000), 250: (4, 15000), 500: (5, 40000)}
CHAIN_MILESTONE_EVERY = 500


def chain_floor(n: int) -> int:
    """Lowest colour of the every-5-wins chain item: green, then blue from 50, purple from 150, gold from 400."""
    return 1 + (n >= 50) + (n >= 150) + (n >= 400)


def chain_milestone(n: int):
    """(colour index, coins) when win number n is a milestone, else None."""
    if n in CHAIN_MILESTONES:
        return CHAIN_MILESTONES[n]
    last = max(CHAIN_MILESTONES)
    if n > last and (n - last) % CHAIN_MILESTONE_EVERY == 0:
        return CHAIN_MILESTONES[last]
    return None


def chain_after_gap(n: int, gap_s: float, expire_h: float) -> int:
    """A chain left alone shrinks instead of vanishing: half after expire_h hours, gone after three times that."""
    if gap_s < expire_h * 3600:
        return n
    if gap_s < 3 * expire_h * 3600:
        return n // 2
    return 0


async def chain_win(uid: int):
    """Returns (n, multiplier, bonus_item_id|None, item_that_did_not_fit|None, milestone|None).
    milestone: {"n", "coins", "item"} on a milestone win."""
    st = await game_settings()
    ch = await get_char(uid)
    c = ch.get("chain") or {}
    now = int(time.time())
    n = chain_after_gap(int(c.get("n", 0)), now - int(c.get("at", 0)), float(st["chain_expire_hours"]))
    n += 1
    await col("characters").update_one({"user_id": uid}, {"$set": {"chain.n": n, "chain.at": now, "chain.best": max(n, int(c.get("best", 0)))}})
    mult = 1 + min(n - 1, int(st["chain_cap"])) * float(st["chain_step"])
    item, full, ms = None, None, None
    every = int(st["chain_bonus_every"])
    if every > 0 and n % every == 0:
        from service_economy import CHAIN_CARD_SHARE
        item = await roll_drop(uid, source_mult=1.3, floor_idx=chain_floor(n), card_share=CHAIN_CARD_SHARE if ch.get("race") in ("shinigami", "visored") else None)
        if not await inv_add(uid, item, 1):
            full, item = item, None  # bag full: the caller tells the player instead of losing it silently
    hit = chain_milestone(n)
    if hit:
        colour, coins = hit
        mitem = await roll_drop(uid, exact_idx=colour)
        if not await inv_add(uid, mitem, 1, force=True):  # a milestone is never lost to a full bag
            mitem = None
        await add_coins(uid, coins, "chain_milestone")
        ms = {"n": n, "coins": coins, "item": mitem}
    return n, mult, item, full, ms


async def chain_break(uid: int):
    """A loss ends the chain, except that a long chain (>= chain_shield_min) is protected by a shield that
    absorbs one loss per chain_shield_hours. Returns (lost_n, shield_used). lost_n is 0 when nothing was lost."""
    st = await game_settings()
    ch = await get_char(uid)
    c = (ch.get("chain") or {})
    n = int(c.get("n", 0))
    if not n:
        return 0, False
    now = int(time.time())
    if n >= int(st["chain_shield_min"]) and now - int(c.get("shield_at", 0)) >= float(st["chain_shield_hours"]) * 3600:
        await col("characters").update_one({"user_id": uid}, {"$set": {"chain.shield_at": now, "chain.at": now}})
        return 0, True
    keep = n // 2  # a loss halves the chain instead of wiping it (a 600 chain used to drop to 0 on one loss)
    await col("characters").update_one({"user_id": uid}, {"$set": {"chain.n": keep}})
    return n - keep, False


# ===================================================================================================
# 3. Dispatch
# ===================================================================================================
async def dispatch_active(uid: int) -> list:
    return await col("dispatches").find({"user_id": uid, "active": True}).sort("end", 1).to_list(20)


async def dispatch_send(uid: int, mid: str, cid: str):
    st = await game_settings()
    m = MISSIONS.get(mid)
    ch = await get_char(uid)
    if not m or cid not in CHAR_BY_ID:
        return "bad"
    if ch["level"] < m["level"]:
        return "level"
    if cid not in (await gacha_doc(uid))["chars"]:
        return "notowned"
    now = int(time.time())
    doc = {"_id": uuid.uuid4().hex[:12], "user_id": uid, "cid": cid, "mission": mid, "start": now,
           "end": now + int(m["hours"] * 3600 * float(st["dispatch_time_k"])), "active": True}
    try:
        await col("dispatches").insert_one(doc)
    except DuplicateKeyError:
        return "busy"
    if await col("dispatches").count_documents({"user_id": uid, "active": True}) > int(st["dispatch_slots"]):
        await col("dispatches").delete_one({"_id": doc["_id"]})
        return "slots"
    return "ok"


async def dispatch_claim(uid: int):
    """Pay every finished dispatch. Returns a list of result dicts."""
    st = await game_settings()
    now = int(time.time())
    out = []
    for d in await col("dispatches").find({"user_id": uid, "active": True, "end": {"$lte": now}}).to_list(20):
        hit = await col("dispatches").find_one_and_update({"_id": d["_id"], "active": True}, {"$set": {"active": False, "claimed_at": now, "expire_at": datetime.now(timezone.utc) + timedelta(days=7)}})
        if not hit:
            continue
        ch = await get_char(uid)
        c, m = CHAR_BY_ID[d["cid"]], MISSIONS[d["mission"]]
        lvl, hours = ch["level"], m["hours"]
        k = float(st["dispatch_k"]) * RARITY_MULT[c["rarity"]] * m["k"] * hours
        coins = (12 + lvl * 2) * k * float(st["coin_rate"])
        xp = (10 + lvl * 1.5) * k
        role = c["role"]
        res = {"cid": d["cid"], "role": role, "item": None, "energy": 0}
        if role == "attacker":
            coins *= 1.25
        elif role == "caster":
            xp *= 1.25
        elif role == "tank":
            iid = pick_item("material", [min(3, RARITIES.index(c["rarity"])), min(3, RARITIES.index(c["rarity"]))])
            if iid and await inv_add(uid, iid, 1, force=True):
                res["item"] = iid
        elif role == "support":
            res["energy"] = await add_energy(uid, int(st["dispatch_energy"]))
        if res["item"] is None and random.random() < 0.20:
            iid = await roll_drop(uid)
            if await inv_add(uid, iid, 1):
                res["item"] = iid
        res["coins"], res["xp"] = int(coins), int(xp)
        await add_coins(uid, res["coins"], "dispatch")
        await add_xp(uid, res["xp"], "dispatch")
        out.append(res)
    return out


# ===================================================================================================
# 4. Urahara's wheel
# ===================================================================================================
async def wheel_state(uid: int) -> dict:
    st = await game_settings()
    day = day_id()
    free_left = 1 - await counter_get(f"wheel:{uid}:{day}")
    extra_left = int(st["wheel_extra_daily"]) - await counter_get(f"wheelx:{uid}:{day}")
    return {"free": max(0, free_left), "extra": max(0, extra_left), "cost": int(st["wheel_cost"])}


async def wheel_spin(uid: int):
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
    pid, _w, icon, fa, en = random.choices(WHEEL, [w[1] for w in WHEEL])[0]
    res = {"id": pid, "icon": icon, "fa": fa, "en": en, "free": bool(free), "coins": 0, "xp": 0, "item": None, "energy": 0}
    cr = float(st["coin_rate"])
    if pid == "coins_s":
        res["coins"] = int((60 + lvl * 8) * cr)
    elif pid == "coins_l":
        res["coins"] = int((300 + lvl * 30) * cr)
    elif pid == "jackpot":
        res["coins"] = int((5000 + lvl * 150) * cr)
        res["item"] = pick_item("relic", [4])
    elif pid == "xp":
        res["xp"] = 60 + lvl * 12
    elif pid == "energy":
        res["energy"] = await add_energy(uid, 9999)
    elif pid == "potion":
        res["item"] = pick_item("potion", [0, 1, 1, 2])
    elif pid == "material":
        res["item"] = pick_item("material", [1, 2, 2, 3])
    elif pid == "egg":
        res["item"] = pick_item("egg", [1, 1, 2, 3])
    elif pid == "book":
        res["item"] = pick_item("book", [0, 1, 1, 2])
    elif pid == "relic":
        res["item"] = pick_item("relic", [1, 2, 2, 3])
    elif pid == "key":
        keys = [i for i, x in ALL.items() if (x.get("effect") or {}).get("type") == "key" and x["effect"]["diff"] in ("normal", "hard")]
        res["item"] = random.choice(keys)
    if res["coins"]:
        await add_coins(uid, res["coins"], "wheel")
    if res["xp"]:
        await add_xp(uid, res["xp"], "wheel")
    if res["item"]:
        await inv_add(uid, res["item"], 1, force=True)
    return "ok", res


# ===================================================================================================
# 5. Gotei seat ranks
# ===================================================================================================
async def seat_info(uid: int) -> dict:
    from service_worldcore import get_world
    ws, _ = await get_world()
    doc = await col("season_scores").find_one({"_id": f"{ws['season']['id']}:{uid}"}) or {}
    pts = int(doc.get("pts", 0))
    idx = seat_index(pts)
    ch = await get_char(uid)
    if int(ch.get("seat", 0) or 0) != idx:
        await col("characters").update_one({"user_id": uid}, {"$set": {"seat": idx}})
    nxt = SEATS[idx + 1] if idx + 1 < len(SEATS) else None
    return {"pts": pts, "idx": idx, "next": nxt, "claimed": int(ch.get("seat_claimed", 0) or 0)}


async def seat_claim(uid: int):
    info = await seat_info(uid)
    idx = info["idx"]
    prev = await col("characters").find_one_and_update(
        {"user_id": uid, "$or": [{"seat_claimed": {"$lt": idx}}, {"seat_claimed": {"$exists": False}}]},
        {"$set": {"seat_claimed": idx}})
    if not prev:
        return None
    start = int(prev.get("seat_claimed", 0) or 0)
    if idx <= start:
        return None
    coins, items = 0, []
    for i in range(start + 1, idx + 1):
        coins += 800 * i
        iid = await roll_drop(uid, source_mult=1.2, floor_idx=min(4, i - 1))
        await inv_add(uid, iid, 1, force=True)
        items.append(iid)
    await add_coins(uid, coins, "seat")
    return {"coins": coins, "items": items, "idx": idx}


# ===================================================================================================
# 6. Inner World (daily window, a few visits)
# ===================================================================================================
def _inner_window() -> str:
    """Visits reset every week (the setting is inner_weekly), as they were designed to."""
    from service_player import week
    return week()


def _scene_for(uid: int, wk: str, n: int) -> int:
    return random.Random(f"{uid}:{wk}:{n}").randrange(len(INNER))


async def inner_state(uid: int) -> dict:
    st = await game_settings()
    wk = _inner_window()
    used = await counter_get(f"inner:{uid}:{wk}")
    cap = int(st["inner_weekly"])
    return {"used": used, "cap": cap, "left": max(0, cap - used), "scene": _scene_for(uid, wk, used) if used < cap else None}


async def inner_choose(uid: int, scene: int, choice: str):
    st = await game_settings()
    wk = _inner_window()
    if choice not in ("a", "b"):
        return "bad", None
    if await try_cooldown(f"inner:cd:{uid}", 3):
        return "wait", None
    used = await counter_get(f"inner:{uid}:{wk}")
    if used >= int(st["inner_weekly"]):
        return "limit", None
    if scene != _scene_for(uid, wk, used):
        return "stale", None
    if not await bump_counter(f"inner:{uid}:{wk}", 1, int(st["inner_weekly"]), ttl_hours=24 * 8):  # keep the counter past the week
        return "limit", None
    eff = INNER[scene][choice][4]
    ch = await get_char(uid)
    from data_zanpakuto import bond_key
    res = {"bond": int(eff.get("bond", 0)), "xp": 0, "buff": None}
    if res["bond"]:
        await col("characters").update_one({"user_id": uid}, {"$inc": {f"bond.{bond_key(ch)}": res["bond"]}})
    if eff.get("xp"):
        res["xp"] = int((40 + ch["level"] * 6) * eff["xp"])
        await add_xp(uid, res["xp"], "inner")
    if eff.get("buff"):
        key, pct, minutes = eff["buff"]
        cur = (ch.get("buffs") or {}).get(key) or {}
        if cur.get("until", 0) <= time.time() or cur.get("pct", 0) <= pct:
            await col("characters").update_one({"user_id": uid}, {"$set": {f"buffs.{key}": {"pct": pct, "until": int(time.time()) + minutes * 60}}})
            res["buff"] = (key, pct, minutes)
    return "ok", res

# --- NEW BLEACH VIRAL SYSTEM: the one Hogyoku (single document _id "main"; holder gets the `hogyoku` flag on their character) ---
async def hogyoku_state():
    d = await col("hogyoku").find_one({"_id": "main"})
    if d:
        return d
    from service_bleach_systems import espada_board
    board = await espada_board()
    if not board:
        return None
    holder = board[0][1]  # born with the strongest Espada
    try:
        await col("hogyoku").insert_one({"_id": "main", "holder": holder, "since": int(time.time()), "history": []})
        await col("characters").update_one({"user_id": holder}, {"$set": {"hogyoku": True}})
    except DuplicateKeyError:
        pass
    return await col("hogyoku").find_one({"_id": "main"})


async def hogyoku_holder():
    """-> (uid, name, level) or None. Shown on the group's "wanted" list."""
    d = await hogyoku_state()
    if not d or d.get("holder") is None:  # vacant orb (admin clear): nobody to chase
        return None
    ch = await get_char(d["holder"])
    return (d["holder"], ch["name"], ch["level"]) if ch else None


async def hogyoku_steal(thief: int, victim: int, lang: str = "fa"):
    """Reply-to-holder theft = a Hōgyoku duel, best of N rounds, PLAYED by the challenger with the normal battle panel against
    an AI copy of the holder's build (service_combat._hog_round_start / _hog_round_settle decide the rounds and the theft).
    -> (result, extra). result: self | notholder | noreg | level | shield | weak | cd | busy | infight | start.
    start -> extra = the open battle document (round 1, or the challenger's own unfinished duel with this holder, resumed);
    weak -> {"pa", "pb", "need"}; level / shield -> the number; cd -> seconds left."""
    if thief == victim:
        return "self", None
    d = await hogyoku_state()
    if not d or d["holder"] != victim:
        return "notholder", None
    ct, cv = await get_char(thief), await get_char(victim)
    if not ct or not cv:
        return "noreg", None
    st = await game_settings()
    now = int(time.time())
    if ct["level"] < int(st["hog_min_level"]):
        return "level", int(st["hog_min_level"])
    if now - int(d.get("since", 0)) < int(st["hog_shield_minutes"]) * 60:
        return "shield", int(st["hog_shield_minutes"])
    from data_artifacts import hog_too_weak
    from service_player import power
    pa, pb = int(power(ct)), int(power(cv))
    if hog_too_weak(pa, pb, float(st["hog_min_power_ratio"])):  # checked before any cooldown is spent
        return "weak", {"pa": pa, "pb": pb, "need": int(pb * float(st["hog_min_power_ratio"]))}
    from service_combat import active_pve, pve_start
    cur = await active_pve(thief)
    if cur:  # one fight at a time: an open duel with this holder is simply continued
        dg = cur.get("dungeon") or {}
        if dg.get("hog") and int(dg.get("tgt", 0)) == victim:
            return "start", cur
        return "infight", None
    left = await try_cooldown(f"hog:steal:{thief}", int(st["hog_steal_cd_hours"]) * 3600)
    if left:
        return "cd", int(left)
    # one challenger at a time against the holder (a duel nobody finishes stops counting after 15 minutes)
    if await col("battles").find_one({"mode": "pve", "status": "active", "dungeon.hog": True, "dungeon.tgt": victim,
                                      "dungeon.t0": {"$gte": now - 900}}):
        await col("cooldowns").delete_one({"key": f"hog:steal:{thief}"})   # the thief did not fight: give the try back
        return "busy", None
    rounds_n = max(1, int(st["hog_rounds"]))
    try:
        doc = await pve_start(thief, lang, dungeon={"hog": True, "tgt": victim, "tgt_name": str(cv["name"]), "round": 1,
                                                    "rounds_n": rounds_n, "wa": 0, "wb": 0, "seq": [], "pa": pa, "pb": pb, "t0": now})
    except Exception:  # a crashed start must not burn the thief's cooldown
        await col("cooldowns").delete_one({"key": f"hog:steal:{thief}"})
        raise
    return "start", doc


async def hogyoku_forfeit(uid: int, sid: str) -> bool:
    """The challenger gives up an open Hōgyoku duel: the fight is closed, the holder keeps the Hōgyoku, no penalty
    (the try's cooldown stays spent). True when a duel was closed."""
    r = await col("battles").update_one({"sid": sid, "user_id": uid, "mode": "pve", "status": "active", "dungeon.hog": True},
                                        {"$set": {"status": "fled"}})
    return bool(r.modified_count)
