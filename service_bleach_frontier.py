"""Persistence rules for Bleach combat disciplines; no parallel race or release progression."""
import time

from database import bump_counter, col, try_cooldown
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


# ---- living frontier -----------------------------------------------------------------------
async def record_frontier_action(uid: int, action: str, location: str):
    """Add capped, server-side realm mastery from real gameplay actions."""
    from data_bleach_frontier import FRONTIER_DAILY_CAP, FRONTIER_POINTS, realm_for_location
    from data_world import day_id
    points = int(FRONTIER_POINTS.get(action, 0))
    if points <= 0:
        return
    realm = realm_for_location(location)
    if not await bump_counter(f"bleach_frontier:{int(uid)}:{realm}:{day_id()}", points, FRONTIER_DAILY_CAP, ttl_hours=30):
        return
    await col("characters").update_one(
        {"user_id": int(uid)},
        {"$inc": {f"frontier.{realm}.points": points},
         "$set": {f"frontier.{realm}.updated_at": int(time.time())}},
    )


async def frontier_state(uid: int) -> dict:
    from data_bleach_frontier import REALMS, frontier_points, frontier_tier
    ch = await get_char(uid)
    if not ch:
        return {"realms": [], "convergence": False}
    rows = []
    for key, spec in REALMS.items():
        points = frontier_points(ch, key)
        tier = frontier_tier(ch, key)
        gates = spec["thresholds"]
        gate = gates[tier]
        nxt = gates[tier + 1] if tier + 1 < len(gates) else None
        rows.append({"id": key, "name_fa": spec["fa"], "name_en": spec["en"], "points": points,
                     "tier": tier, "gate": gate, "next": nxt, "bonus_dmg": tier * 1.5, "bonus_def": tier})
    current = next((x for x in rows if x["id"] == __import__("data_bleach_frontier").realm_for_location(ch.get("location"))), rows[0])
    return {"realms": rows, "current": current, "convergence": bool(ch.get("bleach_convergence")),
            "can_converge": int(ch.get("rawake", 0) or 0) >= 3 and int(ch.get("level", 1)) >= 190
                            and int(current["points"]) >= 280 and not ch.get("bleach_convergence")}


async def start_rift(uid: int, lang: str):
    """Start a short, random Bleach dungeon run with one persistent rift affix."""
    import random
    from data_bleach_frontier import RIFT_AFFIXES, RIFT_DAILY_RUNS
    from data_races import DUNGEONS
    from data_world import day_id
    ch = await get_char(uid)
    if not ch:
        return "noreg", None
    level = int(ch.get("level", 1))
    eligible = [(key, spec) for key, spec in DUNGEONS.items()
                if int(spec["level"]) <= level and level - int(spec["level"]) <= max(25, int(level * 0.35))]
    if not eligible:
        eligible = [(key, spec) for key, spec in DUNGEONS.items() if int(spec["level"]) <= level]
    if not eligible:
        return "locked", None
    if await try_cooldown(f"bleach_rift_start:{int(uid)}", 3):
        return "busy", None
    if not await bump_counter(f"bleach_rift:{int(uid)}:{day_id()}", 1, RIFT_DAILY_RUNS, ttl_hours=30):
        return "daily", None
    dungeon_id, spec = random.choice(eligible)
    affix = random.choice(tuple(RIFT_AFFIXES))
    from service_combat import start_dungeon
    try:
        status, doc = await start_dungeon(uid, lang, dungeon_id, "normal", rift_affix=affix)
    except Exception:
        await col("counters").update_one({"key": f"bleach_rift:{int(uid)}:{day_id()}"}, {"$inc": {"n": -1}})
        raise
    if status != "ok":
        await col("counters").update_one({"key": f"bleach_rift:{int(uid)}:{day_id()}"}, {"$inc": {"n": -1}})
        return status, doc
    return "ok", {"battle": doc, "dungeon": dungeon_id, "name_fa": spec["fa"], "name_en": spec["en"], "affix": affix}


async def claim_convergence(uid: int):
    """Permanent endgame resonance: requires full race awakening and mastery of the current realm."""
    from data_bleach_frontier import CONVERGENCE_COST, CONVERGENCE_LEVEL, realm_for_location
    ch = await get_char(uid)
    if not ch:
        return "noreg", {}
    if int(ch.get("level", 1)) < CONVERGENCE_LEVEL or int(ch.get("rawake", 0) or 0) < 3:
        return "locked", {"level": CONVERGENCE_LEVEL}
    realm = realm_for_location(ch.get("location"))
    if int((((ch.get("frontier") or {}).get(realm) or {}).get("points", 0))) < 280:
        return "frontier", {}
    r = await col("characters").update_one(
        {"user_id": int(uid), "bleach_convergence": {"$ne": True}, "rawake": {"$gte": 3},
         "level": {"$gte": CONVERGENCE_LEVEL}, "coins": {"$gte": CONVERGENCE_COST},
         f"frontier.{realm}.points": {"$gte": 280}},
        {"$inc": {"coins": -CONVERGENCE_COST}, "$set": {"bleach_convergence": True,
         "bleach_convergence_at": int(time.time())}},
    )
    if r.modified_count:
        return "ok", {"cost": CONVERGENCE_COST}
    latest = await get_char(uid)
    return ("owned", {}) if latest and latest.get("bleach_convergence") else ("coins", {"cost": CONVERGENCE_COST})
