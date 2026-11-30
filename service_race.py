"""Soul Rush (مسابقه‌ی روح): the automatic race event.

Everything runs by itself:
  * the scheduler tick starts a race when the gap since the last one is over (race_state.next_at),
  * every player action that scores (service_worldstate._on_action -> race_progress) adds points atomically,
  * the first player to reach the target WINS and the race is settled on that very action (no waiting for a timer),
  * a race that runs out of time is settled by the tick: the leaders still win if they did enough (half prizes),
  * finished / started races are announced once (the `announced` flags are claimed atomically by the tick).

Rules and numbers live in data_race.py; every number that an admin may want to tune is a game setting (race_*)."""
import logging
import random
import time
import uuid
from datetime import datetime, timedelta, timezone

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from data_race import KIND_LIST, PODIUM, RACE_KINDS, part_ok, pick_kind, prize_for, race_points, race_target, ranking
from database import col, game_settings
from service_player import add_coins, add_xp, get_char, xp_to_next
from service_worldcore import is_new_account

log = logging.getLogger("senka.race")
STATE_ID = "main"
MAX_PAID = 300  # at most this many players are paid / listed per race
_cache = {"at": 0.0, "doc": None}


def _bust():
    _cache["at"] = 0.0


async def active_race(force: bool = False):
    """The running race (cached 5 s: every scoring action asks for it)."""
    now = time.monotonic()
    if not force and now - _cache["at"] < 5:
        return _cache["doc"]
    doc = await col("race_events").find_one({"status": "active"})
    _cache.update(at=now, doc=doc)
    return doc


async def _state(st: dict):
    now = int(time.time())
    try:
        await col("race_state").update_one({"_id": STATE_ID}, {"$setOnInsert": {"active_id": None, "last_kind": None,
                                                                                   "next_at": now + int(st.get("race_first_gap_minutes", 20)) * 60}}, upsert=True)
    except DuplicateKeyError:
        pass
    return await col("race_state").find_one({"_id": STATE_ID}) or {}


# ---- start ------------------------------------------------------------------------------------------------------
async def race_start(kind: str = None, forced: bool = False):
    """Open a race (atomic: only one can be open). Returns the new document or None."""
    st = await game_settings()
    state = await _state(st)
    now = int(time.time())
    if kind is not None and kind not in RACE_KINDS:
        return None
    rid = uuid.uuid4().hex[:10]
    q = {"_id": STATE_ID, "active_id": None}
    if not forced:
        q["next_at"] = {"$lte": now}
    claim = await col("race_state").update_one(q, {"$set": {"active_id": rid, "claim_at": now}})
    if not claim.modified_count:
        return None
    kind = kind or pick_kind(state.get("last_kind"), random)
    doc = {"_id": rid, "kind": kind, "status": "active", "start_at": now, "end_at": now + int(st.get("race_duration_minutes", 90)) * 60,
           "target": race_target(kind, st), "prog": {}, "nm": {}, "start_announced": False, "announced": False}
    try:
        await col("race_events").insert_one(doc)
    except Exception:
        log.exception("could not open race %s", rid)
        await col("race_state").update_one({"_id": STATE_ID, "active_id": rid}, {"$set": {"active_id": None}})
        return None
    _bust()
    return doc


# ---- scoring ------------------------------------------------------------------------------------------------------
async def race_progress(uid: int, action: str, ch: dict = None, st: dict = None):
    """Called for every player action. Adds points to the open race; the player who reaches the target ends it right here.
    Returns the settlement summary when THIS call won the race, else None. Never raises into the caller's flow."""
    race = await active_race()
    if not race:
        return None
    pts = race_points(race["kind"], action)
    if pts <= 0 or time.time() >= race["end_at"]:
        return None
    st = st or await game_settings()
    ch = ch or await get_char(uid)
    if not ch or int(ch.get("level", 1)) < int(st.get("race_min_level", 5)) or is_new_account(ch, st):
        return None
    doc = await col("race_events").find_one_and_update({"_id": race["_id"], "status": "active"},
                                                       {"$inc": {f"prog.{uid}": pts}, "$set": {f"nm.{uid}": ch["name"]}},
                                                       return_document=ReturnDocument.AFTER)
    if not doc:
        _bust()
        return None
    if int((doc.get("prog") or {}).get(str(uid), 0)) >= int(doc["target"]):
        return await race_settle(doc["_id"], winner=uid)
    return None


# ---- settlement ----------------------------------------------------------------------------------------------------
async def race_settle(rid: str, winner=None, pay: bool = True):
    """Close the race exactly once and pay it. winner=None means the time ran out. Returns {"doc", "rows"} or None."""
    now = int(time.time())
    doc = await col("race_events").find_one_and_update({"_id": rid, "status": "active"},
                                                       {"$set": {"status": "settling", "winner": winner, "settle_at": now}},
                                                       return_document=ReturnDocument.AFTER)
    if not doc:
        return None
    _bust()
    st = await game_settings()
    reached = winner is not None
    target = int(doc["target"])
    rows = []
    if pay:
        for rank, (uid, pts) in enumerate(ranking(doc.get("prog"), winner)[:MAX_PAID]):
            try:
                row = await _pay_one(doc, st, rank, uid, pts, target, reached)
            except Exception:
                log.exception("race payout failed for %s", uid)
                row = None
            if row:
                rows.append(row)
    win_row = next((r for r in rows if r["rank"] == 0 and r.get("podium")), None)
    upd = {"status": "done", "ended_at": now, "reason": "win" if reached else "timeout", "rows": rows, "announced": False,
           "winner_name": (win_row or {}).get("name"), "expire_at": datetime.now(timezone.utc) + timedelta(days=30)}
    await col("race_events").update_one({"_id": rid}, {"$set": upd})
    await col("race_state").update_one({"_id": STATE_ID, "active_id": rid},
                                       {"$set": {"active_id": None, "last_kind": doc["kind"], "next_at": now + int(st.get("race_gap_minutes", 240)) * 60}})
    _bust()
    doc.update(upd)
    return {"doc": doc, "rows": rows}


async def _pay_one(doc: dict, st: dict, rank: int, uid: int, pts: int, target: int, reached: bool):
    ch = await get_char(uid)
    if not ch:
        return None
    lvl = int(ch.get("level", 1))
    xp, coins, pod = prize_for(rank, lvl, xp_to_next(lvl), reached, part_ok(pts, target, st))
    if xp <= 0 and coins <= 0:
        return None
    await add_xp(uid, xp, "race", apply_rate=False, ch=ch)
    await add_coins(uid, coins, "race")
    row = {"uid": uid, "name": (doc.get("nm") or {}).get(str(uid)) or ch["name"], "rank": rank, "pts": pts, "xp": xp, "coins": coins,
           "podium": bool(pod), "item": None, "skin": None, "core": False}
    if pod:
        try:
            from service_economy import inv_add, roll_drop
            iid = await roll_drop(uid, source_mult=2.0, floor_idx=int(pod["item_floor"]))
            if iid and await inv_add(uid, iid, 1):
                row["item"] = iid
        except Exception:
            log.exception("race item failed for %s", uid)
        try:
            if pod.get("skin") and random.random() < pod["skin"][1] * (1.0 if reached else 0.5):
                from service_skins import grant_skin, pick_skin
                sid = pick_skin(pod["skin"][0], ch.get("skins_owned"))
                if sid and (await grant_skin(uid, sid, "race"))[0] in ("new", "dup"):
                    row["skin"] = sid
        except Exception:
            log.exception("race skin failed for %s", uid)
        try:
            from service_cores import on_event_end
            row["core"] = bool(await on_event_end(uid, rank, reached, "race"))
        except Exception:
            log.exception("race core failed for %s", uid)
    try:
        from service_worldcore import season_add
        await season_add(uid, 40 if (pod and reached) else 15, ch["name"])
    except Exception:
        pass
    return row


# ---- admin ---------------------------------------------------------------------------------------------------------
async def race_admin_end(cancel: bool = False):
    """Close the open race now. cancel=True pays nothing. Otherwise it is settled like a timeout."""
    race = await active_race(force=True)
    if not race:
        return None
    return await race_settle(race["_id"], winner=None, pay=not cancel)


# ---- scheduler tick -------------------------------------------------------------------------------------------------
async def tick() -> dict:
    """One pass: settle an expired race, open a due one, hand out the races that still have to be announced."""
    out = {"started": None, "ended": []}
    st = await game_settings()
    now = int(time.time())
    try:
        race = await active_race(force=True)
        if race and now >= int(race["end_at"]):
            await race_settle(race["_id"], winner=None)
        elif not race:
            state = await col("race_state").find_one({"_id": STATE_ID}) or {}
            aid = state.get("active_id")
            if aid and now - int(state.get("claim_at", 0)) > 120 and not await col("race_events").find_one({"_id": aid, "status": {"$in": ["active", "settling"]}}, {"_id": 1}):
                # a stuck pointer (crash between claim and insert, or a deleted race) must not block every future race
                await col("race_state").update_one({"_id": STATE_ID, "active_id": aid}, {"$set": {"active_id": None, "next_at": now + 300}})
                log.warning("freed a stuck race slot (%s)", aid)
            elif not aid and st.get("race_on", True):
                await race_start()
        # a settlement that crashed half way is closed after 10 minutes (never paid twice: it is detached only)
        stale = await col("race_events").find_one_and_update({"status": "settling", "settle_at": {"$lte": now - 600}},
                                                             {"$set": {"status": "done", "ended_at": now, "reason": "recovered", "rows": [], "announced": True}})
        if stale:
            await col("race_state").update_one({"_id": STATE_ID, "active_id": stale["_id"]},
                                               {"$set": {"active_id": None, "next_at": now + int(st.get("race_gap_minutes", 240)) * 60}})
            _bust()
    except Exception:
        log.exception("race tick (state) failed")
    try:
        out["started"] = await col("race_events").find_one_and_update({"status": "active", "start_announced": {"$ne": True}},
                                                                      {"$set": {"start_announced": True}}, return_document=ReturnDocument.AFTER)
        for _ in range(3):
            d = await col("race_events").find_one_and_update({"status": "done", "announced": {"$ne": True}}, {"$set": {"announced": True}},
                                                             return_document=ReturnDocument.AFTER)
            if not d:
                break
            out["ended"].append(d)
    except Exception:
        log.exception("race tick (announce) failed")
    return out


# ---- reading for the panel -------------------------------------------------------------------------------------------
async def race_view(uid: int) -> dict:
    """Everything the panel needs in one go."""
    race = await active_race(force=True)
    st = await game_settings()
    state = await col("race_state").find_one({"_id": STATE_ID}) or {}
    hist = []
    async for d in col("race_events").find({"status": "done", "reason": {"$in": ["win", "timeout"]}}).sort("ended_at", -1).limit(3):
        hist.append(d)
    view = {"race": race, "next_at": int(state.get("next_at", 0)), "hist": hist, "on": bool(st.get("race_on", True)), "min_level": int(st.get("race_min_level", 5))}
    if race:
        prog = {int(k): int(v) for k, v in (race.get("prog") or {}).items()}
        view.update(mine=prog.get(uid, 0), top=ranking(race.get("prog"))[:5], players=len(prog))
    return view


def race_line_text(race: dict, lang: str, now: float = None) -> str:
    """One short line for the home / world panel ('' when no race runs)."""
    if not race:
        return ""
    k = RACE_KINDS.get(race["kind"])
    if not k:
        return ""
    now = time.time() if now is None else now
    m = max(0, int(race["end_at"] - now)) // 60 + 1
    best = max([int(v) for v in (race.get("prog") or {}).values()] or [0])
    if lang == "fa":
        return f"🏁 مسابقه‌ی روح: {k['icon']} {k['fa']} — جلوترین {best}/{race['target']} · {m} دقیقه مانده (بزن: مسابقه)"
    return f"🏁 Soul Rush: {k['icon']} {k['en']} — leader {best}/{race['target']} · {m} min left (type: race)"
