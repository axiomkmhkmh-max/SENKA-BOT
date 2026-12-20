"""Persistence rules for Bleach combat disciplines; no parallel race or release progression."""
import time

from database import col, try_cooldown
from service_player import get_char
from data_bleach_frontier import DISCIPLINES, DISCIPLINE_CHANGE_COST, DISCIPLINE_LEVEL


async def choose_discipline(uid: int, key: str):
    if key not in DISCIPLINES:
        return "invalid", {}
    ch = await get_char(uid)
    if not ch:
        return "noreg", {}
    if int(ch.get("level", 1)) < DISCIPLINE_LEVEL:
        return "locked", {"level": DISCIPLINE_LEVEL}
    current = ch.get("bleach_discipline")
    if current == key:
        return "same", {}
    cost = DISCIPLINE_CHANGE_COST if current else 0
    if cost:
        paid = await col("characters").update_one(
            {"user_id": int(uid), "bleach_discipline": current, "coins": {"$gte": cost}},
            {"$inc": {"coins": -cost}},
        )
        if not paid.modified_count:
            return "coins", {"cost": cost}
    else:
        paid = await col("characters").update_one(
            {"user_id": int(uid), "bleach_discipline": {"$exists": False}},
            {"$set": {"bleach_discipline": key, "discipline_changed_at": int(time.time())}},
        )
        if not paid.modified_count:
            latest = await get_char(uid)
            if latest and latest.get("bleach_discipline") == key:
                return "same", {}
            return "retry", {}
        return "ok", {"key": key, "cost": 0}
    left = await try_cooldown(f"bleach_discipline:{int(uid)}", 3)
    if left:
        await col("characters").update_one(
            {"user_id": int(uid), "bleach_discipline": current},
            {"$inc": {"coins": cost}},
        )
        return "cooldown", {"seconds": left}
    changed = await col("characters").update_one(
        {"user_id": int(uid), "bleach_discipline": current},
        {"$set": {"bleach_discipline": key, "discipline_changed_at": int(time.time())}},
    )
    if not changed.modified_count:
        await col("characters").update_one({"user_id": int(uid)}, {"$inc": {"coins": cost}})
        return "retry", {}
    return "ok", {"key": key, "cost": cost}
