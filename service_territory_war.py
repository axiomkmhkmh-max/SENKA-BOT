"""Guild territory sieges layered over the existing weekly territory score system."""
import logging
import time
import uuid

from database import bump_counter, col, game_settings
from data_world import day_id
from data_races import LOCATIONS
from service_worldcore import chronicle

log = logging.getLogger("senka.territory_war")

SIEGE_SECONDS = 3 * 3600
SIEGE_ACTION_POINTS = {"explore": 1, "pve_win": 2, "elite_win": 4, "dungeon_clear": 6, "boss_hit": 3}


async def active_siege(loc: str):
    now = int(time.time())
    return await col("territory_sieges").find_one({"loc": loc, "status": "active", "end_at": {"$gt": now}})


async def start_siege(uid: int, loc: str):
    ch = await col("characters").find_one({"user_id": int(uid)})
    if not ch or loc not in LOCATIONS:
        return "character", None
    gid = ch.get("guild_id")
    if not gid:
        return "guild", None
    if ch.get("guild_role") not in ("leader", "officer"):
        return "role", None
    guild = await col("guilds").find_one({"_id": gid})
    if not guild:
        return "guild", None
    st = await game_settings()
    if not st.get("terr_enabled", True):
        return "disabled", None
    if int(ch.get("level", 1)) < int(st.get("terr_min_level", 1)):
        return "level", None
    if time.time() - int(ch.get("created_at") or 0) < int(st.get("terr_min_age_hours", 0)) * 3600:
        return "young", None
    expired = await col("territory_sieges").find_one({"loc": loc, "status": "active", "end_at": {"$lte": int(time.time())}})
    if expired:
        await settle_expired(limit=1, loc=loc)
        if await col("territory_sieges").find_one({"loc": loc, "status": "active", "end_at": {"$lte": int(time.time())}}):
            return "busy", None
    owner = await col("territories").find_one({"_id": loc})
    defender = (owner or {}).get("owner")
    if not defender:
        return "unclaimed", None
    if defender == gid:
        return "own", None
    if int(guild.get("members", 0)) < int(st.get("terr_min_members", 3)):
        return "small", None
    current = await active_siege(loc)
    if current:
        return "active", current
    now = int(time.time())
    sid = uuid.uuid4().hex
    doc = {"_id": sid, "loc": loc, "attacker": gid, "defender": defender,
           "attacker_name_fa": guild.get("name_fa", "?"), "attacker_name_en": guild.get("name_en", "?"),
           "defender_name_fa": owner.get("owner_fa", "?"), "defender_name_en": owner.get("owner_en", "?"),
           "score": {"attack": 0, "defend": 0}, "members": [], "status": "active",
           "start_at": now, "end_at": now + SIEGE_SECONDS}
    lock_end = now + SIEGE_SECONDS
    try:
        await col("territory_siege_locks").update_one(
            {"_id": loc, "$or": [{"end_at": {"$lte": now}}, {"end_at": {"$exists": False}}]},
            {"$set": {"siege_id": sid, "end_at": lock_end}}, upsert=True)
    except Exception:
        current = await active_siege(loc)
        return ("active", current) if current else ("busy", None)
    try:
        await col("territory_sieges").insert_one(doc)
    except Exception:
        await col("territory_siege_locks").update_one(
            {"_id": loc, "siege_id": sid}, {"$set": {"siege_id": None, "end_at": 0}})
        current = await active_siege(loc)
        return ("active", current) if current else ("busy", None)
    return "ok", doc


async def contribute(ch: dict, loc: str, action: str, st: dict):
    pts = SIEGE_ACTION_POINTS.get(action, 0)
    if not st.get("terr_enabled", True) or not pts or not ch or not ch.get("guild_id"):
        return 0
    siege = await active_siege(loc)
    if not siege:
        return 0
    gid = ch["guild_id"]
    side = "attack" if gid == siege["attacker"] else "defend" if gid == siege["defender"] else None
    if not side or int(ch.get("level", 1)) < int(st.get("terr_min_level", 1)):
        return 0
    from service_worldcore import is_new_account
    if is_new_account(ch, st) or time.time() - int(ch.get("created_at") or 0) < int(st.get("terr_min_age_hours", 0)) * 3600:
        return 0
    if not await bump_counter(f"terr_siege:{siege['_id']}:{ch['user_id']}:{day_id()}", pts, 40):
        return 0
    await col("territory_sieges").update_one(
        {"_id": siege["_id"], "status": "active", "end_at": {"$gt": int(time.time())}},
        {"$inc": {f"score.{side}": pts}, "$addToSet": {"members": int(ch["user_id"])}})
    return pts


def siege_winner(score: dict) -> str:
    attack = int((score or {}).get("attack", 0))
    defend = int((score or {}).get("defend", 0))
    return "attack" if attack > defend else "defend" if defend > attack else "draw"


async def settle_expired(limit: int = 30, loc: str = None):
    now = int(time.time())
    query = {"status": "active", "end_at": {"$lte": now}}
    if loc:
        query["loc"] = loc
    docs = await col("territory_sieges").find(query).limit(limit).to_list(limit)
    results = []
    for doc in docs:
        claimed = await col("territory_sieges").find_one_and_update(
            {"_id": doc["_id"], "status": "active"},
            {"$set": {"status": "settling", "settle_at": now}})
        if not claimed:
            continue
        scores = claimed.get("score") or {}
        attack, defend = int(scores.get("attack", 0)), int(scores.get("defend", 0))
        winner = siege_winner(scores)
        new_owner = claimed["attacker"] if winner == "attack" else claimed["defender"]
        if winner == "attack":
            g = await col("guilds").find_one({"_id": new_owner})
            if not g:
                winner, new_owner = "defend", claimed["defender"]
            else:
                try:
                    await col("territories").update_one(
                        {"_id": claimed["loc"]},
                        {"$set": {"owner": new_owner, "owner_fa": g.get("name_fa", "?"),
                                  "owner_en": g.get("name_en", "?"), "since": now,
                                  "week": __import__("data_world").week_id()}}, upsert=True)
                except Exception:
                    log.exception("territory siege ownership transfer failed: %s", claimed["_id"])
                    await col("territory_sieges").update_one(
                        {"_id": claimed["_id"], "status": "settling"}, {"$set": {"status": "active"}})
                    continue
                try:
                    await chronicle("terr_take", guild_fa=g.get("name_fa", "?"), guild_en=g.get("name_en", "?"),
                                    loc_fa=LOCATIONS[claimed["loc"]]["fa"], loc_en=LOCATIONS[claimed["loc"]]["en"])
                except Exception:
                    log.exception("territory siege chronicle write failed: %s", claimed["_id"])
        await col("territory_sieges").update_one(
            {"_id": claimed["_id"], "status": "settling"},
            {"$set": {"status": "done", "winner": winner, "ended_at": now,
                      "new_owner": new_owner, "score": {"attack": attack, "defend": defend}}})
        await col("territory_siege_locks").update_one(
            {"_id": claimed["loc"], "siege_id": claimed["_id"]},
            {"$set": {"siege_id": None, "end_at": 0}})
        results.append({"loc": claimed["loc"], "winner": winner, "attacker": claimed["attacker"],
                        "defender": claimed["defender"], "score": {"attack": attack, "defend": defend}})
    return results
