"""Persistent SENKA 3.0 services: regions, expeditions, Nemesis, domain and raids.
All writes are additive; old accounts are lazily initialised. Inventory and coins go ONLY through the existing
service_economy.inv_add / inv_remove and service_player.add_coins (one inventory document per player, items.<id>).
Regional materials are EXISTING catalog materials (data_crafting.MAT_KINDS), so no new item ids are invented."""
from __future__ import annotations
import hashlib, random, time, uuid
from pymongo import ReturnDocument

from database import col
from data_infinite_world import (ARCHETYPES, FACILITIES, RAID_PHASES, RAID_ROLES, REGIONAL_MATERIALS,
    SPECIALIZATIONS, adaptive_profile, clamp, raid_phase)
from service_player import add_coins, get_char

NOW = lambda: int(time.time())

# regional material slot -> existing material kind in data_crafting.MAT_KINDS
MAT_KIND_OF = {"mat_spirit_glass": "reishi", "mat_soul_wood": "thread", "mat_sekki_stone": "sekkiseki",
               "mat_hollow_quartz": "bone", "mat_white_steel": "ore", "mat_time_sand": "dust"}
_mat_cache: dict = {}


def real_material(slot: str):
    """The lowest-tier existing catalog material of the mapped kind, or None if the catalog has none."""
    if slot in _mat_cache:
        return _mat_cache[slot]
    kind = MAT_KIND_OF.get(slot)
    found = None
    try:
        from data_items import ITEMS
        for it in ITEMS:
            eff = it.get("effect") or {}
            if it.get("category") == "material" and eff.get("type") == "mat" and eff.get("kind") == kind:
                found = it["_id"]
                break
    except Exception:
        found = None
    _mat_cache[slot] = found
    return found


def _seed(*parts): return int(hashlib.sha256(":".join(map(str, parts)).encode()).hexdigest()[:16], 16)


def _region_doc(loc):
    return {"_id": loc, "danger": 20.0, "corruption": 0.0, "resources": 70.0, "population": 50.0,
            "elite": 0, "discoveries": 0, "updated_at": NOW(), "v": 1}


async def region(loc: str):
    await col("infinite_regions").update_one({"_id": loc}, {"$setOnInsert": _region_doc(loc)}, upsert=True)
    return await col("infinite_regions").find_one({"_id": loc})


async def region_tick(loc: str, now: int | None = None):
    """Restart-safe lazy simulation. At most 24 hourly steps folded into one guarded update."""
    now = now or NOW(); d = await region(loc); steps = min(24, max(0, (now - int(d.get("updated_at", now))) // 3600))
    if not steps:
        return d
    rng = random.Random(_seed(loc, d.get("updated_at"), steps))
    danger = clamp(float(d.get("danger", 20)) + sum(rng.uniform(-1.2, 1.8) for _ in range(steps)))
    corr = clamp(float(d.get("corruption", 0)) + sum(rng.uniform(-.8, 1.3) for _ in range(steps)))
    resources = clamp(float(d.get("resources", 70)) + steps * .8 - danger * .006 * steps)
    elite = min(5, int(d.get("elite", 0)) + sum(1 for _ in range(steps) if rng.random() < danger / 500))
    await col("infinite_regions").update_one({"_id": loc, "updated_at": d.get("updated_at")}, {"$set": {
        "danger": danger, "corruption": corr, "resources": resources, "elite": elite, "updated_at": now}, "$inc": {"v": 1}})
    return await col("infinite_regions").find_one({"_id": loc})


async def world_action(uid: int, loc: str, action: str, power: float = 1.0):
    """Single clamped pipeline update (MongoDB 4.2+, already required by the README)."""
    allowed = {"win": (-.8, -.3, -1.0), "elite": (-2.0, -1.0, -2.0), "explore": (.2, -.2, -1.5),
               "purify": (-.3, -2.5, -1.0), "raid": (-4.0, -3.0, -3.0)}
    if action not in allowed:
        return None
    dd, dc, dr = allowed[action]; p = clamp(float(power), .25, 2.0)
    await col("infinite_regions").update_one({"_id": loc}, [{"$set": {
        "danger": {"$max": [0, {"$min": [100, {"$add": [{"$ifNull": ["$danger", 20]}, dd * p]}]}]},
        "corruption": {"$max": [0, {"$min": [100, {"$add": [{"$ifNull": ["$corruption", 0]}, dc * p]}]}]},
        "resources": {"$max": [0, {"$min": [100, {"$add": [{"$ifNull": ["$resources", 70]}, dr * p]}]}]},
        "updated_at": NOW(), "v": {"$add": [{"$ifNull": ["$v", 0]}, 1]}}}], upsert=True)
    return await region(loc)


# ---- expeditions ------------------------------------------------------------------------------------------------------
async def active_expedition(uid: int):
    """The player's own live expedition (active or ready to extract), newest first."""
    return await col("infinite_expeditions").find_one({"uid": uid, "status": {"$in": ["active", "ready"]}},
                                                       sort=[("created_at", -1)])


async def start_expedition(uid: int, path: str = "balanced"):
    ch = await get_char(uid)
    if not ch:
        return "nochar", None
    if await active_expedition(uid):
        return "busy", None
    path = path if path in ("safe", "balanced", "deep") else "balanced"
    loc = ch.get("location", "karakura"); rg = await region_tick(loc); eid = uuid.uuid4().hex
    doc = {"_id": eid, "uid": uid, "loc": loc, "path": path, "stage": 0,
           "max_stage": {"safe": 3, "balanced": 5, "deep": 7}[path], "risk": 0, "cargo": {}, "discoveries": [],
           "status": "active", "created_at": NOW(), "rev": 0, "danger": rg["danger"], "seed": _seed(eid, uid, loc)}
    await col("infinite_expeditions").insert_one(doc)
    return "ok", doc


async def expedition_step(uid: int, eid: str, choice: str):
    d = await col("infinite_expeditions").find_one({"_id": eid, "uid": uid, "status": {"$in": ["active", "ready"]}})
    if not d:
        return "missing", None
    if choice == "extract":
        return await extract_expedition(uid, eid)
    if d["status"] != "active" or choice not in ("cautious", "advance", "hazard"):
        return "bad", d
    rng = random.Random(int(d["seed"]) + d["stage"] * 17 + {"cautious": 1, "advance": 2, "hazard": 3}[choice])
    risk_add = {"cautious": 5, "advance": 12, "hazard": 22}[choice]
    find = {"cautious": 1, "advance": 2, "hazard": 4}[choice]
    failed = rng.random() < min(.65, (d["risk"] + risk_add + d["danger"] * .25) / 180)
    stage = d["stage"] + 1
    slot = REGIONAL_MATERIALS.get(d["loc"], "mat_spirit_glass")
    update = {"$inc": {"stage": 1, "risk": risk_add, f"cargo.{slot}": find, "rev": 1}}
    if rng.random() < .12:
        update["$addToSet"] = {"discoveries": f"{d['loc']}:{stage}"}
    if failed:
        update["$set"] = {"status": "lost", "ended_at": NOW()}
    elif stage >= d["max_stage"]:
        update["$set"] = {"status": "ready"}
    out = await col("infinite_expeditions").find_one_and_update(
        {"_id": eid, "uid": uid, "status": "active", "rev": d["rev"]}, update, return_document=ReturnDocument.AFTER)
    if out is None:
        return "retry", None  # a double click lost the race: nothing applied twice
    return ("lost" if failed else "ready" if stage >= d["max_stage"] else "ok"), out


async def extract_expedition(uid: int, eid: str):
    """Claim marker first (atomic), then pay through inv_add. A second claim finds nothing."""
    d = await col("infinite_expeditions").find_one_and_update(
        {"_id": eid, "uid": uid, "status": {"$in": ["active", "ready"]}, "claimed": {"$ne": True}},
        {"$set": {"status": "extracted", "claimed": True, "ended_at": NOW()}}, return_document=ReturnDocument.BEFORE)
    if not d:
        return "missing", None
    from service_economy import inv_add
    paid = {}
    for slot, qty in (d.get("cargo") or {}).items():
        iid = real_material(slot)
        if iid and int(qty) > 0 and await inv_add(uid, iid, int(qty), force=True):
            paid[iid] = int(qty)
    await col("infinite_expeditions").update_one({"_id": eid}, {"$set": {"paid": paid}})
    await world_action(uid, d["loc"], "explore", 1 + d.get("stage", 0) / 10)
    return "extracted", d


# ---- nemesis ----------------------------------------------------------------------------------------------------------
async def nemesis(uid: int):
    d = await col("nemeses").find_one({"_id": uid})
    if d:
        return d
    rng = random.Random(_seed("nemesis", uid)); arch = tuple(ARCHETYPES)[rng.randrange(len(ARCHETYPES))]
    d = {"_id": uid, "name": f"Echo-{str(uid)[-4:]}", "archetype": arch, "level": 1, "xp": 0, "wins": 0, "losses": 0,
         "evolution": 0, "history": [], "materials": 0, "created_at": NOW()}
    await col("nemeses").update_one({"_id": uid}, {"$setOnInsert": d}, upsert=True)
    return await col("nemeses").find_one({"_id": uid})


async def record_nemesis(uid: int, player_actions: list, player_won: bool):
    n = await nemesis(uid)
    clean = [x[:16] for x in (player_actions or [])[-20:] if isinstance(x, str) and x[:16].replace("_", "").isalnum()]
    xp = 4 if player_won else 9; nl = 1 + (n.get("xp", 0) + xp) // 50; evo = min(3, nl // 10)
    profile = adaptive_profile((n.get("history") or []) + clean, n["archetype"])
    await col("nemeses").update_one({"_id": uid}, {"$inc": {"xp": xp, ("losses" if player_won else "wins"): 1,
                                                            "materials": 1 if player_won else 0},
                                                   "$set": {"level": nl, "evolution": evo, "history": clean[-20:],
                                                            "adapt": profile, "updated_at": NOW()}})
    return await nemesis(uid)


# ---- personal domain --------------------------------------------------------------------------------------------------
async def get_domain(uid: int):
    await col("personal_domains").update_one({"_id": uid}, {"$setOnInsert": {"facilities": {}, "created_at": NOW(), "v": 1}}, upsert=True)
    return await col("personal_domains").find_one({"_id": uid})


async def upgrade_facility(uid: int, kind: str):
    from data_infinite_world import facility_cost
    from service_economy import inv_add, inv_remove
    if kind not in FACILITIES:
        return "bad", None
    d = await get_domain(uid); lv = int((d.get("facilities") or {}).get(kind, 0)); f = FACILITIES[kind]
    if lv >= f["max"]:
        return "max", d
    coins, qty = facility_cost(kind, lv); mat = real_material(f["material"])
    if not mat:
        return "cost", None
    if not await inv_remove(uid, mat, qty):
        return "cost", None
    if not await add_coins(uid, -coins, "domain_upgrade"):
        await inv_add(uid, mat, qty, force=True, keep=True)  # rollback
        return "cost", None
    r = await col("personal_domains").update_one({"_id": uid, f"facilities.{kind}": lv} if lv else
                                                 {"_id": uid, f"facilities.{kind}": {"$exists": False}},
                                                 {"$inc": {f"facilities.{kind}": 1, "v": 1}, "$set": {"updated_at": NOW()}})
    if not r.modified_count:  # a concurrent upgrade won: refund both
        await add_coins(uid, coins, "domain_refund")
        await inv_add(uid, mat, qty, force=True, keep=True)
        return "retry", None
    return "ok", await get_domain(uid)


async def specialization(uid: int, spec: str | None = None):
    if spec is None:
        return (await col("characters").find_one({"user_id": uid}, {"specialization": 1}) or {}).get("specialization")
    if spec not in SPECIALIZATIONS:
        return "bad"
    r = await col("characters").update_one({"user_id": uid, "specialization": {"$exists": False}},
                                           {"$set": {"specialization": spec, "specialization_at": NOW()}})
    return "ok" if r.modified_count else "locked"


# ---- raid -------------------------------------------------------------------------------------------------------------
async def my_raid(uid: int):
    """The live raid this player belongs to (one at a time)."""
    return await col("infinite_raids").find_one({f"members.{uid}": {"$exists": True}, "status": {"$in": ["open", "active"]}},
                                                sort=[("created_at", -1)])


async def create_raid(uid: int, difficulty: int = 1):
    cur = await my_raid(uid)
    if cur:
        return cur  # never stack raid documents for one player
    rid = uuid.uuid4().hex; difficulty = max(1, min(5, int(difficulty))); hp = 250000 * difficulty
    d = {"_id": rid, "leader": uid, "members": {str(uid): {"role": "striker", "damage": 0, "support": 0, "guard": 0}},
         "status": "open", "difficulty": difficulty, "hp": hp, "max_hp": hp, "phase": 1,
         "telegraph": RAID_PHASES[0]["telegraph"], "rev": 0, "created_at": NOW()}
    await col("infinite_raids").insert_one(d)
    return d


async def join_raid(uid: int, rid: str, role: str):
    if role not in RAID_ROLES:
        return "bad"
    if await my_raid(uid):
        return "closed"
    r = await col("infinite_raids").update_one({"_id": rid, "status": "open", f"members.{uid}": {"$exists": False}},
                                               {"$set": {f"members.{uid}": {"role": role, "damage": 0, "support": 0, "guard": 0}}})
    return "ok" if r.modified_count else "closed"


async def raid_action(uid: int, rid: str, action: str):
    d = await col("infinite_raids").find_one({"_id": rid, "status": {"$in": ["open", "active"]}, f"members.{uid}": {"$exists": True}})
    if not d:
        return "missing", None
    role = d["members"][str(uid)]["role"]; phase = raid_phase(d["hp"], d["max_hp"]); need = RAID_PHASES[phase - 1]["need"]
    base = {"strike": 8000, "guard": 2500, "support": 1800}.get(action)
    if not base:
        return "bad", d
    effective = int(base * (1.35 if role == need else 1.0) * d["difficulty"] ** .5)
    dmg = effective if action == "strike" else effective // 3
    upd = {"$inc": {"hp": -dmg, "rev": 1, f"members.{uid}.damage": dmg,
                    f"members.{uid}.support": effective if action == "support" else 0,
                    f"members.{uid}.guard": effective if action == "guard" else 0},
           "$set": {"status": "active"}}
    out = await col("infinite_raids").find_one_and_update({"_id": rid, "rev": d["rev"], "hp": {"$gt": 0}}, upd,
                                                          return_document=ReturnDocument.AFTER)
    if not out:
        return "retry", None
    ph = raid_phase(out["hp"], out["max_hp"])
    await col("infinite_raids").update_one({"_id": rid}, {"$set": {"phase": ph, "telegraph": RAID_PHASES[ph - 1]["telegraph"]}})
    out["phase"], out["telegraph"] = ph, RAID_PHASES[ph - 1]["telegraph"]
    if out["hp"] <= 0:
        await col("infinite_raids").update_one({"_id": rid, "settled": {"$ne": True}},
                                               {"$set": {"status": "won", "settled": True, "ended_at": NOW()}})
    return ("won" if out["hp"] <= 0 else "ok"), out
