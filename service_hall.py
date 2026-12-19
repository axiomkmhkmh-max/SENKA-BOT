"""Permanent SENKA Hall of Fame records."""
import time

from database import col


CATEGORIES = ("season", "pvp", "tournament", "bounty", "organization", "rivalry")


def record_id(category: str, event_key: str, rank: int = 1) -> str:
    if category not in CATEGORIES:
        raise ValueError("unknown Hall of Fame category")
    return f"{category}:{event_key}:{int(rank)}"


async def add_record(category: str, event_key: str, uid: int, name: str, value: int,
                     title_fa: str, title_en: str, meta: dict = None, rank: int = 1) -> None:
    rid = record_id(category, event_key, rank)
    await col("hall_records").update_one(
        {"_id": rid},
        {"$set": {"category": category, "event_key": str(event_key), "user_id": int(uid),
                  "name": str(name), "value": int(value), "title_fa": title_fa,
                  "title_en": title_en, "meta": dict(meta or {}), "rank": int(rank),
                  "recorded_at": int(time.time())}},
        upsert=True)


async def top_records(category: str, limit: int = 10) -> list:
    if category not in CATEGORIES:
        return []
    limit = max(1, min(int(limit), 25))
    return await col("hall_records").find({"category": category}).sort(
        [("value", -1), ("recorded_at", -1)]).limit(limit).to_list(limit)


async def all_time_summary() -> dict:
    out = {}
    for category in CATEGORIES:
        row = await col("hall_records").find_one({"category": category}, sort=[("recorded_at", -1)])
        out[category] = row
    return out
