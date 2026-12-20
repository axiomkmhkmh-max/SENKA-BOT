"""Bounty-hunter career progression. Bounties are still claimed only by valid ranked PvP wins."""
import time

from data_world import week_id
from database import col


HUNTER_RANKS = (
    (0, "Rookie", "تازه‌کار"),
    (3, "Tracker", "ردیاب"),
    (10, "Seeker", "جوینده"),
    (25, "Reaper", "دروگر"),
    (50, "Shadow", "سایه"),
    (100, "Warden", "نگهبان"),
)


def hunter_rank(claims: int) -> dict:
    claims = max(0, int(claims or 0))
    idx = 0
    for i, row in enumerate(HUNTER_RANKS):
        if claims >= row[0]:
            idx = i
    need = HUNTER_RANKS[idx + 1][0] if idx + 1 < len(HUNTER_RANKS) else None
    return {"level": idx + 1, "en": HUNTER_RANKS[idx][1], "fa": HUNTER_RANKS[idx][2],
            "claims": claims, "next_claims": need}


async def record_claim(uid: int, name: str, victim: int, reward: int) -> dict:
    now, wk = int(time.time()), week_id()
    await col("hunter_stats").update_one(
        {"_id": int(uid)},
        {"$inc": {"claims": 1, "earned": int(reward), "xp": 25},
         "$set": {"name": str(name), "last_claim_at": now},
         "$setOnInsert": {"created_at": now}}, upsert=True)
    await col("hunter_weekly").update_one(
        {"_id": f"{wk}:{int(uid)}"},
        {"$inc": {"claims": 1, "earned": int(reward)},
         "$set": {"week": wk, "uid": int(uid), "name": str(name), "last_claim_at": now}}, upsert=True)
    doc = await col("hunter_stats").find_one({"_id": int(uid)}) or {}
    doc["rank"] = hunter_rank(doc.get("claims", 0))
    return doc


async def is_gotei_hunter(uid: int) -> bool:
    """Only Shinigami assigned to one of the 13 Gotei squads are bounty hunters."""
    from service_player import get_char
    ch = await get_char(uid)
    return bool(ch and ch.get("race") == "shinigami" and str(ch.get("division") or "").startswith("g"))


async def profile(uid: int) -> dict:
    doc = await col("hunter_stats").find_one({"_id": int(uid)}) or {
        "_id": int(uid), "name": "—", "claims": 0, "earned": 0, "xp": 0}
    doc["rank"] = hunter_rank(doc.get("claims", 0))
    return doc


async def top_hunters(limit: int = 10, weekly: bool = False) -> list:
    limit = max(1, min(int(limit), 25))
    if weekly:
        wk = week_id()
        return await col("hunter_weekly").find({"week": wk}).sort(
            [("claims", -1), ("earned", -1), ("uid", 1)]).limit(limit).to_list(limit)
    return await col("hunter_stats").find({}).sort(
        [("claims", -1), ("earned", -1), ("_id", 1)]).limit(limit).to_list(limit)
