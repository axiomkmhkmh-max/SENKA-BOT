"""Persistent Reiatsu Mastery extending the existing specialization system."""
from __future__ import annotations
import time

from pymongo import ReturnDocument

from database import col
from data_senka4 import (MASTERY_MAX_TIER, MASTERY_TIER_XP, mastery_can_upgrade,
                         mastery_mods, mastery_path, mastery_upgrade_cost)
from service_player import add_coins, get_char

FIELD = "reiatsu_mastery"


def state_of(ch: dict | None) -> dict:
    ch = ch or {}
    raw = ch.get(FIELD) or {}
    tier = max(0, min(MASTERY_MAX_TIER, int(raw.get("tier", 0) or 0)))
    xp = max(0, int(raw.get("xp", 0) or 0))
    spec = ch.get("specialization")
    return {"path": mastery_path(spec), "specialization": spec, "tier": tier,
            "xp": xp, "next_xp": None if tier >= MASTERY_MAX_TIER else MASTERY_TIER_XP[tier + 1],
            "cost": mastery_upgrade_cost(tier), "mods": mastery_mods(spec, tier)}


async def get_state(uid: int) -> dict | None:
    ch = await get_char(uid)
    return state_of(ch) if ch else None


async def grant_xp(uid: int, amount: int, source: str = "combat") -> dict:
    """Server-side progression hook. A bounded increment prevents forged rewards."""
    amount = max(0, min(100, int(amount or 0)))
    if not amount:
        return {"status": "bad"}
    out = await col("characters").find_one_and_update(
        {"user_id": int(uid), "specialization": {"$exists": True}},
        {"$inc": {f"{FIELD}.xp": amount}, "$set": {f"{FIELD}.updated_at": int(time.time()),
                                                        f"{FIELD}.last_source": str(source)[:24]}},
        return_document=ReturnDocument.AFTER,
    )
    return {"status": "ok", "state": state_of(out)} if out else {"status": "locked"}


async def upgrade(uid: int) -> dict:
    """Charge then compare-and-set the tier; refund if a concurrent click won."""
    ch = await get_char(uid)
    if not ch or not ch.get("specialization"):
        return {"status": "locked"}
    st = state_of(ch)
    if st["tier"] >= MASTERY_MAX_TIER:
        return {"status": "max", "state": st}
    if not mastery_can_upgrade(st["xp"], st["tier"]):
        return {"status": "xp", "state": st}
    cost = int(st["cost"])
    if not await add_coins(uid, -cost, "reiatsu_mastery"):
        return {"status": "coins", "state": st}
    query = {"user_id": int(uid), "specialization": st["specialization"], f"{FIELD}.xp": {"$gte": st["next_xp"]}}
    if st["tier"]:
        query[f"{FIELD}.tier"] = st["tier"]
    else:
        query["$or"] = [{f"{FIELD}.tier": 0}, {f"{FIELD}.tier": {"$exists": False}}]
    out = await col("characters").find_one_and_update(
        query, {"$set": {f"{FIELD}.tier": st["tier"] + 1, f"{FIELD}.upgraded_at": int(time.time())}},
        return_document=ReturnDocument.AFTER)
    if not out:
        await add_coins(uid, cost, "reiatsu_mastery_refund")
        return {"status": "retry"}
    return {"status": "ok", "state": state_of(out)}


async def combat_mods(uid: int) -> dict:
    st = await get_state(uid)
    return dict((st or {}).get("mods") or {})
