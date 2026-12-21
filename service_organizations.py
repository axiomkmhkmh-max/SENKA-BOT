"""Progression and weekly rivalry for player-founded clans (not the fixed Gotei squads)."""
from data_world import week_id
from database import col


ORG_LEVEL_CAP = 20
ORG_LEVEL_STEP = 250


def org_level(total_xp: int) -> int:
    return min(ORG_LEVEL_CAP, 1 + max(0, int(total_xp or 0)) // ORG_LEVEL_STEP)


def org_next_xp(level: int) -> int:
    level = max(1, min(ORG_LEVEL_CAP, int(level)))
    return level * ORG_LEVEL_STEP if level < ORG_LEVEL_CAP else 0


async def contribute(gid: str, points: int, source: str = "activity", uid: int = None) -> dict:
    points = max(0, int(points))
    if not gid or not points:
        return {}
    g = await col("guilds").find_one({"_id": gid, "kind": "clan"}, {"org_xp": 1, "org_level": 1})
    if not g:
        return {}
    wk = week_id()
    await col("guilds").update_one(
        {"_id": gid, "kind": "clan", "org_week": {"$ne": wk}},
        {"$set": {"org_week": wk, "org_week_points": 0, "org_week_contributions": {}}})
    inc = {"org_xp": points, "org_total_xp": points, "org_week_points": points}
    if uid is not None:
        member_key = str(int(uid))
        inc[f"org_contributions.{member_key}"] = points
        inc[f"org_week_contributions.{member_key}"] = points
    await col("guilds").update_one(
        {"_id": gid, "kind": "clan"},
        {"$inc": inc, "$set": {"org_week": wk, "org_last_source": source}})
    fresh = await col("guilds").find_one({"_id": gid}, {"org_xp": 1, "org_level": 1, "org_week_points": 1,
                                                        "name_fa": 1, "name_en": 1})
    from service_competitive import record_org_season_points
    await record_org_season_points(gid, points, (fresh or {}).get("name_fa", ""),
                                   (fresh or {}).get("name_en", ""))
    xp = int((fresh or {}).get("org_xp", 0))
    level = org_level(xp)
    await col("guilds").update_one({"_id": gid}, {"$set": {"org_level": level}})
    return {"xp": xp, "level": level, "week_points": int((fresh or {}).get("org_week_points", 0))}


async def weekly_rivals(limit: int = 10) -> list:
    wk = week_id()
    limit = max(1, min(int(limit), 20))
    cur = col("guilds").find({"kind": "clan", "org_week": wk}).sort(
        [("org_week_points", -1), ("org_level", -1), ("members", -1)]).limit(limit)
    return await cur.to_list(limit)


async def set_member_role(actor: int, target: int, role: str) -> str:
    if role not in ("officer", "quartermaster", "member"):
        return "role"
    ch = await col("characters").find_one({"user_id": int(actor)}, {"guild_id": 1, "guild_role": 1})
    tg = await col("characters").find_one({"user_id": int(target)}, {"guild_id": 1, "guild_role": 1})
    if not ch or not tg or not ch.get("guild_id") or ch.get("guild_id") != tg.get("guild_id"):
        return "member"
    if ch.get("guild_role") != "leader":
        return "permission"
    if int(actor) == int(target):
        return "self"
    g = await col("guilds").find_one({"_id": ch["guild_id"], "kind": "clan"})
    if not g:
        return "organization"
    changed = await col("characters").update_one(
        {"user_id": int(target), "guild_id": ch["guild_id"], "guild_role": {"$ne": "leader"}},
        {"$set": {"guild_role": role}})
    return "ok" if changed.modified_count else "member"


async def org_profile(gid: str) -> dict:
    g = await col("guilds").find_one({"_id": gid, "kind": "clan"}) or {}
    wk = week_id()
    if g.get("org_week") != wk:
        g["org_week_points"] = 0
        g["org_week_contributions"] = {}
    from service_mmorpg_evolution import guild_project_progress
    g["org_project"] = guild_project_progress(g.get("org_week_contributions") or {}, target=500)
    xp = int(g.get("org_xp", 0))
    g["org_level"] = org_level(xp)
    g["org_next_xp"] = org_next_xp(g["org_level"])
    return g



async def archive_week(week: str) -> list:
    """Snapshot the three leading player-founded organizations before weekly points roll over."""
    rows = await col("guilds").find({"kind": "clan", "org_week": str(week)}).sort(
        [("org_week_points", -1), ("org_level", -1), ("members", -1)]).limit(3).to_list(3)
    if rows:
        from service_hall import add_record
        for rank, g in enumerate(rows, 1):
            await add_record("organization", str(week), int(g.get("leader") or 0),
                             g.get("name_fa") or g.get("name_en") or str(g["_id"]),
                             int(g.get("org_week_points", 0)),
                             f"Organization Week {week} · Rank {rank}",
                             f"Organization Week {week} · Rank {rank}",
                             {"guild_id": g["_id"], "members": int(g.get("members", 0)),
                              "org_level": int(g.get("org_level", 1))}, rank=rank)
    return rows
