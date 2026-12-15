"""Moon Raid (رید ماه شکسته): database side. Rules, numbers and items are in data_moon_raid.py.

Collection moon_raids: one doc per raid {tier-less, owner, status active|dead|expired, hp, max_hp, cap_share, start_at, end_at, mem {uid: charges},
hits {uid: damage}, rl {uid: rally ends at}, names, killer, rows, announced}. Every action is an atomic update guarded by the member's own charge
timestamp, so two taps at once spend one charge. The kill is claimed once and pays everyone on the spot. One fighter's damage is capped
(data_moon_raid.CAP_SHARE), which is what makes the raid impossible to beat alone."""
import logging
import random
import time
import uuid

from pymongo import ReturnDocument

import data_moon_raid as M
from database import bump_counter, col, game_settings
from service_economy import inv_add
from service_player import add_coins, add_xp, get_char, power, xp_to_next

log = logging.getLogger("senka.moon")


def _day() -> str:
    from data_world import day_id
    return day_id()


def _week() -> str:
    from data_world import week_id
    return week_id()


def _cap_share(st: dict) -> float:
    return min(1.0, max(0.01, float(st.get("moon_cap_share", M.CAP_SHARE))))


# ---- finding raids -----------------------------------------------------------------------------------------------------------
async def my_raid(uid: int):
    return await col("moon_raids").find_one({"status": "active", "end_at": {"$gt": time.time()}, f"mem.{uid}": {"$exists": True}})


async def open_raids(limit: int = 6) -> list:
    now = time.time()
    out = []
    async for d in col("moon_raids").find({"status": "active", "end_at": {"$gt": now}}).sort("start_at", -1).limit(30):
        if len(d.get("mem") or {}) < M.MAX_PARTY:
            out.append(d)
        if len(out) >= limit:
            break
    return out


def live_rallies(doc: dict, now: float) -> int:
    return sum(1 for v in (doc.get("rl") or {}).values() if float(v) > now)


async def create(uid: int, st: dict = None):
    """-> (result, doc). result: ok | off | nochar | level | busy | daily | many."""
    st = st or await game_settings()
    if not st.get("moon_on", False):
        return "off", None
    ch = await get_char(uid)
    if not ch:
        return "nochar", None
    if int(ch["level"]) < int(float(st.get("moon_min_level_k", 1.0)) * M.RAID["min_level"]):
        return "level", None
    if await my_raid(uid):
        return "busy", None
    now = time.time()
    if await col("moon_raids").count_documents({"status": "active", "end_at": {"$gt": now}}) >= int(st.get("moon_max_active", 2)):
        return "many", None
    if not await bump_counter(f"mnr:{uid}:{_day()}", 1, int(st.get("moon_daily_openings", M.DAILY_OPENINGS))):
        return "daily", None
    hp = int(M.RAID["hp"] * float(st.get("moon_hp_k", 1.0)))
    doc = {"_id": uuid.uuid4().hex[:10], "owner": uid, "status": "active", "hp": hp, "max_hp": hp, "cap_share": _cap_share(st),
           "start_at": now, "end_at": now + int(st.get("moon_hours", M.HOURS)) * 3600, "mem": {str(uid): M.new_member(now)}, "hits": {}, "rl": {},
           "names": {str(uid): ch["name"]}, "announced": False}
    await col("moon_raids").insert_one(doc)
    return "ok", doc


async def join(uid: int, rid: str, st: dict = None):
    """-> (result, doc). result: ok | gone | full | nochar | level | busy | off."""
    st = st or await game_settings()
    if not st.get("moon_on", False):
        return "off", None
    ch = await get_char(uid)
    if not ch:
        return "nochar", None
    doc = await col("moon_raids").find_one({"_id": rid, "status": "active", "end_at": {"$gt": time.time()}})
    if not doc:
        return "gone", None
    if int(ch["level"]) < int(float(st.get("moon_min_level_k", 1.0)) * M.RAID["min_level"]):
        return "level", doc
    if await my_raid(uid):
        return "busy", doc
    got = await col("moon_raids").update_one({"_id": rid, "status": "active", f"mem.{uid}": {"$exists": False}},
                                             {"$set": {f"mem.{uid}": M.new_member(time.time()), f"names.{uid}": ch["name"]}})
    if not got.modified_count:
        return "busy", doc
    fresh = await col("moon_raids").find_one({"_id": rid})
    if len(fresh.get("mem") or {}) > M.MAX_PARTY:  # lost the race for the last seat
        await col("moon_raids").update_one({"_id": rid}, {"$unset": {f"mem.{uid}": ""}})
        return "full", fresh
    return "ok", fresh


# ---- the fight ---------------------------------------------------------------------------------------------------------------
async def act(uid: int, kind: str, rng=random):
    """kind: hit (Strike) | spc (Special) | rly (Rally). -> (result, doc, info).
    result: none | off | cd | rage | capped | has | maxed | gone | hit | rally | dead. info: dmg, wait, retal, live, cap, settled, mine."""
    now = time.time()
    if kind not in M.KINDS:
        return "none", None, {}
    st = await game_settings()
    if not st.get("moon_on", False):
        return "off", None, {}
    doc = await my_raid(uid)
    if not doc:
        return "none", None, {}
    ch = await get_char(uid)
    if not ch:
        return "none", None, {}
    mem = (doc.get("mem") or {}).get(str(uid)) or M.new_member(now)
    have, wait = M.charges(mem, now, kind)
    if have < 1:
        return "cd", doc, {"wait": wait}
    tk = M.FIELD[kind][0]
    live = live_rallies(doc, now)
    if kind == "rly":
        rl = doc.get("rl") or {}
        if float(rl.get(str(uid), 0)) > now:
            return "has", doc, {"until": float(rl[str(uid)])}
        if live >= M.RALLY_MAX:
            return "maxed", doc, {"live": live}
        new = M.after_use(mem, now, kind)
        sets = {f"mem.{uid}.{k}": v for k, v in new.items()}
        sets[f"rl.{uid}"] = now + M.RALLY_MINUTES * 60
        sets[f"names.{uid}"] = ch["name"]
        after = await col("moon_raids").find_one_and_update(
            {"_id": doc["_id"], "status": "active", "end_at": {"$gt": now}, f"mem.{uid}.{tk}": mem.get(tk)}, {"$set": sets}, return_document=ReturnDocument.AFTER)
        if not after:
            fresh = await my_raid(uid)
            return ("cd", fresh or doc, {"wait": 1}) if fresh else ("gone", doc, {})
        return "rally", after, {"live": live_rallies(after, now)}
    cap = M.cap_for(doc["max_hp"], float(doc.get("cap_share", M.CAP_SHARE)))
    mine = int((doc.get("hits") or {}).get(str(uid), 0))
    if mine >= cap:
        return "capped", doc, {"cap": cap, "mine": mine}
    from service_bleach_systems import stance_mult
    sm = stance_mult(ch)
    if sm == 0.0:
        return "rage", doc, {}
    frac = max(0, doc["hp"]) / max(1, doc["max_hp"])
    dmg = M.hit_damage(power(ch), float(st.get("moon_dmg_k", 150.0)), sm, frac, live, kind, rng)
    dmg = max(1, min(dmg, cap - mine, max(1, int(doc["hp"]))))   # never above your cap, never above what is left
    retal = kind == "hit" and have > 1 and rng.random() < M.RETALIATE
    new = M.after_use(mem, now, kind, 1 if retal else 0)
    sets = {f"mem.{uid}.{k}": v for k, v in new.items()}
    sets[f"names.{uid}"] = ch["name"]
    after = await col("moon_raids").find_one_and_update(
        {"_id": doc["_id"], "status": "active", "end_at": {"$gt": now}, f"mem.{uid}.{tk}": mem.get(tk)},
        {"$inc": {"hp": -dmg, f"hits.{uid}": dmg}, "$set": sets}, return_document=ReturnDocument.AFTER)
    if not after:
        fresh = await my_raid(uid)
        return ("cd", fresh or doc, {"wait": 1}) if fresh else ("gone", doc, {})
    info = {"dmg": dmg, "retal": retal, "cap": cap, "mine": mine + dmg, "live": live}
    if after["hp"] <= 0:
        # announced=True while the payout runs: a raid is created with announced=False, so without this the scheduler tick could
        # pick the dead raid up before settle() has written the rows and announce it with nobody paid. settle() sets it back to False.
        killed = await col("moon_raids").find_one_and_update({"_id": doc["_id"], "status": "active"},
                                                             {"$set": {"status": "dead", "dead_at": now, "killer": uid, "announced": True}},
                                                             return_document=ReturnDocument.AFTER)
        if killed:
            info["settled"] = await settle(killed)
            return "dead", killed, info
    return "hit", after, info


# ---- paying a kill -----------------------------------------------------------------------------------------------------------
async def settle(doc: dict) -> list:
    hits = {int(k): int(v) for k, v in (doc.get("hits") or {}).items() if int(v) > 0}
    ranked = sorted(hits.items(), key=lambda kv: -kv[1])
    killer = int(doc["killer"]) if doc.get("killer") is not None else None
    rows = []
    for rank, (uid, d) in enumerate(ranked):
        try:
            row = await _pay(doc, uid, d, rank, uid == killer)
        except Exception:
            log.exception("moon raid payout failed for %s", uid)
            row = None
        if row:
            rows.append(row)
    await col("moon_raids").update_one({"_id": doc["_id"]}, {"$set": {"rows": rows, "announced": False}})
    return rows


async def _pay(doc: dict, uid: int, dmg: int, rank: int, killer: bool, rng=random):
    ch = await get_char(uid)
    if not ch:
        return None
    share = dmg / max(1, int(doc["max_hp"]))
    w = M.paid_weight(share)
    lvl = int(ch["level"])
    xp, coins, mc = M.reward(lvl, xp_to_next(lvl), w, rank)
    await add_xp(uid, xp, "moon_raid", apply_rate=False, ch=ch)
    await add_coins(uid, coins, "moon_raid")
    titles = M.titles_for(share, rank, killer)
    upd = {"$inc": {"moon_coins": mc}}
    if titles:
        upd["$addToSet"] = {"moon_titles": {"$each": titles}}
    await col("characters").update_one({"user_id": uid}, upd)
    row = {"uid": uid, "name": (doc.get("names") or {}).get(str(uid)) or ch["name"], "dmg": dmg, "share": round(share, 4), "xp": xp, "coins": coins,
           "mc": mc, "titles": titles, "items": [], "top": rank == 0, "killer": killer}
    for iid, p in M.DROPS.items():
        chance = min(0.95, p * (M.TOP_DROP_K if rank == 0 else 1.0) * w)
        if rng.random() < chance and await inv_add(uid, iid, 1, force=True):
            row["items"].append(iid)
    return row


# ---- end of life: expiry and announcements (scheduler tick) ----------------------------------------------------------------------
async def tick() -> dict:
    now = time.time()
    out = {"dead": [], "expired": []}
    try:
        while True:
            d = await col("moon_raids").find_one_and_update({"status": "active", "end_at": {"$lte": now}}, {"$set": {"status": "expired", "announced": False}},
                                                            return_document=ReturnDocument.AFTER)
            if not d:
                break
        for status in ("dead", "expired"):
            for _ in range(5):
                d = await col("moon_raids").find_one_and_update({"status": status, "announced": False}, {"$set": {"announced": True}},
                                                                return_document=ReturnDocument.AFTER)
                if not d:
                    break
                out[status].append(d)
    except Exception:
        log.exception("moon raid tick failed")
    return out


# ---- the shop (Moon Coins) ----------------------------------------------------------------------------------------------------------
async def coins_of(uid: int) -> int:
    ch = await get_char(uid)
    return int((ch or {}).get("moon_coins", 0))


async def shop_state(uid: int) -> dict:
    """{item_id: bought this week}, so the panel can show the weekly limit."""
    out = {}
    from database import counter_get
    for iid, price, lim in M.shop_list():
        if lim:
            out[iid] = await counter_get(f"mns:{uid}:{iid}:{_week()}")
    return out


async def buy(uid: int, item_id: str) -> tuple:
    """-> (result, left). result: ok | none | item | poor | limit | fail."""
    ch = await get_char(uid)
    if not ch:
        return "none", 0
    ps = M.shop_price(item_id)
    if not ps:
        return "item", 0
    price, lim = ps
    key = f"mns:{uid}:{item_id}:{_week()}"
    if lim and not await bump_counter(key, 1, lim, ttl_hours=24 * 8):
        return "limit", 0
    spent = await col("characters").update_one({"user_id": uid, "moon_coins": {"$gte": price}}, {"$inc": {"moon_coins": -price}})
    if not spent.modified_count:
        if lim:
            await col("counters").update_one({"key": key}, {"$inc": {"n": -1}})
        return "poor", 0
    if not await inv_add(uid, item_id, 1, force=True):
        await col("characters").update_one({"user_id": uid}, {"$inc": {"moon_coins": price}})
        if lim:
            await col("counters").update_one({"key": key}, {"$inc": {"n": -1}})
        return "fail", 0
    return "ok", await coins_of(uid)


# ---- titles -------------------------------------------------------------------------------------------------------------------------
async def set_title(uid: int, key: str) -> str:
    """ok | none | unknown | locked. An empty key takes the title off."""
    ch = await get_char(uid)
    if not ch:
        return "none"
    if not key:
        await col("characters").update_one({"user_id": uid}, {"$unset": {"moon_title": ""}})
        return "ok"
    if key not in M.TITLES:
        return "unknown"
    got = await col("characters").update_one({"user_id": uid, "moon_titles": key}, {"$set": {"moon_title": key}})
    return "ok" if got.modified_count or (ch.get("moon_title") == key and key in (ch.get("moon_titles") or [])) else "locked"
