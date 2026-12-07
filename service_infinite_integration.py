"""Runtime integration for SENKA 3.0.

Every payout first creates a unique reward claim, so callback replay and concurrent
scheduler workers cannot pay twice. This module only reads schema names owned by
``data_infinite_world`` and uses the existing player economy helpers.
"""
from __future__ import annotations

import asyncio
import time

from database import col
from data_infinite_rules import ai_profile, endgame_tier, guild_contract_goal, guild_contract_reward, raid_reward_pool
from data_infinite_world import (CHAR_KEY, COL_CLAIMS, COL_CONTRACTS, COL_DOMAINS, COL_NEMESES, COL_RAIDS,
                                 FIELD_NEMESIS_EVO, FIELD_RAID_STATUS, FIELD_SPECIALIZATION,
                                 combat_mods as _world_mods)
from service_player import add_coins, get_char

NOW = lambda: int(time.time())
CONTRACT_MEMBER_CAP = 10
NEMESIS_HISTORY = 20
TRACKED_ACTIONS = frozenset({"at", "hvy", "df", "kd", "t1", "t2", "t3", "bk", "ch", "gs"})
NEMESIS_WIN_COINS = 1500
NEMESIS_WIN_CAP = 60000
CONTRACT_KINDS = frozenset({"expedition", "raid", "purify"})


def _dup(exc) -> bool:
    return exc.__class__.__name__ == "DuplicateKeyError"


async def claim_once(key: str, uid: int, kind: str) -> bool:
    """Return True exactly once for ``key`` across all bot processes."""
    try:
        await col(COL_CLAIMS).insert_one({"_id": key, "uid": int(uid), "kind": kind, "at": NOW()})
        return True
    except Exception as exc:
        if _dup(exc):
            return False
        raise


def combat_mods(domain: dict | None, specialization: str | None) -> dict:
    return _world_mods((domain or {}).get("facilities") or {}, specialization)


async def player_combat_mods(uid: int) -> dict:
    domain, ch = await asyncio.gather(
        col(COL_DOMAINS).find_one({"_id": int(uid)}, {"facilities": 1}),
        get_char(uid),
    )
    return combat_mods(domain, (ch or {}).get(FIELD_SPECIALIZATION))


async def record_combat_action(uid: int, action: str) -> bool:
    """Store only server-known combat action codes for bounded Nemesis adaptation."""
    if action not in TRACKED_ACTIONS:
        return False
    result = await col(COL_NEMESES).update_one(
        {"_id": int(uid)},
        {"$push": {"history": {"$each": [action], "$slice": -NEMESIS_HISTORY}}},
    )
    return bool(getattr(result, "matched_count", 0))


async def nemesis_prepare(uid: int) -> dict | None:
    import service_infinite_world as world

    ch = await get_char(uid)
    if not ch:
        return None
    nem = await world.nemesis(uid)
    evolution = int(nem.get(FIELD_NEMESIS_EVO, 0) or 0)
    level = max(int(ch.get("level", 1) or 1), int(nem.get("level", 1) or 1))
    profile = ai_profile(nem.get("history") or [], nem.get("archetype", "hunter"))
    return {
        "uid": int(uid), "name": nem.get("name"), "archetype": nem.get("archetype", "hunter"),
        "level": level, "evolution": evolution,
        "power": round(1.0 + 0.05 * evolution + 0.001 * max(0, level - 1), 4),
        "resist": profile["resist"], "counter": profile["counter"], "action": profile["action"],
    }


async def settle_nemesis(uid: int, fight_id: str, won: bool) -> dict:
    if not fight_id or not await claim_once(f"nem:{fight_id}", uid, "nemesis"):
        return {"status": "dup"}
    nem = await col(COL_NEMESES).find_one({"_id": int(uid)}) or {}
    level = int(nem.get("level", 1) or 1)
    if won:
        coins = min(NEMESIS_WIN_CAP, NEMESIS_WIN_COINS * level)
        await col(COL_NEMESES).update_one(
            {"_id": int(uid)}, {"$inc": {"level": 1, "materials": 1, "defeats": 1}}
        )
        await add_coins(uid, coins)
        return {"status": "won", "coins": coins}
    await col(COL_NEMESES).update_one(
        {"_id": int(uid)}, {"$inc": {FIELD_NEMESIS_EVO: 1, "victories": 1}}
    )
    return {"status": "lost", "coins": 0}


async def add_raid_contribution(rid: str, uid: int, kind: str, amount: int) -> bool:
    if kind not in ("damage", "support", "guard") or int(amount) <= 0:
        return False
    result = await col(COL_RAIDS).update_one(
        {"_id": rid, f"members.{int(uid)}": {"$exists": True}, FIELD_RAID_STATUS: {"$in": ["open", "active"]}},
        {"$inc": {f"members.{int(uid)}.{kind}": int(amount)}},
    )
    return bool(getattr(result, "modified_count", 0))


def _member_score(member: dict) -> int:
    return max(0, int(member.get("damage", 0))) + max(0, int(member.get("support", 0))) + max(0, int(member.get("guard", 0)))


async def settle_raid(rid: str) -> dict:
    """Pay each contributor of a won raid once, proportionally to server-recorded contribution."""
    raid = await col(COL_RAIDS).find_one({"_id": rid, FIELD_RAID_STATUS: "won"})
    if not raid:
        return {"status": "not_won", "paid": 0}
    members = raid.get("members") or {}
    scores = {str(uid): _member_score(member or {}) for uid, member in members.items()}
    total = sum(scores.values())
    if total <= 0:
        await col(COL_RAIDS).update_one({"_id": rid}, {"$set": {"paid_at": NOW(), "reward_pool": 0}})
        return {"status": "paid", "paid": 0, "pool": 0}
    difficulty = max(1, min(5, int(raid.get("difficulty", 1) or 1)))
    phase = max(1, min(3, int(raid.get("phase", 3) or 3)))
    pool = raid_reward_pool(total, phase, difficulty)
    paid = 0
    for raw_uid, score in scores.items():
        if score <= 0:
            continue
        uid = int(raw_uid)
        coins = max(1, int(pool * score / total))
        if await claim_once(f"raid:{rid}:{uid}", uid, "raid"):
            await add_coins(uid, coins)
            paid += 1
    await col(COL_RAIDS).update_one({"_id": rid}, {"$set": {"paid_at": NOW(), "reward_pool": pool}})
    return {"status": "paid", "paid": paid, "pool": pool}


async def settle_won_raids(limit: int = 20) -> int:
    settled = 0
    cursor = col(COL_RAIDS).find(
        {FIELD_RAID_STATUS: "won", "paid_at": {"$exists": False}}, {"_id": 1}
    ).limit(max(1, min(100, int(limit))))
    async for raid in cursor:
        await settle_raid(raid["_id"])
        settled += 1
    return settled


async def guild_contract(gid: str, uid: int, day: str, amount: int = 1,
                         kind: str = "expedition", tier: int = 1) -> dict:
    """Atomically add daily guild-contract progress with a per-member contribution cap."""
    if kind not in CONTRACT_KINDS:
        return {"status": "bad_kind"}
    tier = max(1, min(5, int(tier)))
    amount = max(1, min(CONTRACT_MEMBER_CAP, int(amount)))
    cid = f"{gid}:{day}:{kind}:{tier}"
    goal = int(guild_contract_goal(kind, tier))
    await col(COL_CONTRACTS).update_one(
        {"_id": cid},
        {"$setOnInsert": {"gid": gid, "day": day, "kind": kind, "tier": tier,
                           "goal": goal, "progress": 0, "by": {}}},
        upsert=True,
    )
    result = await col(COL_CONTRACTS).update_one(
        {"_id": cid, f"by.{int(uid)}": {"$not": {"$gte": CONTRACT_MEMBER_CAP - amount + 1}}},
        {"$inc": {"progress": amount, f"by.{int(uid)}": amount}},
    )
    if not getattr(result, "modified_count", 0):
        return {"status": "capped"}
    doc = await col(COL_CONTRACTS).find_one({"_id": cid}) or {}
    progress = int(doc.get("progress", 0))
    if progress >= goal and await claim_once(f"gc:{cid}", uid, "contract"):
        reward = guild_contract_reward(kind, tier)
        coins = int(reward["coins"])
        for member_uid in (doc.get("by") or {}):
            await add_coins(int(member_uid), coins)
        await col(COL_CONTRACTS).update_one({"_id": cid}, {"$set": {"completed_at": NOW(), "reward": reward}})
        return {"status": "complete", "reward": reward}
    return {"status": "ok", "progress": progress, "goal": goal}


async def endgame_status(uid: int) -> dict:
    ch, nem = await asyncio.gather(
        get_char(uid), col(COL_NEMESES).find_one({"_id": int(uid)})
    )
    ch, nem = ch or {}, nem or {}
    tier = endgame_tier(int(ch.get("level", 1) or 1), int(nem.get(FIELD_NEMESIS_EVO, 0) or 0),
                        int(ch.get("raid_clears", 0) or 0))
    return {"tier": int(tier), "level": int(ch.get("level", 1) or 1)}


__all__ = ["CHAR_KEY", "claim_once", "combat_mods", "player_combat_mods", "record_combat_action",
           "nemesis_prepare", "settle_nemesis", "add_raid_contribution", "settle_raid",
           "settle_won_raids", "guild_contract", "endgame_status"]
