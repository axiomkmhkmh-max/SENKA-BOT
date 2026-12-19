"""Persistent head-to-head rivalries from valid ranked PvP results."""
import time

from database import col


def pair_key(a: int, b: int) -> str:
    lo, hi = sorted((int(a), int(b)))
    return f"{lo}:{hi}"


def winner_field(winner: int, a: int, b: int) -> str:
    lo, _ = sorted((int(a), int(b)))
    return "wins_low" if int(winner) == lo else "wins_high"


async def record_duel(a: int, b: int, winner: int, a_name: str, b_name: str) -> dict:
    a, b, winner = int(a), int(b), int(winner)
    lo, hi = sorted((a, b))
    names = {a: str(a_name), b: str(b_name)}
    now = int(time.time())
    field = winner_field(winner, a, b)
    await col("rivalries").update_one(
        {"_id": pair_key(a, b)},
        {"$inc": {"duels": 1, field: 1},
         "$set": {"low": lo, "high": hi, "name_low": names[lo], "name_high": names[hi],
                  "last_at": now},
         "$setOnInsert": {"created_at": now}}, upsert=True)
    doc = await col("rivalries").find_one({"_id": pair_key(a, b)}) or {}
    try:
        from service_hall import add_record
        await add_record("rivalry", pair_key(a, b), lo,
                         f"{doc.get('name_low', '?')} vs {doc.get('name_high', '?')}",
                         int(doc.get("duels", 0)), "Historic Rivalry", "Historic Rivalry",
                         {"wins_low": int(doc.get("wins_low", 0)), "wins_high": int(doc.get("wins_high", 0)),
                          "players": [lo, hi]})
    except Exception:
        pass
    return doc


async def player_rivals(uid: int, limit: int = 10) -> list:
    limit = max(1, min(int(limit), 20))
    return await col("rivalries").find({"$or": [{"low": int(uid)}, {"high": int(uid)}]}).sort(
        [("duels", -1), ("last_at", -1)]).limit(limit).to_list(limit)


async def top_rivalries(limit: int = 15) -> list:
    limit = max(1, min(int(limit), 25))
    return await col("rivalries").find({}).sort(
        [("duels", -1), ("last_at", -1)]).limit(limit).to_list(limit)
