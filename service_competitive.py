"""Verified bounty contracts and seasonal organization competition.

All hunter progress is fed only by service_interact.claim_bounty after a real ranked-PvP bounty settlement.
Organization season points are fed only by service_organizations.contribute.
"""
from datetime import datetime, timedelta, timezone

from database import col

CONTRACTS = {
    "first_claim": {"goal": 1, "fa": "اولین شکار", "en": "First Claim", "reward": 500},
    "triple_claim": {"goal": 3, "fa": "شکارچی پیگیر", "en": "Persistent Hunter", "reward": 1800},
    "big_earner": {"goal": 5000, "fa": "قرارداد سنگین", "en": "Big Earner", "reward": 2500},
}
ORG_SEASON_REWARDS = {1: 50000, 2: 25000, 3: 10000}


def utc_day(now=None):
    now = now or datetime.now(timezone.utc)
    return now.astimezone(timezone.utc).strftime("%Y-%m-%d")


def utc_month(now=None):
    now = now or datetime.now(timezone.utc)
    return now.astimezone(timezone.utc).strftime("%Y-%m")


def contract_progress(contract_id, current, paid):
    spec = CONTRACTS.get(contract_id)
    if not spec:
        raise ValueError("unknown contract")
    current = max(0, int(current or 0))
    goal = int(spec["goal"])
    return {"progress": min(current, goal), "goal": goal, "complete": current >= goal,
            "paid": bool(paid)}


async def accept_contract(uid: int, contract_id: str):
    if contract_id not in CONTRACTS:
        return "unknown"
    day = utc_day()
    key = f"{day}:{int(uid)}:{contract_id}"
    existing = await col("hunter_contracts").find_one({"_id": key})
    if existing:
        return "already"
    await col("hunter_contracts").insert_one({
        "_id": key, "uid": int(uid), "day": day, "contract": contract_id,
        "progress": 0, "goal": int(CONTRACTS[contract_id]["goal"]),
        "reward": int(CONTRACTS[contract_id]["reward"]), "status": "active",
        "expire_at": datetime.now(timezone.utc) + timedelta(days=2),
    })
    return "ok"


async def contract_board(uid: int):
    day = utc_day()
    rows = []
    for cid, spec in CONTRACTS.items():
        key = f"{day}:{int(uid)}:{cid}"
        row = await col("hunter_contracts").find_one({"_id": key}) or {
            "_id": key, "uid": int(uid), "day": day, "contract": cid,
            "progress": 0, "goal": int(spec["goal"]), "reward": int(spec["reward"]),
            "status": "available",
        }
        rows.append({**row, "title_fa": spec["fa"], "title_en": spec["en"]})
    return rows


async def record_verified_bounty_claim(uid: int, paid_coins: int):
    """Advance accepted daily contracts. Each completion is atomically paid once."""
    from service_player import add_coins
    day = utc_day()
    completed = []
    async for row in col("hunter_contracts").find({
        "uid": int(uid), "day": day, "status": "active"
    }):
        cid = row["contract"]
        increment = int(paid_coins) if cid == "big_earner" else 1
        new_progress = min(int(row["goal"]), int(row.get("progress", 0)) + increment)
        status = "completed" if new_progress >= int(row["goal"]) else "active"
        updated = await col("hunter_contracts").find_one_and_update(
            {"_id": row["_id"], "status": "active", "progress": row.get("progress", 0)},
            {"$set": {"progress": new_progress, "status": status}},
        )
        if updated and status == "completed":
            # Claim completion is the unique state transition; retries cannot pay twice.
            await add_coins(uid, int(row["reward"]), "hunter_contract")
            completed.append({"contract": cid, "reward": int(row["reward"])})
    return completed


async def record_org_season_points(gid: str, points: int, name_fa="", name_en=""):
    if not gid or int(points) <= 0:
        return
    season = utc_month()
    await col("org_season_scores").update_one(
        {"_id": f"{season}:{gid}"},
        {"$inc": {"points": int(points)},
         "$set": {"season": season, "guild_id": gid, "name_fa": name_fa, "name_en": name_en}},
        upsert=True,
    )


async def org_season_board(limit=10, season=None):
    season = season or utc_month()
    limit = max(1, min(int(limit), 25))
    return await col("org_season_scores").find({"season": season}).sort(
        [("points", -1), ("guild_id", 1)]
    ).limit(limit).to_list(limit)


async def close_org_season(season: str):
    """Archive and reward the previous month once; bank credit is guarded atomically per guild/season."""
    from service_hall import add_record
    rows = await org_season_board(3, season)
    for rank, row in enumerate(rows, 1):
        reward = ORG_SEASON_REWARDS[rank]
        # The guild update is the idempotency gate and the bank credit happen in one atomic operation.
        await col("guilds").update_one(
            {"_id": row["guild_id"], "org_season_paid": {"$ne": str(season)}},
            {"$inc": {"bank": reward}, "$addToSet": {"org_season_paid": str(season)}},
        )
        await col("org_season_awards").update_one(
            {"_id": f"{season}:{row['guild_id']}"},
            {"$setOnInsert": {"season": season, "guild_id": row["guild_id"],
                              "rank": rank, "reward": reward}},
            upsert=True,
        )
        await add_record("organization", f"season:{season}", 0,
                         row.get("name_fa") or row.get("name_en") or row["guild_id"],
                         int(row.get("points", 0)), f"Organization Season {season} · Rank {rank}",
                         f"Organization Season {season} · Rank {rank}",
                         {"guild_id": row["guild_id"], "reward": reward}, rank=rank)
    return rows
