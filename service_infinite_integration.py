"""Integration layer for SENKA 3.0.

Reads ONLY the collections / fields that service_infinite_world writes (names come from data_infinite_world COL_* / FIELD_*).
Every payout inserts a unique reward_claims marker BEFORE paying, so a replayed callback or a second scheduler instance
can never pay twice. Coins go only through the existing service_player.add_coins.
"""
from __future__ import annotations

import asyncio
import time

from database import col
from data_infinite_rules import ai_profile, endgame_tier, guild_contract_goal, guild_contract_reward, raid_reward_pool
from data_infinite_world import (CHAR_KEY, COL_CLAIMS, COL_CONTRACTS, COL_DOMAINS, COL_NEMESES, COL_RAIDS,
                                 FIELD_NEMESIS_EVO, FIELD_RAID_STATUS, FIELD_SPECIALIZATION, combat_mods as _world_mods)
from service_player import add_coins, get_char

NOW = lambda: int(time.time())
CONTRACT_MEMBER_CAP = 10
NEMESIS_HISTORY = 20
TRACKED_ACTIONS = frozenset({"at", "hvy", "df", "kd", "t1", "t2", "t3", "bk", "ch", "gs"})
NEMESIS_WIN_COINS = 1500        # per Nemesis level; bounded by NEMESIS_WIN_CAP
NEMESIS_WIN_CAP = 60000


def _dup(exc) -> bool:
    return exc.__class__.__name__ == "DuplicateKeyError"


async def claim_once(key: str, uid: int, kind: str) -> bool:
    """True exactly once per key, across processes. The marker is written before any payout."""
    try:
        await col(COL_CLAIMS).insert_one({"_id": key, "uid": uid, "kind": kind, "at": NOW()})
        return True
    except Exception as exc:  # DuplicateKeyError: already claimed
        if _dup(exc):
            return False
        raise


def combat_mods(domain: dict | None, specialization: str | None) -> dict:
    """Pure: domain document + specialization id -> capped fighter modifiers (damage, defense, kido, regen, ...)."""
    return _world_mods((domain or {}).get("facilities") or {}, specialization)


async def player_combat_mods(uid: int) -> dict:
    domain, ch = await asyncio.gather(col(COL_DOMAINS).find_one({"_id": uid}, {"facilities": 1}), get_char(uid))
    return combat_mods(domain, (ch or {}).get(FIELD_SPECIALIZATION))


# ---- Nemesis ------------------------------------------------------------------------------------------------------------
async def record_combat_action(uid: int, action: str) -> bool:
    """Feed the player's OWN Nemesis with a legitimate in-fight action code. Unknown codes are ignored."""
    if action not in TRACKED_ACTIONS:
        return False
    r = await col(COL_NEMESES).update_one({"_id": uid},
                                          {"$push": {"history": {"$each": [action], "$slice": -NEMESIS_HISTORY}}})
    return bool(getattr(r, "matched_count", 0))


async def nemesis_prepare(uid: int) -> dict | None:
    """Combat profile for the player's Nemesis, built from server data only."""
    import service_infinite_world as W
    ch = await get_char(uid)
    if not ch:
        return None
    n = await W.nemesis(uid)
    evo = int(n.get(FIELD_NEMESIS_EVO, 0) or 0)
    level = max(int(ch.get("level", 1) or 1), int(n.get("level", 1) or 1))
    prof = ai_profile(n.get("history") or [], n.get("archetype", "hunter"))
    return {"uid": uid, "name": n.get("name"), "archetype": n.get("archetype", "hunter"), "level": level,
            "evolution": evo, "power": round(1.0 + 0.05 * evo + 0.01 * max(0, level - 1) / 10, 4),
            "resist": prof["resist"], "counter": prof["counter"], "action": prof["action"]}


async def settle_nemesis(uid: int, fight_id: str, won: bool) -> dict:
    """One settlement per fight id. A win pays coins and Nemesis material; a loss makes the Nemesis evolve."""
    if not fight_id or not await claim_once(f"nem:{fight_id}", uid, "nemesis"):
        return {"status": "dup"}
    n = await col(COL_NEMESES).find_one({"_id": uid}) or {}
    level = int(n.get("level", 1) or 1)
    if won:
        coins = min(NEMESIS_WIN_CAP, NEMESIS_WIN_COINS * level)
        await col(COL_NEMESES).update_one({"_id": uid}, {"$inc": {"level": 1, "materials": 1, "defeats": 1}})
        await add_coins(uid, coins)
        return {"status": "won", "coins": coins}
    await col(COL_NEMESES).update_one({"_id": uid}, {"$inc": {FIELD_NEMESIS_EVO: 1, "victories": 1}})
    return {"status": "lost", "coins": 0}


# ---- Raid ---------------------------------------------------------------------------------------------------------------
async def add_raid_contribution(rid: str, uid: int, kind: str, amount: int) -> bool:
    if kind not in ("damage", "support", "guard") or amount <= 0:
        return False
    r = await col(COL_RAIDS).update_one({"_id": rid, f"members.{uid}": {"$exists": True},
                                         FIELD_RAID_STATUS: {"$in": ["open", "active"]}},
                                        {"$inc": {f"members.{uid}.{kind}": int(amount)}})
    return bool(getattr(r, "modified_count", 0))


async def settle_raid(rid: str) -> dict:
    """Pay every member of a WON raid exactly once (per raid and member)."""
    raid = await col(COL_RAIDS).find_one({"_id": rid, FIELD_RAID_STATUS: "won"})
    if not raid:
        return {"status": "not_won", "paid": 0}
    members = raid.get("members") or {}
    total = sum(int(m.get("damage", 0)) + int(m.get("support", 0)) + int(m.get("guard", 0)) for m in members.values()) or 1
    pool = raid_reward_pool(int(raid.get("difficulty", 1)), len(members))
    paid = 0
    for suid, m in members.items():
        uid = int(suid)
        share = (int(m.get("damage", 0)) + int(m.get("support", 0)) + int(m.get("guard", 0))) / total
        coins = max(1, int(pool * share))
        if await claim_once(f"raid:{rid}:{uid}", uid, "raid"):
            await add_coins(uid, coins)
            paid += 1
    await col(COL_RAIDS).update_one({"_id": rid}, {"$set": {"paid_at": NOW()}})
    return {"status": "paid", "paid": paid, "pool": pool}


async def settle_won_raids(limit: int = 20) -> int:
    """Scheduler hook: pay any won raid that has not been paid yet (restart-safe, claims make it idempotent)."""
    n = 0
    async for r in col(COL_RAIDS).find({FIELD_RAID_STATUS: "won", "paid_at": {"$exists": False}}, {"_id": 1}).limit(limit):
        await settle_raid(r["_id"])
        n += 1
    return n


# ---- Guild contracts ----------------------------------------------------------------------------------------------------
async def guild_contract(gid: str, uid: int, day: str, amount: int = 1) -> dict:
    """Add one member contribution. The per-member daily cap lives INSIDE the update filter (no read-then-write race)."""
    cid = f"{gid}:{day}"
    goal = guild_contract_goal(1)
    await col(COL_CONTRACTS).update_one({"_id": cid}, {"$setOnInsert": {"gid": gid, "day": day, "goal": goal, "progress": 0}},
                                        upsert=True)
    r = await col(COL_CONTRACTS).update_one({"_id": cid, f"by.{uid}": {"$not": {"$gte": CONTRACT_MEMBER_CAP}}},
                                            {"$inc": {"progress": int(amount), f"by.{uid}": 1}})
    if not getattr(r, "modified_count", 0):
        return {"status": "capped"}
    doc = await col(COL_CONTRACTS).find_one({"_id": cid}) or {}
    if int(doc.get("progress", 0)) >= int(doc.get("goal", goal)) and await claim_once(f"gc:{cid}", uid, "contract"):
        reward = guild_contract_reward(1)
        for suid in (doc.get("by") or {}):
            await add_coins(int(suid), reward)
        return {"status": "complete", "reward": reward}
    return {"status": "ok", "progress": int(doc.get("progress", 0)), "goal": int(doc.get("goal", goal))}


async def endgame_status(uid: int) -> dict:
    ch = await get_char(uid) or {}
    n = await col(COL_NEMESES).find_one({"_id": uid}) or {}
    tier = endgame_tier(int(ch.get("level", 1) or 1), int(n.get(FIELD_NEMESIS_EVO, 0) or 0))
    return {"tier": tier, "level": int(ch.get("level", 1) or 1)}


__all__ = ["CHAR_KEY", "claim_once", "combat_mods", "player_combat_mods", "record_combat_action", "nemesis_prepare",
           "settle_nemesis", "add_raid_contribution", "settle_raid", "settle_won_raids", "guild_contract", "endgame_status"]
