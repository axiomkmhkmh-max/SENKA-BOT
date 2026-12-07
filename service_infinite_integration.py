"""Integration layer for SENKA 3.0.
It owns only new additive collections and calls existing economy/combat/world services.
Every reward uses a unique settlement marker before payout, making callback replay harmless.
"""
from __future__ import annotations
import asyncio
import time
from pymongo import ReturnDocument

from database import col
from data_infinite_rules import (ai_profile, endgame_tier, guild_contract_goal,
    guild_contract_reward, raid_contribution, raid_reward_pool, specialization_bonus)
from service_player import add_coins, get_char

NOW = lambda: int(time.time())
CONTRACT_MEMBER_CAP = 10
TRACKED_ACTIONS = frozenset({"at", "hvy", "df", "kd", "t1", "t2", "t3", "bk", "ch", "gs"})


def _dup(exc) -> bool:
    return exc.__class__.__name__ == "DuplicateKeyError"


def combat_mods(domain: dict | None, specialization: str | None) -> dict:
    from data_infinite_world import domain_bonus
    out = dict(domain_bonus((domain or {}).get("facilities") or {}))
    for k, v in specialization_bonus(specialization).items():
        out[k] = out.get(k, 0.0) + v
    return out


async def player_combat_mods(uid: int) -> dict:
    domain, ch = await asyncio.gather(col("domains").find_one({"_id": uid}, {"facilities": 1}), get_char(uid))
    return combat_mods(domain, (ch or {}).get("iw_specialization"))


async def record_combat_action(uid: int, action: str):
    """Only legitimate in-fight action codes are stored, bounded to the last 12."""
    if action not in TRACKED_ACTIONS:
        return
    await col("nemeses").update_one({"_id": uid}, {"$push": {"history": {"$each": [action], "$slice": -12}}})


async def nemesis_prepare(uid: int):
    """Bounded fight spec built from the player's own level and legitimate combat history."""
    from service_infinite_world import get_nemesis
    n = await get_nemesis(uid)
    ch = await get_char(uid)
    if not ch:
        return "nochar", None
    if int(n.get("next_at", 0)) > NOW():
        return "cooldown", n
    evo = int(n.get("evo", 0))
    level = max(1, int(ch.get("level", 1)) + evo * 3)
    profile = ai_profile(list(n.get("history") or [])[-12:], n.get("archetype", "hunter"))
    hp = int((120 + level * 30) * (1 + min(0.60, evo * 0.06)))
    return "ok", {"name": n.get("name", "Nemesis"), "level": level, "hp": hp,
                  "attack": 8 + level * 1.8, "armor": level * 0.45,
                  "archetype": n.get("archetype", "hunter"), "ai": profile, "nemesis": True, "uid": uid}


async def settle_nemesis(uid: int, won: bool, fight_id: str, actions=None):
    try:
        await col("reward_claims").insert_one({"_id": f"nemesis:{fight_id}:{uid}", "uid": uid, "kind": "nemesis", "at": NOW()})
    except Exception as exc:
        if _dup(exc):
            return "claimed", None
        raise
    n = await col("nemeses").find_one({"_id": uid}) or {}
    evo = int(n.get("evo", 0))
    hist = {"$each": [a for a in list(actions or [])[-12:] if a in TRACKED_ACTIONS], "$slice": -12}
    if won:
        mats, coins = 1 + evo // 3, 3_000 + 1_250 * evo
        await col("nemeses").update_one({"_id": uid}, {"$inc": {"wins": 1, "materials": mats, "xp": 1},
                                                      "$set": {"next_at": NOW() + 6 * 3600}, "$push": {"history": hist}})
        if int(n.get("xp", 0)) + 1 >= 3 + evo:  # guarded by evo: two parallel settlements cannot evolve twice
            await col("nemeses").update_one({"_id": uid, "evo": evo}, {"$inc": {"evo": 1}, "$set": {"xp": 0}})
        await add_coins(uid, coins, "nemesis_win")
        return "won", {"coins": coins, "materials": mats}
    await col("nemeses").update_one({"_id": uid}, {"$inc": {"losses": 1}, "$set": {"next_at": NOW() + 2 * 3600},
                                                  "$push": {"history": hist}})
    return "lost", {}


async def settle_raid(raid_id: str):
    raid = await col("raids").find_one_and_update({"_id": raid_id, "state": "won", "settled": {"$ne": True}},
                                                  {"$set": {"settled": True, "settled_at": NOW()}},
                                                  return_document=ReturnDocument.AFTER)
    if not raid:
        return "closed", []
    members = raid.get("members") or {}
    total = sum(max(0, int(v.get("contribution", 0))) for v in members.values())
    pool = raid_reward_pool(total, raid.get("phase", 3), raid.get("difficulty", 1))
    paid = []
    for raw_uid, info in members.items():
        uid = int(raw_uid)
        score = max(0, int(info.get("contribution", 0)))
        if score <= 0:  # joined but never acted: no payout, no farming by idling
            continue
        coins = max(1_000, int(pool * score / max(1, total)))
        try:
            await col("reward_claims").insert_one({"_id": f"raid:{raid_id}:{uid}", "uid": uid, "kind": "raid", "at": NOW()})
        except Exception as exc:
            if _dup(exc):
                continue
            raise
        await add_coins(uid, coins, "infinite_raid")
        await col("characters").update_one({"user_id": uid}, {"$inc": {"iw_raid_clears": 1}})
        paid.append((uid, coins))
    return "paid", paid


async def add_raid_contribution(raid_id: str, uid: int, action: str, amount: int):
    raid = await col("raids").find_one({"_id": raid_id, "state": "active"}, {f"members.{uid}": 1})
    member = ((raid or {}).get("members") or {}).get(str(uid)) or {}
    score = raid_contribution(action, amount, member.get("role"))
    if score:
        await col("raids").update_one({"_id": raid_id, "state": "active", f"members.{uid}": {"$exists": True}},
                                      {"$inc": {f"members.{uid}.contribution": score}, "$set": {f"members.{uid}.last_at": NOW()}})
    return score


async def guild_contract(uid: int, action: str):
    """+1 progress per call, at most CONTRACT_MEMBER_CAP per member per day, enforced inside the update filter."""
    ch = await get_char(uid)
    gid = (ch or {}).get("guild_id")
    if not gid:
        return None
    day = time.strftime("%Y%m%d", time.gmtime())
    key = f"{gid}:{day}"
    kind = "raid" if action == "raid" else "purify" if action == "purify" else "expedition"
    tier = max(1, min(5, int((ch or {}).get("level", 1)) // 100 + 1))
    await col("guild_contracts").update_one({"_id": key}, {"$setOnInsert": {
        "guild_id": gid, "day": day, "kind": kind, "tier": tier, "goal": guild_contract_goal(kind, tier),
        "progress": 0, "contributors": {}, "settled": False}}, upsert=True)
    ck = f"contributors.{uid}"
    await col("guild_contracts").update_one({"_id": key, "settled": False, ck: {"$not": {"$gte": CONTRACT_MEMBER_CAP}}},
                                            {"$inc": {"progress": 1, ck: 1}})
    return await settle_guild_contract(key)


async def settle_guild_contract(key: str):
    doc = await col("guild_contracts").find_one_and_update(
        {"_id": key, "settled": False, "$expr": {"$gte": ["$progress", "$goal"]}},
        {"$set": {"settled": True, "settled_at": NOW()}}, return_document=ReturnDocument.AFTER)
    if not doc:
        return None
    reward = guild_contract_reward(doc["kind"], doc["tier"])
    await col("guilds").update_one({"_id": doc["guild_id"]}, {"$inc": {"gxp": reward["gxp"], "bank": reward["coins"]}})
    return reward


async def endgame_status(uid: int):
    ch = await get_char(uid)
    n = await col("nemeses").find_one({"_id": uid}, {"evo": 1}) or {}
    tier = endgame_tier((ch or {}).get("level", 1), n.get("evo", 0), (ch or {}).get("iw_raid_clears", 0))
    return {"tier": tier, "weekly_goal": 5 + tier * 2, "reward_mult": round(1 + tier * 0.08, 2)}
