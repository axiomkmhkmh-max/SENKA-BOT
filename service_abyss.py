"""Abyss Raid (رید ورطه) and the Hadō Awakening: database side. Rules, numbers and items are in data_abyss.py.

Collection abyss_raids: one doc per raid {tier, owner, open, status active|dead|expired, hp, max_hp, start_at, end_at,
mem {uid: charges}, hits {uid: damage}, hado {uid: Hadō damage}, names, rows, announced}. A strike is an atomic update guarded by the
member's own charge timestamp, so two taps at once spend one charge. The kill is claimed once and pays everyone on the spot."""
import logging
import random
import time
import uuid

from pymongo import ReturnDocument

from data_abyss import (AWAKEN, BIG_DROPS, HADO, RB_DAILY_ENTRIES, RB_HOURS, RB_MAX_PARTY, STRIKE, TIERS, after_use, awake_mult, charges, drop_chance,
                        hado_damage, paid_weight, quest_item_for, reward, roll_essence, strike_damage)
from data_races import soft_stat
from database import bump_counter, col, game_settings
from service_economy import inv_add, inv_remove
from service_player import add_coins, add_xp, get_char, power, xp_to_next

log = logging.getLogger("senka.abyss")
KIDO_RACES = ("shinigami", "visored")


def _day() -> str:
    from data_world import day_id
    return day_id()


def known_had(ch: dict) -> set:
    out = {int(n) for n in ((ch.get("kido") or {}).get("had") or [])}
    for sid in ch.get("kido_learned") or []:
        if str(sid).startswith("hado"):
            try:
                out.add(int(str(sid)[4:]))
            except ValueError:
                pass
    return out


# ---- finding raids -----------------------------------------------------------------------------------------------------
async def my_raid(uid: int):
    return await col("abyss_raids").find_one({"status": "active", "end_at": {"$gt": time.time()}, f"mem.{uid}": {"$exists": True}})


async def open_raids(limit: int = 6):
    now = time.time()
    out = []
    async for d in col("abyss_raids").find({"status": "active", "open": True, "end_at": {"$gt": now}}).sort("start_at", -1).limit(30):
        if len(d.get("mem") or {}) < RB_MAX_PARTY:
            out.append(d)
        if len(out) >= limit:
            break
    return out


def _member(now: float) -> dict:
    return {"t": now, "c": STRIKE["cap"], "ht": now, "hc": HADO["cap"]}


async def create(uid: int, tier: int, open_: bool):
    """-> (result, doc). result: ok | off | tier | nochar | level | busy | daily."""
    st = await game_settings()
    if not st.get("abyss_on", True):
        return "off", None
    if tier not in TIERS:
        return "tier", None
    ch = await get_char(uid)
    if not ch:
        return "nochar", None
    if int(ch["level"]) < int(st.get("abyss_min_level_k", 1.0) * TIERS[tier]["min_level"]):
        return "level", None
    if await my_raid(uid):
        return "busy", None
    if not await bump_counter(f"abr:{uid}:{_day()}", 1, int(st.get("abyss_daily_entries", RB_DAILY_ENTRIES))):
        return "daily", None
    now = time.time()
    hp = int(TIERS[tier]["hp"] * float(st.get("abyss_hp_k", 1.0)))
    doc = {"_id": uuid.uuid4().hex[:10], "tier": tier, "owner": uid, "open": bool(open_), "status": "active", "hp": hp, "max_hp": hp,
           "start_at": now, "end_at": now + int(st.get("abyss_hours", RB_HOURS)) * 3600, "mem": {str(uid): _member(now)}, "hits": {}, "hado": {},
           "names": {str(uid): ch["name"]}, "announced": False}
    await col("abyss_raids").insert_one(doc)
    return "ok", doc


async def join(uid: int, rid: str):
    """-> (result, doc). result: ok | gone | full | nochar | level | busy | off."""
    st = await game_settings()
    if not st.get("abyss_on", True):
        return "off", None
    ch = await get_char(uid)
    if not ch:
        return "nochar", None
    doc = await col("abyss_raids").find_one({"_id": rid, "status": "active", "open": True, "end_at": {"$gt": time.time()}})
    if not doc:
        return "gone", None
    if int(ch["level"]) < int(st.get("abyss_min_level_k", 1.0) * TIERS[doc["tier"]]["min_level"]):
        return "level", doc
    if await my_raid(uid):
        return "busy", doc
    now = time.time()
    got = await col("abyss_raids").update_one({"_id": rid, "status": "active", f"mem.{uid}": {"$exists": False}},
                                              {"$set": {f"mem.{uid}": _member(now), f"names.{uid}": ch["name"]}})
    if not got.modified_count:
        return "busy", doc
    fresh = await col("abyss_raids").find_one({"_id": rid})
    if len(fresh.get("mem") or {}) > RB_MAX_PARTY:  # lost the race for the last seat
        await col("abyss_raids").update_one({"_id": rid}, {"$unset": {f"mem.{uid}": ""}})
        return "full", fresh
    return "ok", fresh


# ---- the fight ---------------------------------------------------------------------------------------------------------------
async def act(uid: int, kind: str):
    """kind: 'hit' (blade strike) or 'had' (Hadō). -> (result, doc, info). result: none | cd | rage | norace | noskill | gone | hit | dead.
    info: dmg, n (spell number), wait (seconds), awakened (a quest finished with this cast), settled (rows when this cast killed it)."""
    now = time.time()
    doc = await my_raid(uid)
    if not doc:
        return "none", None, {}
    ch = await get_char(uid)
    if not ch:
        return "none", None, {}
    st = await game_settings()
    mem = (doc.get("mem") or {}).get(str(uid)) or _member(now)
    ck = "strike" if kind == "hit" else "hado"
    have, wait = charges(mem, now, ck)
    if have < 1:
        return "cd", doc, {"wait": wait}
    frac = doc["hp"] / max(1, doc["max_hp"])
    info = {}
    if kind == "hit":
        from service_bleach_systems import stance_mult
        sm = stance_mult(ch)
        if sm == 0.0:
            return "rage", doc, {}
        dmg = strike_damage(power(ch), float(st.get("abyss_dmg_k", 150.0)), sm, frac)
    else:
        if ch.get("race") not in KIDO_RACES:
            return "norace", doc, {}
        known = known_had(ch)
        if not known:
            return "noskill", doc, {}
        pending = [n for n, q in (ch.get("awk") or {}).items() if int(n) in known and int(q.get("s", 0)) == 3]
        n = max(int(x) for x in pending) if pending else max(known)
        dmg = hado_damage(soft_stat((ch.get("stats") or {}).get("kido", 0)), int(ch["level"]), n, float(st.get("abyss_hado_k", 60.0)), frac,
                          awake_mult(ch.get("awakened"), n))
        info["n"] = n
    if not doc.get("open") or len(doc.get("mem") or {}) <= 1:  # a solo raid hits a little harder (live key abyss_solo_k)
        dmg = max(1, int(dmg * float(st.get("abyss_solo_k", 1.10))))
        info["solo"] = True
    info["dmg"] = dmg
    new = after_use(mem, now, ck)
    tk = "t" if kind == "hit" else "ht"
    sets = {f"mem.{uid}.{k}": v for k, v in new.items()}
    sets[f"names.{uid}"] = ch["name"]
    incs = {"hp": -dmg, f"hits.{uid}": dmg}
    if kind == "had":
        incs[f"hado.{uid}"] = dmg
    after = await col("abyss_raids").find_one_and_update({"_id": doc["_id"], "status": "active", "end_at": {"$gt": now}, f"mem.{uid}.{tk}": mem.get(tk)},
                                                         {"$inc": incs, "$set": sets}, return_document=ReturnDocument.AFTER)
    if not after:
        fresh = await my_raid(uid)
        return ("cd", fresh or doc, {"wait": 1}) if fresh else ("gone", doc, {})
    if kind == "had":
        info["awakened"] = await _quest_progress(uid, info["n"], dmg)
    if after["hp"] <= 0:
        killed = await col("abyss_raids").find_one_and_update({"_id": doc["_id"], "status": "active"}, {"$set": {"status": "dead", "dead_at": now}},
                                                              return_document=ReturnDocument.AFTER)
        if killed:
            info["settled"] = await settle(killed)
            return "dead", killed, info
    return "hit", after, info


async def _quest_progress(uid: int, n: int, dmg: int) -> bool:
    """Hadō damage counts for step 3 of that spell's Awakening. True when this cast completed the quest."""
    q = AWAKEN.get(int(n))
    if not q:
        return False
    got = await col("characters").find_one_and_update({"user_id": uid, f"awk.{n}.s": 3}, {"$inc": {f"awk.{n}.d": int(dmg)}}, return_document=ReturnDocument.AFTER)
    if not got or int(got["awk"][str(n)].get("d", 0)) < q["dmg"]:
        return False
    done = await col("characters").update_one({"user_id": uid, f"awk.{n}.s": 3}, {"$set": {f"awk.{n}.s": 4}, "$addToSet": {"awakened": int(n)}})
    return bool(done.modified_count)


# ---- paying a kill ---------------------------------------------------------------------------------------------------------------
async def settle(doc: dict) -> list:
    tier = int(doc["tier"])
    hits = {int(k): int(v) for k, v in (doc.get("hits") or {}).items() if int(v) > 0}
    total = max(1, sum(hits.values()))
    ranked = sorted(hits.items(), key=lambda kv: -kv[1])
    top_uid = ranked[0][0] if ranked else None
    rows = []
    for uid, d in ranked:
        try:
            row = await _pay(doc, tier, uid, d, d / total, uid == top_uid)
        except Exception:
            log.exception("abyss payout failed for %s", uid)
            row = None
        if row:
            rows.append(row)
    await col("abyss_raids").update_one({"_id": doc["_id"]}, {"$set": {"rows": rows, "announced": False}})
    return rows


async def _pay(doc: dict, tier: int, uid: int, dmg: int, share: float, top: bool):
    ch = await get_char(uid)
    if not ch:
        return None
    lvl = int(ch["level"])
    w = paid_weight(share)
    xp, coins = reward(tier, lvl, xp_to_next(lvl), w)
    await add_xp(uid, xp, "abyss", apply_rate=False, ch=ch)
    await add_coins(uid, coins, "abyss")
    stat, pts, grand = roll_essence(tier)
    await col("characters").update_one({"user_id": uid}, {"$inc": {f"stats.{stat}": pts}})
    row = {"uid": uid, "name": (doc.get("names") or {}).get(str(uid)) or ch["name"], "dmg": dmg, "share": round(share, 4), "xp": xp, "coins": coins,
           "stat": stat, "pts": pts, "grand": grand, "items": [], "quest": None, "top": top}
    for iid, p in BIG_DROPS.get(tier, []):
        if random.random() < (p if top else p / 3) and await inv_add(uid, iid, 1, force=True):
            row["items"].append(iid)
    for n, q in sorted((ch.get("awk") or {}).items(), key=lambda kv: -int(kv[0])):
        stage = int(q.get("s", 0))
        iid = quest_item_for(int(n), stage, tier)
        if iid and random.random() < drop_chance(tier, stage, top) and await inv_add(uid, iid, 1, force=True):
            row["quest"] = iid
            break
    return row


# ---- end of life: expiry and announcements (scheduler tick) --------------------------------------------------------------------------
async def tick() -> dict:
    now = time.time()
    out = {"dead": [], "expired": []}
    try:
        while True:
            d = await col("abyss_raids").find_one_and_update({"status": "active", "end_at": {"$lte": now}}, {"$set": {"status": "expired", "announced": False}},
                                                             return_document=ReturnDocument.AFTER)
            if not d:
                break
        for status, key in (("dead", "dead"), ("expired", "expired")):
            for _ in range(5):
                d = await col("abyss_raids").find_one_and_update({"status": status, "announced": False}, {"$set": {"announced": True}},
                                                                 return_document=ReturnDocument.AFTER)
                if not d:
                    break
                out[key].append(d)
    except Exception:
        log.exception("abyss tick failed")
    return out


# ---- Hadō Awakening quest ---------------------------------------------------------------------------------------------------------------
async def quest_view(uid: int):
    ch = await get_char(uid)
    if not ch:
        return None
    known = known_had(ch) if ch.get("race") in KIDO_RACES else set()
    return {"eligible": ch.get("race") in KIDO_RACES, "known": known, "awk": ch.get("awk") or {}, "awakened": sorted(int(x) for x in (ch.get("awakened") or []))}


async def quest_start(uid: int, n: int) -> str:
    """ok | none | race | unknown | known (not learned) | done | started."""
    ch = await get_char(uid)
    if not ch:
        return "none"
    if n not in AWAKEN:
        return "unknown"
    if ch.get("race") not in KIDO_RACES:
        return "race"
    if n not in known_had(ch):
        return "known"
    if n in {int(x) for x in (ch.get("awakened") or [])}:
        return "done"
    got = await col("characters").update_one({"user_id": uid, f"awk.{n}": {"$exists": False}}, {"$set": {f"awk.{n}": {"s": 1, "d": 0}}})
    return "ok" if got.modified_count else "started"


async def quest_offer(uid: int, n: int):
    """Hand in the item of the current step. -> (result, stage_after). result: ok | none | nostep | noitem."""
    ch = await get_char(uid)
    q = ((ch or {}).get("awk") or {}).get(str(n))
    if not q:
        return "none", 0
    s = int(q.get("s", 0))
    if s not in (1, 2):
        return "nostep", s
    iid = AWAKEN[n]["items"][s - 1]
    if not await inv_remove(uid, iid, 1):
        return "noitem", s
    adv = await col("characters").update_one({"user_id": uid, f"awk.{n}.s": s}, {"$set": {f"awk.{n}.s": s + 1}})
    if not adv.modified_count:
        await inv_add(uid, iid, 1, force=True, keep=True)  # never swallow the item
        return "nostep", s
    return "ok", s + 1
