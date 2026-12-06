"""THE LAST CHRISTMAS: database side. Rules, numbers and items are in data_xmas.py.

Collections
  xmas_events   one doc per year, _id "xmas:<year>": status active -> finalizing -> ended (or "missed" when the bot was never up during the day),
                zones {zone: foes, gifts, corr, cleared, seal_hp, seal_max, seal_down}, boss {hp, max, sd (seals broken), dead, warm {uid: until}},
                corruption, last_tick, ending, rows_built, ann_start / ann_boss / ann_end. THE WHOLE STATE LIVES HERE, never in Python memory.
  xmas_members  one doc per player and year, _id "<year>:<uid>": Winter Points (wp), boss points (bwp), damage, kills, shards, chill, missions...
  xmas_rewards  the final reward ledger, _id "<year>:<uid>:<key>": pending -> granting -> done. Built once, paid in batches, resumes after a restart.
  xmas_history  one doc per finished year (ending, totals, podium): the permanent record.
  xmas_claims   one-shot markers (a fight settled, a fight left).

Idempotence: every payout goes through _grant(), which writes a marker ("<year>:<uid>:<key>:c|:s|:i") in the SAME atomic update that pays,
so paying twice (a retry, a restart in the middle of a batch, a manual claim followed by the automatic one) pays once.
Timing: the clock is read through now() and can be replaced with set_clock() in tests. Phase: before -> nothing exists; active -> tick creates the
event doc once (unique _id) and simulates the world; after -> tick closes it, decides the ending, builds the reward rows and pays them.
"""
import logging
import random
import time
import uuid
from datetime import datetime, timedelta, timezone

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

import data_xmas as X
from config import settings
from database import bump_counter, col, game_settings, try_cooldown
from service_economy import inv_get
from service_player import add_coins, add_xp, get_char

log = logging.getLogger("senka.xmas")

# ---- clock and timezone (injectable) -------------------------------------------------------------------------------------------------
_clock = time.time
_tz_name = None


def now() -> float:
    return float(_clock())


def set_clock(fn=None):
    global _clock
    _clock = fn or time.time


def set_timezone(name=None):
    global _tz_name
    _tz_name = name


def tz():
    return X.get_tz(_tz_name if _tz_name is not None else settings.event_timezone)


def phase_info(t: float = None) -> dict:
    """{year, phase: before|active|after, start, end} for the event of the clock's own year."""
    t = now() if t is None else t
    y, ph = X.phase_at(t, tz())
    s, e = X.window(y, tz())
    return {"year": y, "phase": ph, "start": s, "end": e}


# ---- the world cache: only a speed-up for hot paths (service_worldcore.mods_for); the truth is the database --------------------------------
_world = {"on": False, "corr": 0.0, "end": 0.0}
_NEUTRAL = {"enemy": 1.0, "drop": 1.0, "xp": 1.0, "coin": 1.0}


def world_mods() -> dict:
    """Winter Corruption seen by ordinary fights while the event is open. Neutral (all 1.0) before, after and when unknown."""
    if not _world["on"] or now() >= _world["end"]:
        return dict(_NEUTRAL)
    try:
        from database import settings_cached
        return X.world_mods(_world["corr"], settings_cached())
    except Exception:
        return dict(_NEUTRAL)


def _refresh_world(ev: dict = None):
    if ev and ev.get("status") == "active":
        _world.update(on=True, corr=float(ev.get("corruption", 0.0)), end=float(ev.get("end_ts", 0.0)))
    else:
        _world.update(on=False, corr=0.0, end=0.0)


# ---- reading the state -----------------------------------------------------------------------------------------------------------------
async def get_event(year: int = None):
    year = phase_info()["year"] if year is None else year
    return await col("xmas_events").find_one({"_id": X.event_id(year)})


async def active_event():
    """The event doc while it is really open (status active AND the clock inside the window), else None."""
    pi = phase_info()
    if pi["phase"] != "active":
        return None
    ev = await col("xmas_events").find_one({"_id": X.event_id(pi["year"]), "status": "active"})
    return ev if ev and now() < float(ev["end_ts"]) else None


def live_warm(ev: dict, t: float = None) -> int:
    t = now() if t is None else t
    return sum(1 for v in ((ev.get("boss") or {}).get("warm") or {}).values() if float(v) > t)


# ---- members ---------------------------------------------------------------------------------------------------------------------------
async def ensure_member(uid: int, ch: dict, year: int, st: dict = None) -> dict:
    mid = X.member_id(year, uid)
    m = await col("xmas_members").find_one({"_id": mid})
    if m:
        return m
    st = st or await game_settings()
    t = now()
    doc = {"_id": mid, "year": year, "uid": int(uid), "name": ch.get("name", ""), "wp": 0, "bwp": 0, "dmg": 0, "seal_dmg": 0, "kills": 0, "elite": 0,
           "sup": 0, "gifts": 0, "seals": 0, "last_hit": 0, "shards": 0, "chill": 0, "chill_at": t, "missions_done": 0, "joined_at": t, "paid": [],
           "claimed": [], "zone_kills": {}, "gift_gear": 0,
           "missions": {str(m_["i"]): m_ for m_ in X.assign_missions(uid, year, st)}}
    try:
        await col("xmas_members").insert_one(doc)
        await col("xmas_events").update_one({"_id": X.event_id(year)}, {"$inc": {"players": 1}})
    except DuplicateKeyError:
        pass
    return await col("xmas_members").find_one({"_id": mid}) or doc


async def _member_add(uid: int, year: int, inc: dict, sets: dict = None):
    upd = {"$inc": {k: v for k, v in inc.items() if v}}
    if sets:
        upd["$set"] = sets
    if not upd["$inc"]:
        del upd["$inc"]
    if upd:
        await col("xmas_members").update_one({"_id": X.member_id(year, uid)}, upd)


async def _mission_progress(uid: int, year: int, kind: str, zone: str = None, n: int = 1) -> list:
    """Advance the player's matching secret missions; returns the missions that just became done. Never raises into gameplay."""
    done_now = []
    try:
        mid = X.member_id(year, uid)
        m = await col("xmas_members").find_one({"_id": mid})
        for i, mission in ((m or {}).get("missions") or {}).items():
            if not X.mission_hit(mission, kind, zone):
                continue
            await col("xmas_members").update_one({"_id": mid, f"missions.{i}.done": False},
                                                 {"$inc": {f"missions.{i}.prog": n}, "$set": {f"missions.{i}.seen": True}})
            fin = await col("xmas_members").update_one(
                {"_id": mid, f"missions.{i}.done": False, f"missions.{i}.prog": {"$gte": int(mission["target"])}},
                {"$set": {f"missions.{i}.done": True}, "$inc": {"missions_done": 1, "wp": X.MISSION_WP}})
            if getattr(fin, "modified_count", 0):
                done_now.append(i)
    except Exception:
        log.exception("xmas mission progress failed for %s", uid)
    return done_now


# ---- paying: one idempotent primitive ----------------------------------------------------------------------------------------------------
async def _owned(uid: int, iid: str, ch: dict = None) -> bool:
    ch = ch or await get_char(uid) or {}
    if iid in (ch.get("weapon_id"), ch.get("armor_id"), ch.get("acc_id"), ch.get("charm_id")) or iid in (ch.get("cosmetics") or {}).values():
        return True
    inv = await col("inventories").find_one({"user_id": uid}) or {}
    return int((inv.get("items") or {}).get(iid, 0)) > 0


async def _grant(uid: int, year: int, marker: str, reward: dict, level: int = None) -> dict:
    """Pay coins, Frost Shards and items EXACTLY ONCE per marker. -> what was really paid {coins, shards, items}.
    A second call with the same marker pays nothing. Event gear and cosmetics are never duplicated. Items ignore bag capacity (they are never lost)."""
    paid = {"coins": 0, "shards": 0, "items": {}}
    ch = await get_char(uid)
    if not ch:
        return paid
    level = int(level if level is not None else ch.get("level", 1))
    coins = int(int(reward.get("coins", 0)) * X.coin_scale(level))
    if coins > 0:
        r = await col("characters").update_one({"user_id": uid, "xmas_paid": {"$ne": marker + ":c"}},
                                               {"$inc": {"coins": coins}, "$addToSet": {"xmas_paid": marker + ":c"}})
        if getattr(r, "modified_count", 0):
            paid["coins"] = coins
    shards = int(reward.get("shards", 0))
    if shards > 0:
        r = await col("xmas_members").update_one({"_id": X.member_id(year, uid), "paid": {"$ne": marker + ":s"}},
                                                 {"$inc": {"shards": shards}, "$addToSet": {"paid": marker + ":s"}})
        if getattr(r, "modified_count", 0):
            paid["shards"] = shards
    items = {}
    for iid, q in (reward.get("items") or {}).items():
        if int(q) <= 0:
            continue
        if iid in X.XM_ITEM_IDS and await _owned(uid, iid, ch):
            continue                                  # permanent gear / cosmetic: one copy is enough
        items[iid] = int(q)
    if items:
        await inv_get(uid)                            # makes sure the bag document exists
        r = await col("inventories").update_one({"user_id": uid, "xmas_paid": {"$ne": marker + ":i"}},
                                                {"$inc": {f"items.{k}": v for k, v in items.items()}, "$addToSet": {"xmas_paid": marker + ":i"}})
        if getattr(r, "modified_count", 0):
            paid["items"] = items
    return paid


# ---- the scheduler entry point -------------------------------------------------------------------------------------------------------------
async def tick() -> dict:
    """Called by scheduler.tick (single active instance by lease) every few seconds; every step is idempotent and safe to repeat.
    -> {'started': doc|None, 'boss_dead': doc|None, 'ended': doc|None} : announcements to send (each is handed out ONCE, claimed in the database)."""
    out = {"started": None, "boss_dead": None, "ended": None}
    try:
        st = await game_settings()
        t = now()
        pi = phase_info(t)
        eid = X.event_id(pi["year"])
        # 1) anything still open whose day is over (also after a long downtime or a year change): close it
        async for d in col("xmas_events").find({"status": {"$in": ["active", "finalizing"]}}):
            if d["status"] == "active" and t >= float(d["end_ts"]):
                await _begin_finalize(d, t)
            if d["status"] == "finalizing":
                await _finish(d["_id"], st, t)
        # 2) this year's event
        doc = await col("xmas_events").find_one({"_id": eid})
        if pi["phase"] == "active":
            if doc is None and int(st.get("xmas_on", 1)):
                doc = await _activate(pi, st, t)
            if doc and doc["status"] == "active":
                await _simulate(doc, st, t)
        elif pi["phase"] == "after" and doc is None:
            try:   # the bot was down for the whole day: record that it never ran, so nothing starts retroactively
                await col("xmas_events").insert_one({"_id": eid, "year": pi["year"], "status": "missed", "start_ts": pi["start"], "end_ts": pi["end"], "missed_at": t})
            except DuplicateKeyError:
                pass
        doc = await col("xmas_events").find_one({"_id": eid})
        _refresh_world(doc if doc and t < float(doc.get("end_ts", 0)) else None)
        # 3) announcements, each claimed once
        out["started"] = await _claim_flag(eid, "ann_start", {"status": {"$in": ["active", "finalizing", "ended"]}})
        if doc and (doc.get("boss") or {}).get("dead"):
            out["boss_dead"] = await _claim_flag(eid, "ann_boss", {"boss.dead": True})
        out["ended"] = await _claim_flag(eid, "ann_end", {"status": "ended"})
    except Exception:
        log.exception("xmas tick failed")
    return out


async def _claim_flag(eid: str, flag: str, cond: dict):
    q = {"_id": eid, flag: {"$ne": True}}
    q.update(cond)
    return await col("xmas_events").find_one_and_update(q, {"$set": {flag: True}}, return_document=ReturnDocument.AFTER)


async def _hp_players(st: dict) -> int:
    try:
        from service_worldcore import active_players
        n = int(await active_players(24))
    except Exception:
        n = 0
    return max(int(st.get("xmas_hp_min_players", 30)), min(int(st.get("xmas_hp_max_players", 1500)), n))


async def _activate(pi: dict, st: dict, t: float):
    """Create the event doc. The unique _id makes this happen once even if two instances race or the bot restarts."""
    n = await _hp_players(st)
    boss_hp = int(float(st.get("xmas_boss_hp", 300_000)) * n)
    seal_hp = int(float(st.get("xmas_seal_hp", 40_000)) * n)
    zones = {}
    for zid, z in X.ZONES.items():
        zones[zid] = {"foes": int(st.get("xmas_foe_start", 15)), "gifts": int(st.get("xmas_gift_start", 5)), "corr": float(st.get("xmas_corr_start", 25.0)),
                      "cleared": 0, "seal_hp": seal_hp if z["seal"] else 0, "seal_max": seal_hp if z["seal"] else 0, "seal_down": False}
    doc = {"_id": X.event_id(pi["year"]), "year": pi["year"], "status": "active", "start_ts": pi["start"], "end_ts": pi["end"], "activated_at": t,
           "last_tick": t, "zones": zones, "boss": {"hp": boss_hp, "max": boss_hp, "sd": 0, "dead": False, "warm": {}, "last_attack": None},
           "corruption": X.world_corruption(zones), "players": 0, "sized_for": n}
    try:
        await col("xmas_events").insert_one(doc)
        log.info("THE LAST CHRISTMAS %s opened (boss %s HP for %s players)", pi["year"], boss_hp, n)
        return doc
    except DuplicateKeyError:
        return await col("xmas_events").find_one({"_id": doc["_id"]})


async def _simulate(doc: dict, st: dict, t: float, rng=random):
    """Spawn enemies and gifts and let the Corruption grow, once a minute, with catch-up capped at 10 minutes after a restart."""
    prev = await col("xmas_events").find_one_and_update({"_id": doc["_id"], "status": "active", "last_tick": {"$lte": t - 60}}, {"$set": {"last_tick": t}})
    if not prev:
        return
    minutes = max(0.0, min(10.0, (t - float(prev["last_tick"])) / 60.0))
    cap_f, cap_g = int(st.get("xmas_foe_cap", 40)), int(st.get("xmas_gift_cap", 12))
    for zid in X.ZONE_IDS:
        z = prev["zones"][zid]
        def whole(x):
            return int(x) + (1 if rng.random() < x - int(x) else 0)
        add_f = max(0, min(whole(float(st.get("xmas_spawn_per_min", 6.0)) * minutes), cap_f - int(z["foes"])))
        add_g = max(0, min(whole(float(st.get("xmas_gift_per_min", 0.6)) * minutes), cap_g - int(z["gifts"])))
        dc = X.corr_growth(int(z["foes"]), cap_f, minutes, st)
        inc = {}
        if add_f:
            inc[f"zones.{zid}.foes"] = add_f
        if add_g:
            inc[f"zones.{zid}.gifts"] = add_g
        if dc:
            inc[f"zones.{zid}.corr"] = dc
        if inc:
            await col("xmas_events").update_one({"_id": doc["_id"], "status": "active"}, {"$inc": inc})
        await col("xmas_events").update_one({"_id": doc["_id"], f"zones.{zid}.corr": {"$gt": 100.0}}, {"$set": {f"zones.{zid}.corr": 100.0}})
    fresh = await col("xmas_events").find_one({"_id": doc["_id"]})
    await col("xmas_events").update_one({"_id": doc["_id"]}, {"$set": {"corruption": X.world_corruption(fresh["zones"])}})


# ---- the end: ending, ledger, batches ---------------------------------------------------------------------------------------------------
async def _begin_finalize(d: dict, t: float):
    """Atomic active -> finalizing: from here no action can change the state (every action filters on status active)."""
    got = await col("xmas_events").find_one_and_update({"_id": d["_id"], "status": "active"}, {"$set": {"status": "finalizing", "finalize_at": t}},
                                                       return_document=ReturnDocument.AFTER)
    if got:
        d.update(got)


async def _finish(eid: str, st: dict, t: float):
    # a short lease so two ticks never run the same closing at once
    d = await col("xmas_events").find_one_and_update(
        {"_id": eid, "status": "finalizing", "$or": [{"fin_lease": {"$exists": False}}, {"fin_lease": {"$lte": t}}]}, {"$set": {"fin_lease": t + 90}},
        return_document=ReturnDocument.AFTER)
    if not d:
        return
    year = int(d["year"])
    if not d.get("ending"):
        corr = float(d.get("corruption", 0.0))
        ending = X.decide_ending(bool((d.get("boss") or {}).get("dead")), corr, st)
        stats = await _totals(year)
        await col("xmas_events").update_one({"_id": eid, "ending": {"$exists": False}},
                                            {"$set": {"ending": {"id": ending, "corruption": round(corr, 2), "boss_dead": bool((d.get("boss") or {}).get("dead")),
                                                                 "seals": int((d.get("boss") or {}).get("sd", 0)), "at": t, **stats}}})
        d = await col("xmas_events").find_one({"_id": eid})
    ending = d["ending"]["id"]
    if not d.get("rows_built"):
        await _build_rows(d, ending, st)
        await col("xmas_events").update_one({"_id": eid}, {"$set": {"rows_built": True}})
        await _write_history(d, ending)
    left = await _distribute(year, 60, t)
    if left == 0:
        await col("xmas_events").update_one({"_id": eid, "status": "finalizing"},
                                            {"$set": {"status": "ended", "ended_at": t, "world_restored": True},
                                             "$unset": {"fin_lease": ""}})
        # the temporary world goes back to normal: no enemy, no gift, nothing left to spawn
        for zid in X.ZONE_IDS:
            await col("xmas_events").update_one({"_id": eid}, {"$set": {f"zones.{zid}.foes": 0, f"zones.{zid}.gifts": 0}})
        _refresh_world(None)
    else:
        await col("xmas_events").update_one({"_id": eid}, {"$set": {"fin_lease": 0}})   # more batches next tick


async def _totals(year: int) -> dict:
    n = k = 0
    dmg = 0
    async for m in col("xmas_members").find({"year": year}):
        n += 1
        k += int(m.get("kills", 0))
        dmg += int(m.get("dmg", 0))
    return {"players": n, "kills": k, "boss_damage": dmg}


async def _ranking(year: int) -> list:
    rows = []
    async for m in col("xmas_members").find({"year": year, "bwp": {"$gt": 0}}):
        rows.append(m)
    rows.sort(key=lambda m: (-int(m["bwp"]), int(m["uid"])))
    return rows


async def _build_rows(d: dict, ending: str, st: dict):
    """The whole final ledger, built from the frozen member stats. Re-running it adds nothing (deterministic ids)."""
    year = int(d["year"])
    ranks = {m["uid"]: i + 1 for i, m in enumerate(await _ranking(year))}
    E = X.ENDINGS[ending]
    surv_wp = int(st.get("xmas_survivor_wp", 150))
    t = now()

    async def add(m, key, reward):
        if not reward:
            return
        rid = f"{year}:{m['uid']}:{key}"
        try:
            await col("xmas_rewards").insert_one({"_id": rid, "year": year, "uid": int(m["uid"]), "key": key, "reward": reward, "status": "pending", "created": t, "tries": 0})
        except DuplicateKeyError:
            pass

    async for m in col("xmas_members").find({"year": year}):
        uid = int(m["uid"])
        wp, bwp = int(m.get("wp", 0)), int(m.get("bwp", 0))
        if wp >= surv_wp:
            await add(m, "survivor", X.merge_reward(E["survivor"], {"items": {X.XM_SURVIVOR["_id"]: 1}}))
        if bwp > 0 and E["fighter"]:
            await add(m, "fighter", E["fighter"])
        r = ranks.get(uid)
        if r:
            await add(m, "rank", X.rank_reward(r, ending))
            if r == 1:
                await add(m, "defied", {"items": {X.XM_DEFIED["_id"]: 1}})
        for key, (stat, need, reward) in X.SECRETS.items():
            if int(m.get(stat, 0)) >= need:
                await add(m, "secret_" + key, reward)
        for thr, reward in X.MILESTONES:      # earned but never claimed: paid now, with the same marker a manual claim uses
            if wp >= thr and f"ms{thr}" not in (m.get("claimed") or []):
                await add(m, f"ms{thr}", {**reward, "marker": f"ms{thr}"})
        for i, mi in (m.get("missions") or {}).items():
            if mi.get("done") and f"m{i}" not in (m.get("claimed") or []):
                await add(m, f"m{i}", {**X.MISSIONS[mi["kind"]][1], "marker": f"m{i}"})
        if int(m.get("missions_done", 0)) >= X.MISSION_COUNT and "mbonus" not in (m.get("claimed") or []):
            await add(m, "mbonus", {**X.MISSION_BONUS, "marker": "mbonus"})
        await add(m, "convert", {"convert": True})


async def _write_history(d: dict, ending: str):
    year = int(d["year"])
    top = [{"uid": int(m["uid"]), "name": m.get("name", ""), "bwp": int(m["bwp"]), "dmg": int(m.get("dmg", 0))} for m in (await _ranking(year))[:10]]
    wtop = []
    async for m in col("xmas_members").find({"year": year}).sort("wp", -1).limit(10):
        wtop.append({"uid": int(m["uid"]), "name": m.get("name", ""), "wp": int(m.get("wp", 0))})
    rec = {"_id": year, "year": year, "ending": ending, "corruption": d["ending"]["corruption"], "boss_dead": d["ending"]["boss_dead"], "seals": d["ending"]["seals"],
           "players": d["ending"].get("players", 0), "kills": d["ending"].get("kills", 0), "boss_damage": d["ending"].get("boss_damage", 0),
           "boss_top": top, "wp_top": wtop, "start_ts": d["start_ts"], "end_ts": d["end_ts"], "at": now()}
    try:
        await col("xmas_history").insert_one(rec)
    except DuplicateKeyError:
        pass


async def _apply_row(row: dict):
    uid, year = int(row["uid"]), int(row["year"])
    reward = dict(row["reward"])
    marker = f"{year}:{uid}:{reward.pop('marker', row['key'])}"
    if reward.pop("convert", False):
        m = await col("xmas_members").find_one({"_id": X.member_id(year, uid)}) or {}
        if int(m.get("shards", 0)) <= 0:
            return
        reward = {"coins": int(m["shards"]) * X.SHARD_COIN}
    await _grant(uid, year, marker, reward)
    await col("xmas_members").update_one({"_id": X.member_id(year, uid)}, {"$addToSet": {"claimed": reward_key(row)}})


def reward_key(row: dict) -> str:
    return str((row.get("reward") or {}).get("marker") or row["key"])


async def _distribute(year: int, limit: int, t: float) -> int:
    """Pay a batch of pending ledger rows. Rows left 'granting' by a crash are picked up again after their lease. -> rows still unpaid."""
    n = 0
    while n < limit:
        row = await col("xmas_rewards").find_one_and_update({"year": year, "status": "pending"}, {"$set": {"status": "granting", "lease": t + 120}},
                                                            return_document=ReturnDocument.AFTER)
        if not row:
            row = await col("xmas_rewards").find_one_and_update({"year": year, "status": "granting", "lease": {"$lte": t}}, {"$set": {"lease": t + 120}},
                                                                return_document=ReturnDocument.AFTER)
        if not row:
            break
        try:
            await _apply_row(row)
            await col("xmas_rewards").update_one({"_id": row["_id"]}, {"$set": {"status": "done", "done_at": t}})
        except Exception:
            log.exception("xmas reward row %s failed", row.get("_id"))
            tries = int(row.get("tries", 0)) + 1
            await col("xmas_rewards").update_one({"_id": row["_id"]}, {"$set": {"status": "failed" if tries >= 5 else "pending", "tries": tries}})
            break
        n += 1
    return await col("xmas_rewards").count_documents({"year": year, "status": {"$in": ["pending", "granting"]}})


# ---- Frozen World: hunting enemies with the real PvE engine ----------------------------------------------------------------------------
async def start_hunt(uid: int, lang: str, zone: str, kind: str = None, consume: bool = True, rng=random):
    """-> (status, battle doc). status: ok | off | nochar | level | busy | zone | empty. The enemy is taken from the shared zone pool first and
    given back if the fight cannot start, is lost or is left."""
    if zone not in X.ZONES:
        return "zone", None
    ev = await active_event()
    if not ev:
        return "off", None
    st = await game_settings()
    ch = await get_char(uid)
    if not ch:
        return "nochar", None
    if int(ch["level"]) < int(st.get("xmas_min_level", 5)):
        return "level", None
    from service_combat import active_pve, duel_busy, pve_start
    if await active_pve(uid) or await duel_busy(uid):
        return "busy", None
    year = int(ev["year"])
    await ensure_member(uid, ch, year, st)
    if consume:
        got = await col("xmas_events").find_one_and_update({"_id": ev["_id"], "status": "active", f"zones.{zone}.foes": {"$gte": 1}},
                                                           {"$inc": {f"zones.{zone}.foes": -1}}, return_document=ReturnDocument.AFTER)
        if not got:
            return "empty", None
        ev = got
    kind = kind or ("elite" if rng.random() < float(st.get("xmas_elite_chance", 0.12)) else "frost")
    scale = X.enemy_scale(zone, float(ev["zones"][zone]["corr"]), st, kind)
    try:
        doc = await pve_start(uid, lang, scale=scale, dungeon={"id": "xmas", "xmas": True, "zone": zone, "kind": kind, "yr": year, "stage": 1, "total": 2,
                                                              "scale": scale, "pool": "foes" if consume else "gifts"})
    except Exception:
        await _refund(ev["_id"], zone, "foes" if consume else "gifts")
        raise
    return "ok", doc


async def _refund(eid: str, zone: str, pool: str):
    await col("xmas_events").update_one({"_id": eid, "status": "active"}, {"$inc": {f"zones.{zone}.{pool}": 1}})


async def _once(key: str) -> bool:
    try:
        await col("xmas_claims").insert_one({"_id": key, "expire_at": datetime.now(timezone.utc) + timedelta(days=3)})
        return True
    except DuplicateKeyError:
        return False


async def settle_hunt(doc: dict, win: bool) -> dict:
    """Called by service_combat.pve_settle for a Frozen World fight (already claimed there, and claimed again here by the battle id)."""
    d = doc["dungeon"]
    uid, zone, kind, year = int(doc["user_id"]), d["zone"], d.get("kind", "frost"), int(d["yr"])
    out = {"xmas": {"zone": zone, "kind": kind, "win": bool(win)}, "win": bool(win), "xp": 0, "coins": 0, "drop": None, "levels": 0, "next": None, "dungeon_done": False}
    if not await _once(f"hunt:{doc['sid']}"):
        return out
    ev = await col("xmas_events").find_one({"_id": X.event_id(year)})
    live = bool(ev and ev.get("status") == "active" and now() < float(ev["end_ts"]))
    if not win:
        if live:
            await _refund(ev["_id"], zone, d.get("pool", "foes"))
        await col("characters").update_one({"user_id": uid}, {"$inc": {"losses": 1}})
        return out
    if not live:                                    # the day ended during the fight: nothing is counted
        out["xmas"]["closed"] = True
        return out
    st = await game_settings()
    from service_combat import _rewards
    ch = await get_char(uid)
    if not ch:
        return out
    await ensure_member(uid, ch, year, st)
    if not await bump_counter(f"xmh:{year}:{uid}", 1, int(st.get("xmas_hunt_cap", 300)), ttl_hours=72):
        out["xmas"]["capped"] = True              # enemy is gone and the world is cleaner, but this player is paid no more
        paid = False
    else:
        paid = True
    # the world: the zone is a little cleaner and one more enemy counts towards unlocking its Ice Seal
    drop = X.kill_corr_drop(float(ev["zones"][zone]["corr"]), st)
    await col("xmas_events").update_one({"_id": ev["_id"], "status": "active"}, {"$inc": {f"zones.{zone}.cleared": 1, f"zones.{zone}.corr": -drop}})
    await col("xmas_events").update_one({"_id": ev["_id"], f"zones.{zone}.corr": {"$lt": 0.0}}, {"$set": {f"zones.{zone}.corr": 0.0}})
    out["xmas"]["corr_drop"] = round(drop, 3)
    if not paid:
        return out
    xp, coins = _rewards(int(doc["lvl"]), float(doc["scale"]), st)
    k = float(st.get("xmas_reward_k", 0.5)) * (1.5 if kind != "frost" else 1.0)
    xp, coins = int(xp * k), int(coins * k)
    if xp > 0:
        _, lv, got = await add_xp(uid, xp, "xmas_hunt")
        out["xp"], out["levels"] = got, lv
    if coins > 0:
        await add_coins(uid, coins, "xmas_hunt")
        out["coins"] = coins
    zi = X.ZONE_IDS.index(zone)
    shards = X.KILL_SHARDS[kind] + zi * X.HUNT_BONUS_ZONE
    wp = X.KILL_WP[kind]
    inc = {"kills": 1, "wp": wp, "shards": shards, f"zone_kills.{zone}": 1}
    if kind == "elite":
        inc["elite"] = 1
    await _member_add(uid, year, inc, {"name": ch["name"]})
    out["xmas"].update(shards=shards, wp=wp)
    done = await _mission_progress(uid, year, "kill") + await _mission_progress(uid, year, "kill_zone", zone)
    if kind == "elite":
        done += await _mission_progress(uid, year, "elite")
    if kind == "hidden":
        paid_b = await _grant(uid, year, f"{year}:{uid}:h{doc['sid']}", X.HIDDEN_BONUS)
        out["xmas"]["bonus"] = paid_b
    out["xmas"]["missions"] = done
    return out


async def leave_hunt(uid: int, sid: str) -> bool:
    """Give up a Frozen World fight from its screen: the battle closes, the enemy goes back to its zone, nothing is lost or won."""
    doc = await col("battles").find_one({"sid": sid, "user_id": int(uid), "mode": "pve", "status": "active"})
    d = (doc or {}).get("dungeon") or {}
    if not doc or not d.get("xmas"):
        return False
    closed = await col("battles").find_one_and_update({"sid": sid, "status": "active"}, {"$set": {"status": "fled"}})
    if not closed or not await _once(f"hunt:{sid}"):
        return bool(closed)
    await _refund(X.event_id(int(d["yr"])), d["zone"], d.get("pool", "foes"))
    return True


# ---- Forgotten Gifts ------------------------------------------------------------------------------------------------------------------------
async def open_gift(uid: int, lang: str, zone: str, rng=random):
    """-> (status, info). status: ok | off | nochar | level | zone | empty | cool | cap | busy. info: the loot, or {'kind': 'hidden', 'doc': battle}."""
    if zone not in X.ZONES:
        return "zone", {}
    ev = await active_event()
    if not ev:
        return "off", {}
    st = await game_settings()
    ch = await get_char(uid)
    if not ch:
        return "nochar", {}
    if int(ch["level"]) < int(st.get("xmas_min_level", 5)):
        return "level", {}
    year = int(ev["year"])
    if int(ev["zones"][zone]["gifts"]) < 1:
        return "empty", {}
    m = await ensure_member(uid, ch, year, st)
    own_gear = int(m.get("gift_gear", 0)) > 0
    roll = X.roll_gift(rng, own_gear)
    if roll["kind"] == "gear" and await _owned(uid, roll["item"], ch):
        roll = {"kind": "rare", "item": X._wchoice(X.GIFT_RARE, rng)}
    if roll["kind"] == "hidden":
        from service_combat import active_pve, duel_busy
        if await active_pve(uid) or await duel_busy(uid):
            return "busy", {}
    wait = await try_cooldown(f"xmg:{year}:{uid}", int(st.get("xmas_gift_cd", 90)))
    if wait:
        return "cool", {"wait": wait}
    if not await bump_counter(f"xmgc:{year}:{uid}", 1, int(st.get("xmas_gift_player_cap", 15)), ttl_hours=72):
        return "cap", {}
    got = await col("xmas_events").find_one_and_update({"_id": ev["_id"], "status": "active", f"zones.{zone}.gifts": {"$gte": 1}},
                                                       {"$inc": {f"zones.{zone}.gifts": -1}}, return_document=ReturnDocument.AFTER)
    if not got:
        await col("counters").update_one({"key": f"xmgc:{year}:{uid}"}, {"$inc": {"n": -1}})
        return "empty", {}
    info = dict(roll)
    if roll["kind"] == "hidden":
        status, doc = await start_hunt(uid, lang, zone, kind="hidden", consume=False, rng=rng)
        if status != "ok":
            await _refund(ev["_id"], zone, "gifts")
            await col("counters").update_one({"key": f"xmgc:{year}:{uid}"}, {"$inc": {"n": -1}})
            return ("busy" if status == "busy" else "empty"), {}
        info["doc"] = doc
    else:
        reward = {"items": {roll["item"]: 1}} if roll.get("item") else {"shards": roll["shards"], "coins": X.GIFT_RESOURCE_COINS}
        info["paid"] = await _grant(uid, year, f"{year}:{uid}:g{uuid.uuid4().hex[:8]}", reward)
        if roll["kind"] == "gear":
            await _member_add(uid, year, {"gift_gear": 1})
    await _member_add(uid, year, {"gifts": 1, "wp": X.GIFT_WP}, {"name": ch["name"]})
    info["missions"] = await _mission_progress(uid, year, "gift")
    return "ok", info


# ---- the Silent King and the Ice Seals --------------------------------------------------------------------------------------------------------
async def _engine_hit(ch: dict, re_penalty: float, rng) -> tuple:
    """One blow of this player against the King or a seal, through the SAME combat engine as the world boss (build_player, E._deal): weapon,
    armour, artifacts, race and evolution all count. Chill takes a share of the player's Reiatsu first. -> (damage, crit)."""
    import engine as E
    from data_misc import DMG_MULT, PLAYER_VS_BOSS_DMG
    from service_combat import build_player
    player = await build_player(ch)
    if re_penalty > 0:
        player["stats"] = dict(player["stats"], reiatsu=player["stats"].get("reiatsu", 0) * (1.0 - re_penalty))
        player["re"] = int(player["re"] * (1.0 - re_penalty))
    boss = E.new_fighter("Silent King", 120, {"zanjutsu": 1, "kido": 1, "hakuda": 260, "hoho": 1, "reiatsu": 1}, 10 ** 9, 100,
                         {"attack": 1, "element": "ice", "skills": [], "weapon_type": "melee"}, armor=0)
    boss["foe"] = "world_boss"
    player["dmgx"] = DMG_MULT * PLAYER_VS_BOSS_DMG
    state = {"a": player, "b": boss, "turn": 1, "cur": "a", "first": "a", "done": False, "winner": None}
    ev = []
    if ch.get("boss_style") == "kido" and E.ready_hado(player):
        ev = E._do_action(state, "kd", rng)
    else:
        E._deal(state, "a", 1.0, rng, ev, "atk")
    return (sum(e.get("n", 0) for e in ev if e["k"] == "hit"), any(e.get("c") for e in ev if e["k"] == "hit"))


def _hit_damage(raw: int, st: dict, ev: dict, gear: dict, t: float) -> int:
    b = ev["boss"]
    live = live_warm(ev, t)
    return max(1, int(raw * float(st.get("xmas_dmg_k", 6.0)) * X.warm_mult(live, float(st.get("xmas_warm_per", 0.02)), int(st.get("xmas_warm_max", 8)))
                      * X.corr_resist(float(ev.get("corruption", 0.0)), float(st.get("xmas_corr_resist", 0.2))) * (1.0 + float(gear.get("boss_dmg", 0.0)))))


async def _gate(uid: int, role_key: str, cd_key: str):
    """Common checks for King and seal actions. -> (error, ev, ch, st, member)."""
    ev = await active_event()
    if not ev:
        return "off", None, None, None, None
    st = await game_settings()
    ch = await get_char(uid)
    if not ch:
        return "nochar", None, None, None, None
    if int(ch["level"]) < int(st.get("xmas_min_level", 5)):
        return "level", None, None, None, None
    m = await ensure_member(uid, ch, int(ev["year"]), st)
    return None, ev, ch, st, m


async def boss_strike(uid: int, rng=random):
    """Damage role. -> (status, info). status: ok | off | nochar | level | cool | dead | sealed | miss | busy.
    info (ok): dmg (what really landed), raw, crit, gated, phase, attack {name, warded, chill}, killed, chill."""
    err, ev, ch, st, m = await _gate(uid, "dmg", "xmh")
    if err:
        return err, {}
    year, t = int(ev["year"]), now()
    b = ev["boss"]
    if b.get("dead"):
        return "dead", {}
    if X.boss_gain(b["hp"], b["max"], b["sd"], 1) <= 0:
        return "sealed", {"sd": int(b["sd"]), "gate": X.gate_hp(b["max"], b["sd"])}
    wait = await try_cooldown(f"xmh:{year}:{uid}", int(st.get("xmas_hit_cd", 20)))
    if wait:
        return "cool", {"wait": wait}
    gear = X.boss_effects(ch)
    chill = X.chill_now(int(m.get("chill", 0)), float(m.get("chill_at", t)), t, float(st.get("xmas_chill_decay_min", 5.0)))
    raw, crit = await _engine_hit(ch, X.reiatsu_penalty(chill, float(st.get("xmas_chill_re", 0.06)), gear), rng)
    if raw <= 0:
        return "miss", {}
    dmg = _hit_damage(raw, st, ev, gear, t)
    after, gain = None, 0
    for _ in range(6):
        cur = await col("xmas_events").find_one({"_id": ev["_id"], "status": "active"})
        if not cur:
            return "off", {}
        cb = cur["boss"]
        if cb.get("dead"):
            return "dead", {}
        gain = X.boss_gain(cb["hp"], cb["max"], cb["sd"], dmg)
        if gain <= 0:
            return "sealed", {"sd": int(cb["sd"]), "gate": X.gate_hp(cb["max"], cb["sd"])}
        after = await col("xmas_events").find_one_and_update(
            {"_id": ev["_id"], "status": "active", "boss.sd": cb["sd"], "boss.dead": {"$ne": True}, "boss.hp": {"$gte": X.gate_hp(cb["max"], cb["sd"]) + gain}},
            {"$inc": {"boss.hp": -gain}}, return_document=ReturnDocument.AFTER)
        if after:
            break
    if not after:
        return "busy", {}
    wp = X.wp_for_damage(gain, int(after["boss"]["max"]), X.BOSS_WP_POOL)
    killed = False
    if int(after["boss"]["hp"]) <= 0:
        k = await col("xmas_events").find_one_and_update({"_id": ev["_id"], "boss.dead": {"$ne": True}, "boss.hp": {"$lte": 0}},
                                                         {"$set": {"boss.dead": True, "boss.dead_at": t, "boss.killer": uid}}, return_document=ReturnDocument.AFTER)
        killed = bool(k)
    inc = {"dmg": gain, "wp": wp, "bwp": wp}
    if killed:
        inc.update(last_hit=1, wp=wp + 200, bwp=wp + 200)
    attack = None
    new_phase = X.phase_of(int(after["boss"]["hp"]), int(after["boss"]["max"]))
    sets = {"name": ch["name"]}
    if not killed:
        aname, p, give = X.FROST_ATTACKS[new_phase]
        if rng.random() < p:
            if rng.random() < float(gear.get("ward", 0.0)):
                attack = {"name": aname, "warded": True, "chill": chill}
            else:
                chill = X.chill_after_attack(chill, give, int(st.get("xmas_chill_max", 10)), gear)
                attack = {"name": aname, "warded": False, "chill": chill}
                sets.update(chill=chill, chill_at=t)
            await col("xmas_events").update_one({"_id": ev["_id"]}, {"$set": {"boss.last_attack": {"name": aname, "by": ch["name"], "at": t, "warded": attack["warded"]}}})
    await _member_add(uid, year, inc, sets)
    missions = await _mission_progress(uid, year, "strike")
    return "ok", {"dmg": gain, "raw": dmg, "crit": crit, "gated": gain < dmg, "phase": new_phase, "attack": attack, "killed": killed, "chill": chill,
                  "wp": inc["wp"], "missions": missions, "hp": int(after["boss"]["hp"]), "max": int(after["boss"]["max"]), "sd": int(after["boss"]["sd"])}


async def boss_support(uid: int, rng=random):
    """Support role: thaw yourself and up to 3 chilled allies, and lift EVERYONE's damage for a while. -> (status, info)."""
    err, ev, ch, st, m = await _gate(uid, "sup", "xmw")
    if err:
        return err, {}
    year, t = int(ev["year"]), now()
    if ev["boss"].get("dead"):
        return "dead", {}
    wait = await try_cooldown(f"xmw:{year}:{uid}", int(st.get("xmas_support_cd", 45)))
    if wait:
        return "cool", {"wait": wait}
    decay = float(st.get("xmas_chill_decay_min", 5.0))
    mine = X.chill_now(int(m.get("chill", 0)), float(m.get("chill_at", t)), t, decay)
    thawed = mine
    if mine:
        await col("xmas_members").update_one({"_id": m["_id"]}, {"$set": {"chill": 0, "chill_at": t}})
    allies = 0
    async for a in col("xmas_members").find({"year": year, "chill": {"$gt": 0}, "uid": {"$ne": uid}}).limit(12):
        c = X.chill_now(int(a["chill"]), float(a.get("chill_at", t)), t, decay)
        if c <= 0 or allies >= 3:
            continue
        cut = min(2, c)
        await col("xmas_members").update_one({"_id": a["_id"]}, {"$set": {"chill": c - cut, "chill_at": t}})
        thawed += cut
        allies += 1
    until = t + int(st.get("xmas_warm_minutes", 10)) * 60
    await col("xmas_events").update_one({"_id": ev["_id"], "status": "active"}, {"$set": {f"boss.warm.{uid}": until}})
    wp = X.SUPPORT_WP + min(30, 4 * thawed)
    await _member_add(uid, year, {"sup": 1, "wp": wp, "bwp": wp}, {"name": ch["name"], "chill": 0, "chill_at": t})
    fresh = await col("xmas_events").find_one({"_id": ev["_id"]})
    missions = await _mission_progress(uid, year, "support")
    return "ok", {"thawed": thawed, "allies": allies, "live": live_warm(fresh, t), "wp": wp, "pct": round(100 * float(st.get("xmas_warm_per", 0.02)) * min(live_warm(fresh, t), int(st.get("xmas_warm_max", 8)))),
                  "missions": missions}


async def seal_strike(uid: int, zone: str, rng=random):
    """Hit the Ice Seal of `zone`. -> (status, info). status: ok | off | nochar | level | noseal | down | locked | cool | miss."""
    err, ev, ch, st, m = await _gate(uid, "seal", "xmh")
    if err:
        return err, {}
    z = (ev.get("zones") or {}).get(zone)
    if not z or not z.get("seal_max"):
        return "noseal", {}
    if z.get("seal_down"):
        return "down", {}
    unlock = int(st.get("xmas_seal_unlock", 25))
    if int(z["cleared"]) < unlock:
        return "locked", {"cleared": int(z["cleared"]), "need": unlock}
    year, t = int(ev["year"]), now()
    wait = await try_cooldown(f"xmh:{year}:{uid}", int(st.get("xmas_hit_cd", 20)))
    if wait:
        return "cool", {"wait": wait}
    gear = X.boss_effects(ch)
    chill = X.chill_now(int(m.get("chill", 0)), float(m.get("chill_at", t)), t, float(st.get("xmas_chill_decay_min", 5.0)))
    raw, crit = await _engine_hit(ch, X.reiatsu_penalty(chill, float(st.get("xmas_chill_re", 0.06)), gear), rng)
    if raw <= 0:
        return "miss", {}
    dmg = _hit_damage(raw, st, ev, {"boss_dmg": gear.get("boss_dmg", 0.0)}, t)
    eff = min(dmg, max(1, int(z["seal_hp"])))
    after = await col("xmas_events").find_one_and_update({"_id": ev["_id"], "status": "active", f"zones.{zone}.seal_hp": {"$gt": 0}},
                                                         {"$inc": {f"zones.{zone}.seal_hp": -eff}}, return_document=ReturnDocument.AFTER)
    if not after:
        return "down", {}
    wp = X.wp_for_damage(eff, int(z["seal_max"]), X.SEAL_WP_POOL)
    broke = False
    if int(after["zones"][zone]["seal_hp"]) <= 0:
        c = await col("xmas_events").find_one_and_update({"_id": ev["_id"], f"zones.{zone}.seal_down": {"$ne": True}},
                                                         {"$set": {f"zones.{zone}.seal_down": True, f"zones.{zone}.seal_by": uid, f"zones.{zone}.seal_hp": 0},
                                                          "$inc": {"boss.sd": 1, f"zones.{zone}.corr": -10.0}}, return_document=ReturnDocument.AFTER)
        if c:
            broke = True
            wp += X.SEAL_BREAK_WP
            await col("xmas_events").update_one({"_id": ev["_id"], f"zones.{zone}.corr": {"$lt": 0.0}}, {"$set": {f"zones.{zone}.corr": 0.0}})
    inc = {"seal_dmg": eff, "wp": wp, "bwp": wp}
    if broke:
        inc["seals"] = 1
    await _member_add(uid, year, inc, {"name": ch["name"]})
    missions = await _mission_progress(uid, year, "seal")
    return "ok", {"dmg": eff, "crit": crit, "broke": broke, "wp": wp, "hp": max(0, int(after["zones"][zone]["seal_hp"])), "max": int(z["seal_max"]), "missions": missions}


# ---- rewards the player claims during the event ------------------------------------------------------------------------------------------------
async def claim_milestone(uid: int, thr: int):
    """-> (status, paid). status: ok | off | nochar | none (unknown tier) | low | done."""
    ev = await active_event()
    if not ev:
        return "off", {}
    ch = await get_char(uid)
    if not ch:
        return "nochar", {}
    reward = dict(X.MILESTONES).get(int(thr))
    if reward is None:
        return "none", {}
    year = int(ev["year"])
    m = await ensure_member(uid, ch, year)
    if int(m.get("wp", 0)) < int(thr):
        return "low", {}
    if f"ms{thr}" in (m.get("claimed") or []):
        return "done", {}
    paid = await _grant(uid, year, f"{year}:{uid}:ms{thr}", reward, int(ch["level"]))
    await col("xmas_members").update_one({"_id": m["_id"]}, {"$addToSet": {"claimed": f"ms{thr}"}})
    return "ok", paid


async def claim_mission(uid: int, i: str):
    """i is a mission index, or 'bonus' for the all-three bonus. -> (status, paid)."""
    ev = await active_event()
    if not ev:
        return "off", {}
    ch = await get_char(uid)
    if not ch:
        return "nochar", {}
    year = int(ev["year"])
    m = await ensure_member(uid, ch, year)
    if i == "bonus":
        if int(m.get("missions_done", 0)) < X.MISSION_COUNT:
            return "low", {}
        key, reward = "mbonus", X.MISSION_BONUS
    else:
        mi = (m.get("missions") or {}).get(str(i))
        if not mi:
            return "none", {}
        if not mi.get("done"):
            return "low", {}
        key, reward = f"m{i}", X.MISSIONS[mi["kind"]][1]
    if key in (m.get("claimed") or []):
        return "done", {}
    paid = await _grant(uid, year, f"{year}:{uid}:{key}", reward, int(ch["level"]))
    await col("xmas_members").update_one({"_id": m["_id"]}, {"$addToSet": {"claimed": key}})
    if i != "bonus":
        await col("xmas_members").update_one({"_id": m["_id"]}, {"$set": {f"missions.{i}.claimed": True}})
    return "ok", paid


async def shop_buy(uid: int, item_id: str):
    """Spend Frost Shards. -> (status, left). status: ok | off | nochar | item | poor | limit | owned | fail."""
    ev = await active_event()
    if not ev:
        return "off", 0
    ch = await get_char(uid)
    if not ch:
        return "nochar", 0
    row = next(((p, lim) for iid, p, lim in X.SHOP if iid == item_id), None)
    if not row:
        return "item", 0
    price, lim = row
    year = int(ev["year"])
    m = await ensure_member(uid, ch, year)
    if item_id in X.XM_ITEM_IDS and await _owned(uid, item_id, ch):
        return "owned", int(m.get("shards", 0))
    key = f"xms:{year}:{uid}:{item_id}"
    if not await bump_counter(key, 1, lim, ttl_hours=72):
        return "limit", int(m.get("shards", 0))
    spent = await col("xmas_members").update_one({"_id": m["_id"], "shards": {"$gte": price}}, {"$inc": {"shards": -price}})
    if not getattr(spent, "modified_count", 0):
        await col("counters").update_one({"key": key}, {"$inc": {"n": -1}})
        return "poor", int(m.get("shards", 0))
    paid = await _grant(uid, year, f"{year}:{uid}:shop{uuid.uuid4().hex[:8]}", {"items": {item_id: 1}}, int(ch["level"]))
    if not paid["items"]:
        await col("xmas_members").update_one({"_id": m["_id"]}, {"$inc": {"shards": price}})
        await col("counters").update_one({"key": key}, {"$inc": {"n": -1}})
        return "fail", int(m.get("shards", 0))
    fresh = await col("xmas_members").find_one({"_id": m["_id"]})
    return "ok", int((fresh or {}).get("shards", 0))


# ---- views for the screens ------------------------------------------------------------------------------------------------------------------------
async def overview(uid: int) -> dict:
    """Everything the main screen shows, in one read set."""
    pi = phase_info()
    ev = await get_event(pi["year"])
    out = {"pi": pi, "ev": ev, "member": None, "rank": None, "ready": 0, "players": int((ev or {}).get("players", 0))}
    if ev and ev.get("status") in ("active", "finalizing", "ended"):
        m = await col("xmas_members").find_one({"_id": X.member_id(pi["year"], uid)})
        out["member"] = m
        if m:
            out["rank"] = await col("xmas_members").count_documents({"year": pi["year"], "wp": {"$gt": int(m.get("wp", 0))}}) + 1
            out["ready"] = ready_count(m)
    return out


def ready_count(m: dict) -> int:
    claimed = m.get("claimed") or []
    n = sum(1 for thr, _ in X.MILESTONES if int(m.get("wp", 0)) >= thr and f"ms{thr}" not in claimed)
    n += sum(1 for i, mi in (m.get("missions") or {}).items() if mi.get("done") and f"m{i}" not in claimed)
    if int(m.get("missions_done", 0)) >= X.MISSION_COUNT and "mbonus" not in claimed:
        n += 1
    return n


async def leaderboard(year: int, limit: int = 10) -> list:
    return [m async for m in col("xmas_members").find({"year": year, "wp": {"$gt": 0}}).sort("wp", -1).limit(limit)]


async def history(limit: int = 3) -> list:
    return [h async for h in col("xmas_history").find({}).sort("year", -1).limit(limit)]


async def my_reward_rows(uid: int, year: int) -> list:
    return [r async for r in col("xmas_rewards").find({"year": year, "uid": uid})]
