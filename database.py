"""MongoDB access, indexes, atomic cooldowns/leases and live game settings."""
import logging
import time
from datetime import datetime, timedelta, timezone

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING, UpdateOne
from pymongo.errors import DuplicateKeyError

from config import GAME_DEFAULTS, settings

log = logging.getLogger("senka.db")
_client = None
_db = None
_cache = {"at": 0.0, "data": dict(GAME_DEFAULTS)}


def col(name):
    if _db is None:
        raise RuntimeError("Database is not connected")
    return _db[name]


async def connect_db():
    global _client, _db
    # warm pool: every click makes several queries, so reconnect handshakes must not sit on the hot path
    _client = AsyncIOMotorClient(settings.mongodb_uri, serverSelectionTimeoutMS=15000, maxPoolSize=100, minPoolSize=10,
                                 maxIdleTimeMS=300000, connectTimeoutMS=8000)
    await _client.admin.command("ping")
    _db = _client[settings.database_name]
    await ensure_indexes()
    log.info("MongoDB connected")


async def close_db():
    if _client is not None:
        _client.close()


async def ping() -> bool:
    try:
        await _client.admin.command("ping")
        return True
    except Exception:
        return False


async def ensure_indexes():
    U = {"unique": True}
    specs = {
        "users": [([("telegram_id", ASCENDING)], U), ([("last_seen", DESCENDING)], {}),
                  ([("banned", ASCENDING)], {}), ([("created_at", DESCENDING)], {})],
        "characters": [([("user_id", ASCENDING)], U), ([("name_key", ASCENDING)], U), ([("coins", DESCENDING)], {}),
                       ([("br_season", ASCENDING), ("br", DESCENDING)], {}), ([("location", ASCENDING), ("seen_at", DESCENDING)], {}),
                       ([("level", DESCENDING), ("xp", DESCENDING)], {}),
                       ([("rating", DESCENDING)], {}), ([("guild_id", ASCENDING)], {}),
                       ([("tower.wk", ASCENDING), ("tower.wk_best", DESCENDING)], {})],
        "inventories": [([("user_id", ASCENDING)], U)],
        "gq_boards": [([("key", ASCENDING)], U), ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],  # daily quest boards
        "registration": [([("user_id", ASCENDING)], U)],
        "inputs": [([("user_id", ASCENDING)], {})],
        "admin_pending": [],
        "pending_xfers": [([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "cooldowns": [([("key", ASCENDING)], U), ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "daily_claims": [([("user_id", ASCENDING), ("day", ASCENDING)], U)],
        "transactions": [([("tx_key", ASCENDING)], U), ([("user_id", ASCENDING), ("at", DESCENDING)], {})],
        "market_listings": [([("status", ASCENDING), ("kind", ASCENDING), ("created_at", DESCENDING)], {}),
                            ([("seller", ASCENDING), ("status", ASCENDING)], {}),
                            ([("end_at", ASCENDING)], {})],
        "battles": [([("sid", ASCENDING)], U), ([("status", ASCENDING), ("deadline", ASCENDING)], {}),
                    # "is this player in a fight?" is asked on every battle click; without these it scanned the collection
                    ([("user_id", ASCENDING), ("status", ASCENDING)], {}), ([("a_uid", ASCENDING), ("status", ASCENDING)], {}),
                    ([("b_uid", ASCENDING), ("status", ASCENDING)], {}),
                    ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "battle_logs": [([("user_id", ASCENDING), ("at", DESCENDING)], {}), ([("pair", ASCENDING), ("at", DESCENDING)], {}),
                        ([("at", ASCENDING)], {"expireAfterSeconds": 60 * 60 * 24 * 60})],
        "boss_sessions": [([("chat_id", ASCENDING), ("active", ASCENDING)], {}), ([("scope", ASCENDING), ("active", ASCENDING)], {})],
        "groups": [([("chat_id", ASCENDING)], U)],
        "guilds": [([("name_key", ASCENDING)], U)],
        "player_quests": [([("user_id", ASCENDING)], U)],
        "gacha": [([("user_id", ASCENDING)], U)],
        "bank_accounts": [([("user_id", ASCENDING)], U), ([("tick_day", ASCENDING)], {})],  # one vault per player
        "minigames": [([("gid", ASCENDING)], U), ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "admin_logs": [([("at", DESCENDING)], {})],
        "admin_users": [([("user_id", ASCENDING)], U)],
        "locks": [],
        "intents": [([("action", ASCENDING)], U)],
        # ---- shared world ----
        "world_events": [([("status", ASCENDING), ("end_at", ASCENDING)], {}),
                         ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "world_log": [([("at", DESCENDING)], {}), ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "territories": [([("owner", ASCENDING)], {})],
        "traces": [([("loc", ASCENDING), ("expire_at", ASCENDING)], {}), ([("uid", ASCENDING), ("active", ASCENDING)], {}),
                   ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "bounties": [([("target", ASCENDING), ("status", ASCENDING)], {}), ([("status", ASCENDING), ("end_at", ASCENDING)], {})],
        "hunter_stats": [([("claims", DESCENDING), ("earned", DESCENDING)], {})],
        "hunter_weekly": [([("week", ASCENDING), ("claims", DESCENDING), ("earned", DESCENDING)], {})],
        "hunter_contracts": [([("uid", ASCENDING), ("day", ASCENDING), ("status", ASCENDING)], {})],
        "hunter_contracts": [([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "org_season_scores": [([("season", ASCENDING), ("points", DESCENDING)], {})],
        "org_season_awards": [([("season", ASCENDING), ("rank", ASCENDING)], {})],
        "hall_records": [([("category", ASCENDING), ("value", DESCENDING)], {}),
                         ([("category", ASCENDING), ("recorded_at", DESCENDING)], {})],
        "rivalries": [([("low", ASCENDING), ("duels", DESCENDING)], {}),
                      ([("high", ASCENDING), ("duels", DESCENDING)], {}),
                      ([("duels", DESCENDING), ("last_at", DESCENDING)], {})],
        "counters": [([("key", ASCENDING)], U), ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "season_scores": [([("season", ASCENDING), ("pts", DESCENDING)], {}), ([("user_id", ASCENDING), ("season", ASCENDING)], U)],
        "seasons": [([("id", ASCENDING)], U)],
        "dispatches": [([("user_id", ASCENDING), ("cid", ASCENDING), ("active", ASCENDING)], {"unique": True, "partialFilterExpression": {"active": True}}),
                       ([("user_id", ASCENDING), ("active", ASCENDING), ("end", ASCENDING)], {}),
                       ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "drops": [([("chat_id", ASCENDING), ("msg_id", ASCENDING)], {}), ([("status", ASCENDING), ("end_at", ASCENDING)], {}),
                  ([("created_at", ASCENDING)], {"expireAfterSeconds": 60 * 60 * 24 * 30})],
        "artifacts": [([("owner", ASCENDING)], {}), ([("state", ASCENDING)], {})],
        "wishes": [([("user_id", ASCENDING), ("status", ASCENDING)], {})],
        "art_swaps": [([("status", ASCENDING), ("b", ASCENDING)], {}), ([("end_at", ASCENDING)], {})],
        "art_listings": [([("status", ASCENDING), ("price", ASCENDING)], {}), ([("seller", ASCENDING), ("status", ASCENDING)], {}),
                         ([("end_at", ASCENDING)], {})],
        "action_logs": [([("uid", ASCENDING), ("at", DESCENDING)], {}), ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "territory_scores": [([("week", ASCENDING)], {}), ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        # hot lookups that had no index (each one was a full collection scan)
        "group_members": [([("chat_id", ASCENDING), ("uid", ASCENDING)], {}), ([("chat_id", ASCENDING), ("last_seen", DESCENDING)], {})],
        "group_hunts": [([("chat_id", ASCENDING), ("status", ASCENDING)], {}), ([("status", ASCENDING), ("round_ends", ASCENDING)], {})],
        "trades": [([("members", ASCENDING), ("status", ASCENDING)], {}), ([("pending", ASCENDING), ("status", ASCENDING)], {})],
        # master / apprentice: one master per apprentice (_id = the apprentice), a pending request per apprentice
        "mentorships": [([("master", ASCENDING)], {})],
        "mentor_requests": [([("master", ASCENDING), ("at", DESCENDING)], {}), ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "espada": [([("holder", ASCENDING)], {})],
        "quincy_raids": [([("status", ASCENDING), ("end_at", ASCENDING)], {})],
        # THE LAST CHRISTMAS
        "xmas_members": [([("year", ASCENDING), ("wp", DESCENDING)], {}), ([("year", ASCENDING), ("bwp", DESCENDING)], {}), ([("year", ASCENDING), ("chill", ASCENDING)], {})],
        "xmas_rewards": [([("year", ASCENDING), ("status", ASCENDING)], {}), ([("year", ASCENDING), ("uid", ASCENDING)], {})],
        "xmas_claims": [([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        # Creation Studio (cosmetic only; new collections)
        "studio_designs": [([("owner", ASCENDING), ("updated_at", DESCENDING)], {}),
                           ([("kind", ASCENDING), ("public", ASCENDING), ("hidden", ASCENDING), ("updated_at", DESCENDING)], {}),
                           ([("kind", ASCENDING), ("public", ASCENDING), ("hidden", ASCENDING), ("likes", DESCENDING)], {})],
        "studio_favorites": [([("uid", ASCENDING), ("design_id", ASCENDING)], {}), ([("design_id", ASCENDING)], {})],
        "studio_reports": [([("design_id", ASCENDING)], {})],
        "studio_assets": [([("owner", ASCENDING)], {})],
        # event battlefield
        "wars": [([("status", ASCENDING), ("ended_at", DESCENDING)], {}), ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
        "war_members": [([("eid", ASCENDING), ("side", ASCENDING), ("p", DESCENDING)], {}),
                        ([("eid", ASCENDING), ("side", ASCENDING), ("lvl", ASCENDING)], {}),
                        ([("expire_at", ASCENDING)], {"expireAfterSeconds": 0})],
    }
    for name, items in specs.items():
        for keys, opts in items:
            try:
                await col(name).create_index(keys, **opts)
            except Exception:
                log.exception("index failed on %s %s", name, keys)


# ---- live settings ---------------------------------------------------------
async def game_settings(force: bool = False) -> dict:
    now = time.monotonic()
    if force or now - _cache["at"] > 20:
        doc = await col("settings").find_one({"_id": "game"}) or {}
        data = dict(GAME_DEFAULTS)
        data.update({k: v for k, v in doc.items() if k in GAME_DEFAULTS})
        _cache.update(at=now, data=data)
    return _cache["data"]


def settings_cached() -> dict:
    """Synchronous view of the last loaded live settings (defaults until the first load)."""
    return _cache["data"]


async def set_game_setting(key: str, value):
    if key not in GAME_DEFAULTS:
        raise KeyError(key)
    await col("settings").update_one({"_id": "game"}, {"$set": {key: value}}, upsert=True)
    await game_settings(force=True)


# ---- atomic primitives -----------------------------------------------------
async def try_cooldown(key: str, seconds: float) -> int:
    """Return 0 and arm the cooldown, or the remaining seconds. Race-safe."""
    now = time.time()
    exp = datetime.now(timezone.utc) + timedelta(seconds=seconds + 3600)
    c = col("cooldowns")
    hit = await c.find_one_and_update({"key": key, "until": {"$lte": now}},
                                      {"$set": {"until": now + seconds, "expire_at": exp}})
    if hit:
        return 0
    try:
        await c.insert_one({"key": key, "until": now + seconds, "expire_at": exp})
        return 0
    except DuplicateKeyError:
        doc = await c.find_one({"key": key})
        return max(1, int((doc or {}).get("until", now + 1) - now) + 1)


async def acquire_lease(name: str, owner: str, ttl: int) -> bool:
    """Distributed lock so only one instance runs schedulers."""
    now = time.time()
    try:
        hit = await col("locks").find_one_and_update(
            {"_id": name, "$or": [{"owner": owner}, {"until": {"$lte": now}}]},
            {"$set": {"owner": owner, "until": now + ttl}})
        if hit:
            return True
        await col("locks").insert_one({"_id": name, "owner": owner, "until": now + ttl})
        return True
    except DuplicateKeyError:
        return False


async def bump_counter(key: str, amount: int, cap: int, ttl_hours: int = 48) -> bool:
    """Atomic capped counter (daily limits, anti-abuse). True = `amount` was granted, False = cap reached."""
    amount = int(amount)
    if amount <= 0:
        return True
    if amount > cap:
        return False
    exp = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
    c = col("counters")
    hit = await c.find_one_and_update({"key": key, "n": {"$lte": cap - amount}}, {"$inc": {"n": amount}})
    if hit:
        return True
    try:
        await c.insert_one({"key": key, "n": amount, "expire_at": exp})
        return True
    except DuplicateKeyError:
        return False


async def counter_get(key: str) -> int:
    d = await col("counters").find_one({"key": key})
    return int((d or {}).get("n", 0))


async def bulk_upsert(name: str, rows: list, chunk: int = 500):
    ops = [UpdateOne({"_id": r["_id"]}, {"$set": {k: v for k, v in r.items() if k != "_id"}}, upsert=True) for r in rows]
    for i in range(0, len(ops), chunk):
        await col(name).bulk_write(ops[i:i + chunk], ordered=False)
