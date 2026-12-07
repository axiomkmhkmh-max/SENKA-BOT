"""Persistent SENKA 3.0 services: regions, expeditions, Nemesis, domain, raids and guild contracts.
All writes are additive, atomic where rewards/shared state are involved, and lazy-initialised for old accounts.
"""
from __future__ import annotations
import hashlib, random, time, uuid
from datetime import datetime, timezone
from pymongo import ReturnDocument

from database import col
from data_infinite_world import (ARCHETYPES, FACILITIES, RAID_PHASES, RAID_ROLES, REGIONAL_MATERIALS,
    SPECIALIZATIONS, adaptive_profile, clamp, danger_scale, domain_bonus, facility_cost, raid_phase, resource_yield)
from service_player import get_char

NOW = lambda: int(time.time())

def _seed(*parts): return int(hashlib.sha256(":".join(map(str, parts)).encode()).hexdigest()[:16], 16)

def _region_doc(loc):
    return {"_id": loc, "danger": 20.0, "corruption": 0.0, "resources": 70.0, "population": 50.0,
            "elite": 0, "discoveries": 0, "updated_at": NOW(), "v": 1}

async def region(loc: str):
    await col("infinite_regions").update_one({"_id": loc}, {"$setOnInsert": _region_doc(loc)}, upsert=True)
    return await col("infinite_regions").find_one({"_id": loc})

async def region_tick(loc: str, now: int | None = None):
    """Restart-safe lazy simulation. At most 24 hourly steps are folded into one atomic update."""
    now = now or NOW(); d = await region(loc); steps = min(24, max(0, (now - int(d.get("updated_at", now))) // 3600))
    if not steps: return d
    rng = random.Random(_seed(loc, d.get("updated_at"), steps))
    danger = clamp(float(d.get("danger", 20)) + sum(rng.uniform(-1.2, 1.8) for _ in range(steps)))
    corr = clamp(float(d.get("corruption", 0)) + sum(rng.uniform(-.8, 1.3) for _ in range(steps)))
    resources = clamp(float(d.get("resources", 70)) + steps * .8 - danger * .006 * steps)
    elite = min(5, int(d.get("elite", 0)) + sum(1 for _ in range(steps) if rng.random() < danger / 500))
    await col("infinite_regions").update_one({"_id": loc, "updated_at": d.get("updated_at")}, {"$set": {
        "danger": danger, "corruption": corr, "resources": resources, "elite": elite, "updated_at": now}, "$inc": {"v": 1}})
    return await col("infinite_regions").find_one({"_id": loc})

async def world_action(uid: int, loc: str, action: str, power: float = 1.0):
    """Single clamped update pipeline; actions cannot write authoritative amounts from callbacks."""
    allowed = {"win": (-.8, -.3, -1.0), "elite": (-2.0, -1.0, -2.0), "explore": (.2, -.2, -1.5),
               "purify": (-.3, -2.5, -1.0), "raid": (-4.0, -3.0, -3.0)}
    if action not in allowed: return None
    dd, dc, dr = allowed[action]; p = clamp(float(power), .25, 2.0)
    await col("infinite_regions").update_one({"_id": loc}, [{"$set": {
        "danger": {"$max": [0, {"$min": [100, {"$add": [{"$ifNull": ["$danger", 20]}, dd*p]}]}]},
        "corruption": {"$max": [0, {"$min": [100, {"$add": [{"$ifNull": ["$corruption", 0]}, dc*p]}]}]},
        "resources": {"$max": [0, {"$min": [100, {"$add": [{"$ifNull": ["$resources", 70]}, dr*p]}]}]},
        "updated_at": NOW(), "v": {"$add": [{"$ifNull": ["$v", 0]}, 1]}}}], upsert=True)
    return await region(loc)

async def start_expedition(uid: int, path: str = "balanced"):
    ch = await get_char(uid)
    if not ch: return "nochar", None
    if await col("infinite_expeditions").find_one({"uid": uid, "status": "active"}): return "busy", None
    loc = ch.get("location", "karakura"); rg = await region_tick(loc); eid = uuid.uuid4().hex
    doc = {"_id": eid, "uid": uid, "loc": loc, "path": path if path in ("safe","balanced","deep") else "balanced",
           "stage": 0, "max_stage": 3 if path == "safe" else 5 if path == "balanced" else 7,
           "risk": 0, "cargo": {}, "discoveries": [], "status": "active", "created_at": NOW(), "rev": 0,
           "danger": rg["danger"], "seed": _seed(eid, uid, loc)}
    await col("infinite_expeditions").insert_one(doc); return "ok", doc

async def expedition_step(uid: int, eid: str, choice: str):
    d = await col("infinite_expeditions").find_one({"_id": eid, "uid": uid, "status": "active"})
    if not d: return "missing", None
    if choice == "extract": return await extract_expedition(uid, eid)
    if choice not in ("cautious", "advance", "hazard"): return "bad", d
    rng = random.Random(int(d["seed"]) + d["stage"] * 17 + {"cautious":1,"advance":2,"hazard":3}[choice])
    risk_add = {"cautious": 5, "advance": 12, "hazard": 22}[choice]
    find = {"cautious": 1, "advance": 2, "hazard": 4}[choice]
    failed = rng.random() < min(.65, (d["risk"] + risk_add + d["danger"]*.25) / 180)
    stage = d["stage"] + 1; mat = REGIONAL_MATERIALS.get(d["loc"], "mat_spirit_glass")
    update = {"$inc": {"stage": 1, "risk": risk_add, f"cargo.{mat}": find, "rev": 1}}
    if rng.random() < .12: update.setdefault("$addToSet", {})["discoveries"] = f"{d['loc']}:{stage}"
    if failed: update["$set"] = {"status": "lost", "ended_at": NOW()}
    elif stage >= d["max_stage"]: update["$set"] = {"status": "ready", "ended_at": NOW()}
    out = await col("infinite_expeditions").find_one_and_update({"_id": eid, "uid": uid, "status": "active", "rev": d["rev"]}, update, return_document=ReturnDocument.AFTER)
    return ("lost" if failed else "ready" if stage >= d["max_stage"] else "ok"), out

async def extract_expedition(uid: int, eid: str):
    d = await col("infinite_expeditions").find_one_and_update({"_id": eid, "uid": uid, "status": {"$in": ["active","ready"]}, "claimed": {"$ne": True}},
        {"$set": {"status": "extracted", "claimed": True, "ended_at": NOW()}}, return_document=ReturnDocument.BEFORE)
    if not d: return "missing", None
    for iid, qty in (d.get("cargo") or {}).items():
        await col("inventories").update_one({"user_id": uid, "item_id": iid}, {"$inc": {"qty": int(qty)}}, upsert=True)
    await world_action(uid, d["loc"], "explore", 1 + d.get("stage",0)/10)
    return "extracted", d

async def nemesis(uid: int):
    d = await col("nemeses").find_one({"_id": uid})
    if d: return d
    rng = random.Random(_seed("nemesis", uid)); arch = tuple(ARCHETYPES)[rng.randrange(len(ARCHETYPES))]
    d = {"_id": uid, "name": f"Echo-{str(uid)[-4:]}", "archetype": arch, "level": 1, "xp": 0, "wins": 0, "losses": 0,
         "evolution": 0, "history": [], "materials": 0, "created_at": NOW()}
    await col("nemeses").insert_one(d); return d

async def record_nemesis(uid: int, player_actions: list[str], player_won: bool):
    n = await nemesis(uid); clean = [x for x in player_actions[-20:] if isinstance(x,str) and x[:16].replace("_","").isalnum()]
    xp = 4 if player_won else 9; nl = 1 + (n.get("xp",0) + xp)//50; evo = min(3, nl//10)
    profile = adaptive_profile((n.get("history") or []) + clean, n["archetype"])
    await col("nemeses").update_one({"_id": uid}, {"$inc": {"xp": xp, "wins" if not player_won else "losses": 1,
        "materials": 1 if player_won else 0}, "$set": {"level": nl, "evolution": evo, "history": clean[-20:], "adapt": profile, "updated_at": NOW()}})
    return await nemesis(uid)

async def get_domain(uid: int):
    await col("personal_domains").update_one({"_id": uid}, {"$setOnInsert": {"facilities": {}, "materials": {}, "created_at": NOW(), "v": 1}}, upsert=True)
    return await col("personal_domains").find_one({"_id": uid})

async def upgrade_facility(uid: int, kind: str):
    if kind not in FACILITIES: return "bad", None
    d = await get_domain(uid); lv = int((d.get("facilities") or {}).get(kind, 0)); f = FACILITIES[kind]
    if lv >= f["max"]: return "max", d
    coins, qty = facility_cost(kind, lv); mat = f["material"]
    ch = await col("characters").find_one({"user_id": uid}, {"coins":1}) or {}
    inv = await col("inventories").find_one({"user_id":uid,"item_id":mat}) or {}
    if int(ch.get("coins",0)) < coins or int(inv.get("qty",0)) < qty: return "cost", {"coins":coins,"qty":qty,"mat":mat}
    paid = await col("characters").update_one({"user_id":uid,"coins":{"$gte":coins}}, {"$inc":{"coins":-coins}})
    if not paid.modified_count: return "cost", None
    take = await col("inventories").update_one({"user_id":uid,"item_id":mat,"qty":{"$gte":qty}}, {"$inc":{"qty":-qty}})
    if not take.modified_count:
        await col("characters").update_one({"user_id":uid},{"$inc":{"coins":coins}}); return "cost", None
    await col("personal_domains").update_one({"_id":uid, f"facilities.{kind}":lv}, {"$inc":{f"facilities.{kind}":1,"v":1},"$set":{"updated_at":NOW()}})
    return "ok", await get_domain(uid)

async def specialization(uid: int, spec: str | None = None):
    if spec is None: return (await col("characters").find_one({"user_id":uid},{"specialization":1}) or {}).get("specialization")
    if spec not in SPECIALIZATIONS: return "bad"
    r = await col("characters").update_one({"user_id":uid,"specialization":{"$exists":False}}, {"$set":{"specialization":spec,"specialization_at":NOW()}})
    return "ok" if r.modified_count else "locked"

async def create_raid(uid: int, difficulty: int = 1):
    rid=uuid.uuid4().hex; difficulty=max(1,min(5,int(difficulty))); hp=250000*difficulty
    d={"_id":rid,"leader":uid,"members":{str(uid):{"role":"striker","damage":0,"support":0,"guard":0}},"status":"open",
       "difficulty":difficulty,"hp":hp,"max_hp":hp,"phase":1,"telegraph":RAID_PHASES[0]["telegraph"],"rev":0,"created_at":NOW()}
    await col("infinite_raids").insert_one(d); return d

async def join_raid(uid:int,rid:str,role:str):
    if role not in RAID_ROLES:return "bad"
    r=await col("infinite_raids").update_one({"_id":rid,"status":"open",f"members.{uid}":{"$exists":False}}, {"$set":{f"members.{uid}":{"role":role,"damage":0,"support":0,"guard":0}}})
    return "ok" if r.modified_count else "closed"

async def raid_action(uid:int,rid:str,action:str):
    d=await col("infinite_raids").find_one({"_id":rid,"status":{"$in":["open","active"]},f"members.{uid}":{"$exists":True}})
    if not d:return "missing",None
    role=d["members"][str(uid)]["role"]; phase=raid_phase(d["hp"],d["max_hp"]); need=RAID_PHASES[phase-1]["need"]
    base={"strike":8000,"guard":2500,"support":1800}.get(action)
    if not base:return "bad",d
    effective=int(base*(1.35 if role==need else 1.0)*d["difficulty"]**.5); dmg=effective if action=="strike" else effective//3
    q={"_id":rid,"rev":d["rev"],"hp":{"$gt":0}}; upd={"$inc":{"hp":-dmg,"rev":1,f"members.{uid}.damage":dmg,
        f"members.{uid}.support":effective if action=="support" else 0,f"members.{uid}.guard":effective if action=="guard" else 0},"$set":{"status":"active"}}
    out=await col("infinite_raids").find_one_and_update(q,upd,return_document=ReturnDocument.AFTER)
    if not out:return "retry",None
    ph=raid_phase(out["hp"],out["max_hp"]); await col("infinite_raids").update_one({"_id":rid},{"$set":{"phase":ph,"telegraph":RAID_PHASES[ph-1]["telegraph"]}})
    if out["hp"]<=0: await col("infinite_raids").update_one({"_id":rid,"settled":{"$ne":True}},{"$set":{"status":"won","settled":True,"ended_at":NOW()}})
    return "won" if out["hp"]<=0 else "ok",out
