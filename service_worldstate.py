"""The living world: every player action nudges shared variables, feeds the active world event,
earns territory points for the player's guild and season points. Also the scheduler-side ticks
(drift, events, weekly territory settlement, season rollover). All shared writes are atomic."""
import logging
import random
import time
from datetime import datetime, timedelta, timezone

from data_crafting import player_bonus
from data_items import ALL, COSMETIC_BY_RARITY, EVO_BY_RARITY
from data_weapons import RARITIES
from data_world import (EVENTS, HOLLOW_LOCS, REISHI_START, SEI_LOCS, clamp, day_id, event_goal, event_pts, pick_event_kind,
                        soft_reset_rating, terr_pick_owner, week_id)
from database import bump_counter, col, game_settings
from i18n import t
from service_economy import inv_add
from service_player import add_coins, add_xp, get_char
from service_worldcore import (WS_ID, active_players, chronicle, get_world, invalidate, is_new_account, season_add, world_adjust)

log = logging.getLogger("senka.worldstate")
TERR_PTS = {"explore": 1, "pve_win": 1, "elite_win": 2, "dungeon_clear": 4, "boss_hit": 2}
SEASON_PTS = {"explore": 1, "pve_win": 1, "elite_win": 2, "dungeon_clear": 4, "pvp_win": 3, "craft": 1}


# ---- the one entry point every gameplay action calls ----------------------------------------------------
async def on_action(uid: int, action: str, loc: str = None, frontier_realm: str = None):
    """Never raises: the world must not be able to break a player's own action."""
    try:
        await _on_action(uid, action, loc, frontier_realm)
    except Exception:
        log.exception("on_action failed: %s %s", action, uid)


_bg_tasks: set = set()


def on_action_bg(uid: int, action: str, loc: str = None):
    """Same as on_action, but the player's reply does not wait for the shared-world bookkeeping (5-8 database calls)."""
    import asyncio
    t = asyncio.ensure_future(on_action(uid, action, loc))
    _bg_tasks.add(t)
    t.add_done_callback(_bg_tasks.discard)


async def _on_action(uid: int, action: str, loc: str, frontier_realm: str = None):
    ch = await get_char(uid)
    if not ch:
        return
    try:
        from service_ai_world import track_progress
        await track_progress(uid, action)
    except Exception:
        log.exception("AI world objective tracking failed for %s", uid)
    st = await game_settings()
    loc = loc or ch["location"]
    try:
        from service_bleach_frontier import record_frontier_action
        await record_frontier_action(uid, action, frontier_realm or loc)
    except Exception:
        log.exception("Bleach frontier progress failed for %s %s", uid, action)
    now = int(time.time())
    await col("characters").update_one({"user_id": uid}, {"$set": {"seen_at": now}, "$inc": {"act_total": 1}})  # lifetime activity (play-time proxy)
    # 1) shared variables. Isolated on purpose: if anything here fails for one player's gear/data, his event,
    #    territory and season points (below) must still be counted.
    try:
        bn = player_bonus(ch, ALL, st)
        if action == "explore":
            await world_adjust(stability=(float(st["world_stab_hunt"]) + bn["stab"]) if loc in SEI_LOCS else 0.0,
                               reishi_loc=loc, reishi=float(st["world_reishi_hunt"]))
        elif action in ("pve_win", "elite_win"):
            await world_adjust(threat=-float(st["world_threat_win"]) * (2 if action == "elite_win" else 1) * (1 + bn["calm"]))
        elif action == "dungeon_clear":
            await world_adjust(threat=-float(st["world_threat_dungeon"]) * (1 + bn["calm"]))
    except Exception:
        log.exception("world variables failed for %s %s (points are still counted)", action, uid)
    if action == "pve_loss":
        from service_interact import auto_grave
        await auto_grave(ch)
    # 2) world event contribution
    _, ev = await get_world()
    if ev and not is_new_account(ch, st):
        pts = max(0, int(event_pts(ev["kind"], action, loc)))  # ordinary points are not capped; only keys are (see event_contribute_key)
        if pts:
            await col("world_events").update_one({"_id": ev["_id"], "status": "active"},
                                                 {"$inc": {"progress": pts, f"contrib.{uid}": pts}, "$set": {f"nm.{uid}": ch["name"]}})
    # 2b) Soul Rush: the automatic race event (the player who reaches the target ends it right here)
    try:
        from service_race import race_progress
        await race_progress(uid, action, ch, st)
    except Exception:
        log.exception("race progress failed for %s %s", action, uid)
    # 3) territory points for the guild
    if action in TERR_PTS:
        await territory_score(ch, loc, TERR_PTS[action], st)
    try:
        from service_territory_war import contribute as territory_siege_contribute
        await territory_siege_contribute(ch, loc, action, st)
    except Exception:
        log.exception("territory siege contribution failed for %s", uid)
    # 4) season points
    if action in SEASON_PTS:
        await season_add(uid, SEASON_PTS[action], ch["name"])


def key_cap_for(ch: dict, st: dict) -> int:
    """Daily cap of event points a player may add by offering dungeon keys. It grows with how much the player really plays
    (lifetime actions + wins), so a veteran can offer more keys per day than someone who just started."""
    act = int((ch or {}).get("act_total", 0)) + int((ch or {}).get("wins", 0))
    step = max(1, int(st["event_key_cap_step_actions"]))
    cap = int(st["event_key_cap_base"]) + (act // step) * int(st["event_key_cap_step_pts"])
    return max(int(st["event_key_cap_base"]), min(int(st["event_key_cap_max"]), cap))


async def _grant_key_pts(uid: int, ch: dict, pts: int, st: dict) -> int:
    """Key points that still fit under today's activity-based key cap. Near the cap the remainder is granted instead of nothing."""
    key, cap = f"evkey:{uid}:{day_id()}", key_cap_for(ch, st)
    while pts > 0:
        if await bump_counter(key, pts, cap):
            return pts
        pts = pts // 2 if pts > 2 else pts - 1
    return 0


async def event_key_status(uid: int):
    """(used today, cap) of this player's key offering, for the event panel."""
    from database import counter_get
    ch = await get_char(uid)
    if not ch:
        return 0, 0
    st = await game_settings()
    return await counter_get(f"evkey:{uid}:{day_id()}"), key_cap_for(ch, st)


async def event_block_reason(uid: int):
    """Why this player's actions add nothing to the active event: "young" (new account) or None."""
    ch = await get_char(uid)
    if not ch:
        return None
    st = await game_settings()
    if is_new_account(ch, st):
        return "young"
    return None


# ---- territories ------------------------------------------------------------------------------------------------------
async def territory_score(ch: dict, loc: str, pts: int, st: dict):
    gid = ch.get("guild_id")
    if not gid or not st["terr_enabled"]:
        return
    if ch["level"] < int(st["terr_min_level"]) or time.time() - int(ch.get("created_at") or 0) < int(st["terr_min_age_hours"]) * 3600:
        return
    g = await col("guilds").find_one({"_id": gid}, {"members": 1})
    if not g or g.get("members", 0) < int(st["terr_min_members"]):
        return
    if not await bump_counter(f"terr:{ch['user_id']}:{day_id()}", pts, int(st["terr_daily_cap"])):
        return
    await col("territory_scores").update_one(
        {"_id": f"{week_id()}:{loc}"},
        {"$inc": {f"scores.{gid}": pts}, "$setOnInsert": {"expire_at": datetime.now(timezone.utc) + timedelta(days=60), "week": week_id(), "loc": loc}},
        upsert=True)
    try:
        from service_organizations import contribute
        await contribute(gid, pts * 2, "territory", uid=int(ch["user_id"]))
    except Exception:
        log.exception("organization territory contribution failed for %s", gid)


async def territory_income(uid: int, loc: str, coins: int, xp: int = 0):
    """Owner guild members get a small buff in their land; everyone else pays a small hunt toll into the owner's bank."""
    st = await game_settings()
    if not st["terr_enabled"] or coins <= 0:
        return None
    t_doc = await col("territories").find_one({"_id": loc})
    if not t_doc or not t_doc.get("owner"):
        return None
    ch = await get_char(uid)
    if not ch:
        return None
    if ch.get("guild_id") == t_doc["owner"]:
        bc, bx = int(coins * float(st["terr_buff_pct"])), int(xp * float(st["terr_buff_pct"]))
        if bc:
            await add_coins(uid, bc, "territory")
        if bx:
            await add_xp(uid, bx, "territory", apply_rate=False)
        return {"mine": True, "coins": bc, "xp": bx}
    tax = int(coins * float(st["terr_tax_pct"]))
    if tax > 0 and await bump_counter(f"tax:{loc}:{day_id()}", tax, int(st["terr_tax_daily_cap"])):
        await col("guilds").update_one({"_id": t_doc["owner"]}, {"$inc": {"bank": tax}})
        return {"mine": False, "tax": tax}
    return None


async def territory_board(loc: str, top: int = 3):
    """(owner doc or None, [(gid, name_fa, name_en, pts)], my-week id)."""
    owner = await col("territories").find_one({"_id": loc})
    sc = await col("territory_scores").find_one({"_id": f"{week_id()}:{loc}"}) or {}
    rows = sorted((sc.get("scores") or {}).items(), key=lambda kv: -kv[1])[:top]
    out = []
    for gid, pts in rows:
        g = await col("guilds").find_one({"_id": gid}, {"name_fa": 1, "name_en": 1})
        if g:
            out.append((gid, g["name_fa"], g["name_en"], pts))
    return owner, out


async def territory_owners() -> dict:
    return {d["_id"]: d async for d in col("territories").find({"owner": {"$ne": None}})}


async def _territory_rollover():
    ws, _ = await get_world(force=True)
    old, wk = ws.get("terr_week"), week_id()
    if old == wk:
        return []
    try:
        from service_organizations import archive_week
        await archive_week(old)
        from service_competitive import utc_month, close_org_season
        month = utc_month()
        state = await col("world_state").find_one({"_id": WS_ID}) or {}
        previous_month = state.get("org_season")
        if previous_month and previous_month != month:
            await close_org_season(previous_month)
        if previous_month != month:
            await col("world_state").update_one({"_id": WS_ID, "org_season": previous_month},
                                                {"$set": {"org_season": month}})
    except Exception:
        log.exception("organization weekly archive failed for %s", old)
        return []
    claim = await col("world_state").update_one({"_id": WS_ID, "terr_week": old}, {"$set": {"terr_week": wk}})
    if not claim.modified_count:
        return []
    st = await game_settings()
    changes = []
    for loc in {d["loc"] async for d in col("territory_scores").find({"week": old}, {"loc": 1})}:
        sc = await col("territory_scores").find_one({"_id": f"{old}:{loc}"}) or {}
        cur = await col("territories").find_one({"_id": loc}) or {}
        prev = cur.get("owner")
        new = terr_pick_owner(sc.get("scores") or {}, prev, int(st["terr_min_score"]))
        if not new or new == prev:
            continue
        g = await col("guilds").find_one({"_id": new}, {"name_fa": 1, "name_en": 1, "members": 1})
        if not g or g.get("members", 0) < int(st["terr_min_members"]):
            continue
        await col("territories").update_one({"_id": loc}, {"$set": {"owner": new, "owner_fa": g["name_fa"], "owner_en": g["name_en"], "since": int(time.time()),
                                                                     "week": wk}}, upsert=True)
        from data_races import LOCATIONS
        await chronicle("terr_take", guild_fa=g["name_fa"], guild_en=g["name_en"], loc_fa=LOCATIONS[loc]["fa"], loc_en=LOCATIONS[loc]["en"])
        changes.append({"loc": loc, "guild_fa": g["name_fa"], "guild_en": g["name_en"]})
    return changes


# ---- world events --------------------------------------------------------------------------------------------------------
async def event_start(kind: str):
    import uuid
    if kind not in EVENTS:
        return None
    st = await game_settings()
    eid = uuid.uuid4().hex[:10]
    claim = await col("world_state").update_one({"_id": WS_ID, "$or": [{"event_id": None}, {"event_id": {"$exists": False}}]}, {"$set": {"event_id": eid}})
    if not claim.modified_count:
        return None
    now = int(time.time())
    end = now + int(st["event_duration_minutes"]) * 60
    doc = {"_id": eid, "kind": kind, "status": "active", "start_at": now, "end_at": end, "goal": event_goal(await active_players(), st),
           "progress": 0, "contrib": {}, "nm": {}}
    await col("world_events").insert_one(doc)
    await col("world_state").update_one({"_id": WS_ID}, {"$set": {"next_event_at": end + int(st["event_min_gap_minutes"]) * 60, "last_event_kind": kind}})
    await chronicle("event_start", ev_fa=t("fa", f"ev_{kind}_name"), ev_en=t("en", f"ev_{kind}_name"))
    invalidate()
    return doc


async def event_end(eid: str = None, force_success: bool = None):
    """Settle the active event exactly once and pay participants. Returns summary or None."""
    ws, ev = await get_world(force=True)
    if not ev or (eid and ev["_id"] != eid):
        return None
    doc = await col("world_events").find_one_and_update({"_id": ev["_id"], "status": "active"}, {"$set": {"status": "settling"}})
    if not doc:
        return None
    st = await game_settings()
    ok = doc["progress"] >= doc["goal"] if force_success is None else bool(force_success)
    contrib = {int(k): v for k, v in doc.get("contrib", {}).items()}
    n = len(contrib)
    avg = max(1.0, sum(contrib.values()) / n) if n else 1.0
    rows = []
    for rank, (uid, pts) in enumerate(sorted(contrib.items(), key=lambda kv: -kv[1])):
        ch = await get_char(uid)
        if not ch or pts < 3 or is_new_account(ch, st):
            continue
        mult = 0.6 + 0.4 * min(2.0, pts / avg)
        base = 1.0 if ok else 0.4
        lvlk = 1 + ch["level"] / 20
        xp, coins = int(float(st["event_reward_xp"]) * base * mult * lvlk), int(float(st["event_reward_coins"]) * base * mult * lvlk)
        await add_xp(uid, xp, "event", apply_rate=False)
        await add_coins(uid, coins, "event")
        prize = None
        if ok and rank < 3:
            r = RARITIES[(2, 1, 0)[rank]]
            if COSMETIC_BY_RARITY[r]:
                prize = random.choice(COSMETIC_BY_RARITY[r])
        elif ok and random.random() < 0.15 and EVO_BY_RARITY["Common"]:
            prize = random.choice(EVO_BY_RARITY["Common"] + EVO_BY_RARITY["Uncommon"])
        if prize and not await inv_add(uid, prize, 1):
            prize = None
        core_got, skin_got = False, None
        try:  # Nov 22: a small chance of a Soul Core for everyone, and an Epic skin for the top three of a won event
            from service_cores import on_event_end
            core_got = bool(await on_event_end(uid, rank, ok, doc["kind"]))
            if ok and rank < 3 and random.random() < (0.30, 0.20, 0.10)[rank]:
                from service_skins import grant_skin, pick_skin
                sid = pick_skin("Epic", ch.get("skins_owned"))
                if sid and (await grant_skin(uid, sid, "event"))[0] in ("new", "dup"):
                    skin_got = sid
        except Exception:
            log.exception("event bonus rewards failed for %s", uid)
        await season_add(uid, min(60, int(pts)) + (20 if ok else 5), ch["name"])
        rows.append({"uid": uid, "name": (doc.get("nm") or {}).get(str(uid)) or ch["name"], "pts": pts, "xp": xp, "coins": coins, "prize": prize,
                     "core": core_got, "skin": skin_got})
    war = None
    try:  # the event's battlefield closes with it (paid separately: its own winners and losers)
        from service_war import war_settle
        war = await war_settle(doc)
    except Exception:
        log.exception("war settle failed for event %s", doc["_id"])
    eff = EVENTS[doc["kind"]]["win" if ok else "lose"]
    await world_adjust(threat=eff["threat"], stability=eff["stability"])
    await col("world_events").update_one({"_id": doc["_id"]}, {"$set": {"status": "done", "ended_at": int(time.time()), "success": ok,
                                                                          "expire_at": datetime.now(timezone.utc) + timedelta(days=14)}})
    now = int(time.time())  # an event that ends early (goal reached / admin) must not push the next one back
    await col("world_state").update_one({"_id": WS_ID, "event_id": doc["_id"]},
                                        {"$set": {"event_id": None, "next_event_at": now + int(st["event_min_gap_minutes"]) * 60}})
    await chronicle("event_win" if ok else "event_lose", ev_fa=t("fa", f"ev_{doc['kind']}_name"), ev_en=t("en", f"ev_{doc['kind']}_name"), n=n)
    invalidate()
    return {"doc": doc, "ok": ok, "rows": rows, "n": n, "war": war}


async def admin_event_end():
    """Admin recovery/close path. Finds orphaned active events even when world_state.event_id
    was lost, and clears stale pointers left by interrupted event settlement.

    A `settling` event is never paid a second time: it is marked recovered/done and detached.
    """
    ws = await col("world_state").find_one({"_id": WS_ID}) or {}
    eid = ws.get("event_id")
    pointed = await col("world_events").find_one({"_id": eid}) if eid else None

    # The canonical pointer can be missing or stale while an active event document remains.
    active = None
    if pointed and pointed.get("status") == "active":
        active = pointed
    else:
        active = await col("world_events").find_one({"status": "active"}, sort=[("start_at", -1)])

    if active:
        await col("world_state").update_one({"_id": WS_ID}, {"$set": {"event_id": active["_id"]}})
        invalidate()
        result = await event_end(active["_id"])
        if result:
            return result
        # A concurrent scheduler/admin may have completed it between lookup and settlement.
        latest = await col("world_events").find_one({"_id": active["_id"]}) or {}
        if latest.get("status") == "done":
            await col("world_state").update_one({"_id": WS_ID, "event_id": active["_id"]}, {"$set": {"event_id": None}})
            invalidate()
            return {"doc": latest, "ok": bool(latest.get("success")), "rows": [], "n": 0, "war": None, "recovered": True}
        return None

    # If the pointer references a settlement interrupted by a process restart, do not replay
    # rewards (some may already have been delivered). Close it safely and release the world lock.
    if pointed and pointed.get("status") == "settling":
        now = int(time.time())
        await col("world_events").update_one({"_id": eid, "status": "settling"},
            {"$set": {"status": "done", "success": False, "ended_at": now, "admin_recovered": True,
                      "expire_at": datetime.now(timezone.utc) + timedelta(days=14)}})
        await col("world_state").update_one({"_id": WS_ID, "event_id": eid}, {"$set": {"event_id": None,
            "next_event_at": now + int((await game_settings())["event_min_gap_minutes"]) * 60}})
        invalidate()
        return {"doc": pointed, "ok": False, "rows": [], "n": 0, "war": None, "recovered": True}

    # A pointer to a missing/already-finished event makes the world panel look empty but can
    # block new starts. Remove only that stale pointer; never touch historical event records.
    if eid:
        await col("world_state").update_one({"_id": WS_ID, "event_id": eid}, {"$set": {"event_id": None}})
        invalidate()
        return {"doc": pointed or {"_id": eid}, "ok": False, "rows": [], "n": 0, "war": None, "recovered": True}
    return None


async def event_contribute_key(uid: int, item_id: str):
    """Spend one dungeon key as an offering to the active event."""
    from data_world import KEY_PTS
    from service_economy import inv_remove
    ch = await get_char(uid)
    st = await game_settings()
    _, ev = await get_world(force=True)
    e = (ALL.get(item_id) or {}).get("effect") or {}
    if e.get("type") != "key":
        return "nokey", None
    if not ev:
        return "noevent", None
    if is_new_account(ch, st):
        return "young", None
    pts = event_pts(ev["kind"], "key", ch["location"]) * KEY_PTS.get(e["diff"], 1)
    if pts <= 0:
        return "noevent", None
    if not await inv_remove(uid, item_id, 1):
        return "missing", None
    pts = await _grant_key_pts(uid, ch, pts, st)
    if not pts:
        from service_economy import inv_add as _back
        await _back(uid, item_id, 1)  # the key is given back when today's key cap is already full
        return "cap", None
    await col("world_events").update_one({"_id": ev["_id"], "status": "active"}, {"$inc": {"progress": pts, f"contrib.{uid}": pts}, "$set": {f"nm.{uid}": ch["name"]}})
    return "ok", pts


# ---- season ---------------------------------------------------------------------------------------------------------------------
async def season_top(sid: int, n: int = 10) -> list:
    return await col("season_scores").find({"season": sid}).sort("pts", -1).limit(n).to_list(n)


async def _season_rollover():
    ws, _ = await get_world(force=True)
    cur = ws["season"]
    now = int(time.time())
    if now < cur["end"]:
        return None
    st = await game_settings()
    new = {"id": cur["id"] + 1, "start": now, "end": now + int(st["season_days"]) * 86400}
    claim = await col("world_state").update_one({"_id": WS_ID, "season.id": cur["id"]}, {"$set": {"season": new}})
    if not claim.modified_count:
        return None
    sid = cur["id"]
    top = await season_top(sid, 10)
    pvp_top = await col("characters").find({}, {"user_id": 1, "name": 1, "rating": 1}).sort("rating", -1).limit(3).to_list(3)
    try:
        from service_hall import add_record
        for rank, row in enumerate(top[:3], 1):
            await add_record("season", f"{sid}", row["user_id"], row.get("name") or str(row["user_id"]),
                             int(row.get("pts", 0)), f"Season {sid} · Rank {rank}", f"Season {sid} · Rank {rank}", rank=rank)
        for rank, row in enumerate(pvp_top[:3], 1):
            await add_record("pvp", f"{sid}", row["user_id"], row.get("name") or str(row["user_id"]),
                             int(row.get("rating", 0)), f"PvP Season {sid} · Rank {rank}", f"PvP Season {sid} · Rank {rank}", rank=rank)
    except Exception:
        log.exception("Hall of Fame season records failed for %s", sid)
    dm = []
    shares = (1.0, 0.6, 0.4)
    prize_r = ("Legendary", "Epic", "Rare")
    paid_top = set()
    for i, row in enumerate(top[:3]):
        if row["pts"] < int(st["season_min_pts"]):
            continue
        paid_top.add(row["user_id"])
        await add_coins(row["user_id"], int(int(st["season_top_coins"]) * shares[i]), "season")
        pool = COSMETIC_BY_RARITY[prize_r[i]] or COSMETIC_BY_RARITY["Rare"]
        if pool:
            await inv_add(row["user_id"], random.choice(pool), 1, force=True)
        dm.append((row["user_id"], "ssn_dm_top", {"rank": i + 1, "pts": row["pts"]}))
    for i, row in enumerate(pvp_top):
        await add_coins(row["user_id"], int(int(st["season_top_coins"]) * shares[i]), "season_pvp")
        pool = COSMETIC_BY_RARITY[prize_r[i]] or COSMETIC_BY_RARITY["Rare"]
        if pool:
            await inv_add(row["user_id"], random.choice(pool), 1, force=True)
        dm.append((row["user_id"], "ssn_dm_pvp", {"rank": i + 1, "rating": row["rating"]}))
    async for row in col("season_scores").find({"season": sid, "pts": {"$gte": int(st["season_min_pts"])}}):
        if row["user_id"] in paid_top:
            continue
        coins = int(row["pts"] * int(st["season_part_coin_per_pt"]))
        if coins:
            await add_coins(row["user_id"], coins, "season_part")
            if len(dm) < 400:
                dm.append((row["user_id"], "ssn_dm_part", {"coins": coins, "pts": row["pts"]}))
    agg = await col("characters").aggregate([{"$group": {"_id": None, "m": {"$avg": "$rating"}}}]).to_list(1)
    mean = float(agg[0]["m"]) if agg else 1000.0
    k = float(st["season_soft_reset"])
    await col("characters").update_many({}, [{"$set": {"rating": {"$toInt": {"$round": [{"$add": ["$rating", {"$multiply": [{"$subtract": [mean, "$rating"]}, k]}]}, 0]}}}}])
    await col("seasons").update_one({"id": sid}, {"$set": {"id": sid, "start": cur["start"], "end": now,
                                                              "top": [{"user_id": r["user_id"], "name": r.get("name"), "pts": r["pts"]} for r in top],
                                                              "pvp_top": [{"user_id": r["user_id"], "name": r["name"], "rating": r["rating"]} for r in pvp_top],
                                                              "mean": mean}}, upsert=True)
    await chronicle("season_end", n=sid, name=(top[0].get("name") if top else "—") or "—")
    invalidate()
    return {"season": sid, "top": top, "pvp_top": pvp_top, "dm": dm}


async def season_force_end():
    await col("world_state").update_one({"_id": WS_ID}, {"$set": {"season.end": 0}})
    invalidate()


# ---- scheduler tick -----------------------------------------------------------------------------------------------------------------
async def tick() -> dict:
    """One pass of background world logic. Returns announcements for the scheduler to broadcast."""
    out = {"event_started": None, "event_ended": None, "terr": [], "sieges": [], "season": None, "boss_orphan": False}
    st = await game_settings()
    now = int(time.time())
    try:
        ws, ev = await get_world(force=True)
        # hourly drift: threat creeps up, stability erodes, reishi settles back to normal
        hit = await col("world_state").find_one_and_update({"_id": WS_ID, "drift_at": {"$lte": now}}, {"$set": {"drift_at": now + 3600}})
        if hit:
            threat = clamp(hit.get("threat", 20) + float(st["world_threat_drift_hour"]))
            stab = clamp(hit.get("stability", 70) - float(st["world_stab_decay_hour"]) - threat / 100 * 0.3)
            upd = {"threat": threat, "stability": stab}
            for loc, v in (hit.get("reishi") or {}).items():
                upd[f"reishi.{loc}"] = clamp(v + (REISHI_START - v) * float(st["world_reishi_decay"]))
            await col("world_state").update_one({"_id": WS_ID}, {"$set": upd})
            invalidate()
        # orphan boss slot (crash between claim and insert)
        if ws.get("boss_id"):
            alive = await col("boss_sessions").find_one({"_id": ws["boss_id"], "active": True}, {"_id": 1})
            if not alive and now - ws.get("next_boss_at", 0) > 60:
                await col("world_state").update_one({"_id": WS_ID, "boss_id": ws["boss_id"]}, {"$set": {"boss_id": None}})
        # events: a slot pointing at an event that is no longer active (crash while settling, deleted document)
        # would block every future event, so it is freed here
        if not ev and ws.get("event_id"):
            stale = await col("world_events").find_one({"_id": ws["event_id"]}, {"status": 1, "end_at": 1})
            if not stale or stale.get("status") == "done" or (stale.get("status") == "settling" and now - int(stale.get("end_at", 0)) > 600):
                if stale and stale.get("status") == "settling":
                    await col("world_events").update_one({"_id": stale["_id"]}, {"$set": {"status": "done", "success": False, "ended_at": now}})
                await col("world_state").update_one({"_id": WS_ID, "event_id": ws["event_id"]},
                                                    {"$set": {"event_id": None, "next_event_at": now + 300}})
                invalidate()
                log.warning("freed a stuck world-event slot (%s)", ws["event_id"])
            ws, ev = await get_world(force=True)
        if ev and (ev["progress"] >= ev["goal"] or now >= ev["end_at"]):
            out["event_ended"] = await event_end(ev["_id"])
        elif not ev and st["event_enabled"] and ws.get("next_event_at", 0) <= now:
            kind = pick_event_kind(ws, st, random)
            if kind:
                out["event_started"] = await event_start(kind)
            else:
                await col("world_state").update_one({"_id": WS_ID}, {"$set": {"next_event_at": now + 600}})
    except Exception:
        log.exception("world tick (state) failed")
    try:
        out["terr"] = await _territory_rollover()
    except Exception:
        log.exception("territory rollover failed")
    try:
        from service_territory_war import settle_expired
        out["sieges"] = await settle_expired()
    except Exception:
        log.exception("territory siege settlement failed")
    try:
        out["season"] = await _season_rollover()
    except Exception:
        log.exception("season rollover failed")
    return out
