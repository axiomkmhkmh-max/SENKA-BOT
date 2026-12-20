"""Living World expansion: exploration discoveries, regional resources and player hideouts.
Existing auction, Zanpakuto mastery, awakening, territory and organization systems are linked from the hub.
"""
import random
import time

from database import col, try_cooldown
from data_races import LOCATIONS
from data_world import day_id
from service_player import get_char

RESOURCE_BY_REALM = {
    "soul_society": "reishi", "seireitei": "reishi", "rukongai": "spirit_wood",
    "karakura": "spirit_wood", "hueco_mundo": "hollow_essence", "las_noches": "hollow_essence",
    "forest_menos": "hollow_essence", "fake_karakura": "hollow_essence",
    "wandenreich": "quincy_crystal", "silbern_palace": "quincy_crystal",
    "royal_palace": "royal_fragment", "soul_king": "royal_fragment", "zero_division_hall": "royal_fragment",
    "dangai": "reishi", "valley_screams": "hollow_essence",\n    "zaraki_district": "spirit_wood", "sokyoku_hill": "reishi", "shinigami_academy": "reishi",
    "inuzuri": "spirit_wood", "urahara_training": "reishi", "senzaikyu": "reishi",
    "maggot_nest": "reishi", "garganta_tunnel": "hollow_essence", "muken": "reishi",
    "kurosaki_clinic": "spirit_wood", "seireitei_gate": "reishi", "kuchiki_manor": "reishi",
    "shiba_estate": "spirit_wood", "visored_warehouse": "hollow_essence",
    "research_institute": "reishi", "las_noches_throne": "hollow_essence",
    "schatten_bereich": "quincy_crystal", "junrinan": "spirit_wood",
    "karakura_high": "spirit_wood", "urahara_shop": "reishi", "relief_station": "reishi",
    "captains_hall": "reishi", "jigoku": "hollow_essence", "sternritter_hall": "quincy_crystal",
    "hogyoku_chamber": "hollow_essence", "riverbank": "spirit_wood",
    "kusajishi_district": "spirit_wood", "bount_mansion": "hollow_essence",
    "xcution_hideout": "spirit_wood", "orihime_chamber": "reishi",
    "precipice_world": "reishi", "seireitei_ruins": "reishi", "zero_division_hall": "royal_fragment",
}
RESOURCE_NAMES = {
    "reishi": ("ریشی فشرده", "Condensed Reishi"),
    "spirit_wood": ("چوب روحی", "Spiritwood"),
    "hollow_essence": ("عصاره‌ی هالو", "Hollow Essence"),
    "quincy_crystal": ("کریستال کوئینسی", "Quincy Crystal"),
    "royal_fragment": ("قطعه‌ی سلطنتی", "Royal Fragment"),
}
DISCOVERY_NAMES = [
    ("محراب فراموش‌شده", "Forgotten Shrine"),
    ("آرشیو مدفون", "Buried Archive"),
    ("دروازه‌ی خاموش", "Silent Gate"),
    ("ردّ ریاتسو", "Reiatsu Trace"),
    ("کاروان گمشده", "Lost Caravan"),
    ("اتاقک متروکه", "Abandoned Chamber"),
]
BUILDINGS = {
    "archive": {"cost": 12000, "resource": "reishi", "amount": 8, "fa": "آرشیو", "en": "Archive"},
    "forge": {"cost": 18000, "resource": "hollow_essence", "amount": 6, "fa": "کارگاه", "en": "Forge"},
    "garden": {"cost": 15000, "resource": "spirit_wood", "amount": 10, "fa": "باغ روح", "en": "Spirit Garden"},
}
TRAITS = {
    "duelist": {"fa": "شمشیرزن", "en": "Duelist", "bonus": "dmg", "value": 0.02,
                "desc_fa": "۲٪ آسیب بیشتر", "desc_en": "+2% damage"},
    "guardian": {"fa": "نگهبان", "en": "Guardian", "bonus": "def", "value": 0.02,
                 "desc_fa": "۲٪ دفاع بیشتر", "desc_en": "+2% defense"},
    "focus": {"fa": "تمرکز", "en": "Focus", "bonus": "crit", "value": 0.015,
              "desc_fa": "۱.۵٪ شانس کریت بیشتر", "desc_en": "+1.5% critical chance"},
}


async def world_status(uid: int) -> dict:
    mats = await col("world_materials").find_one({"_id": int(uid)}) or {}
    hideout = await col("player_hideouts").find_one({"_id": int(uid)}) or {}
    recent = await col("world_discoveries").find({"uid": int(uid)}).sort("at", -1).limit(5).to_list(5)
    return {"materials": mats.get("items", {}), "hideout": hideout, "discoveries": recent}


async def gather(uid: int):
    ch = await get_char(uid)
    if not ch:
        return "noreg", {}
    left = await try_cooldown(f"world_gather:{uid}", 15 * 60)
    if left:
        return "cooldown", {"seconds": left}
    home = await col("player_hideouts").find_one({"_id": int(uid)}) or {}
    buildings = home.get("buildings") or {}
    if not await _daily_cap(uid, "gather", 8 + int(buildings.get("garden", 0))):
        return "cap", {}
    loc = ch.get("location", "soul_society")
    resource = RESOURCE_BY_REALM.get(loc, "reishi")
    amount = random.randint(2, 4) + (1 if int(ch.get("level", 1)) >= 50 else 0) + int(buildings.get("forge", 0))
    await col("world_materials").update_one({"_id": int(uid)},
        {"$inc": {f"items.{resource}": amount}, "$set": {"updated_at": int(time.time())}}, upsert=True)
    return "ok", {"resource": resource, "amount": amount, "location": loc}


async def discover(uid: int):
    ch = await get_char(uid)
    if not ch:
        return "noreg", {}
    left = await try_cooldown(f"world_discover:{uid}", 30 * 60)
    if left:
        return "cooldown", {"seconds": left}
    home = await col("player_hideouts").find_one({"_id": int(uid)}) or {}
    buildings = home.get("buildings") or {}
    if not await _daily_cap(uid, "discover", 3 + int(buildings.get("archive", 0))):
        return "cap", {}
    loc = ch.get("location", "soul_society")
    title = random.choice(DISCOVERY_NAMES)
    resource = RESOURCE_BY_REALM.get(loc, "reishi")
    amount = random.randint(3, 6) + int(buildings.get("archive", 0))
    now = int(time.time())
    doc = {"uid": int(uid), "loc": loc, "kind": "site", "fa": title[0], "en": title[1],
           "resource": resource, "amount": amount, "at": now, "day": day_id(now)}
    await col("world_discoveries").insert_one(doc)
    await col("world_materials").update_one({"_id": int(uid)},
        {"$inc": {f"items.{resource}": amount}, "$set": {"updated_at": now}}, upsert=True)
    return "ok", doc


async def _daily_cap(uid: int, kind: str, cap: int) -> bool:
    from database import bump_counter
    return await bump_counter(f"living:{kind}:{day_id()}:{int(uid)}", 1, cap, ttl_hours=30)


async def hideout_upgrade(uid: int, building: str):
    spec = BUILDINGS.get(str(building))
    if not spec:
        return "building", {}
    ch = await get_char(uid)
    if not ch:
        return "noreg", {}
    left = await try_cooldown(f"hideout_upgrade:{uid}:{building}", 3)
    if left:
        return "cooldown", {"seconds": left}
    await col("player_hideouts").update_one({"_id": int(uid)},
        {"$setOnInsert": {"level": 1, "buildings": {}, "created_at": int(time.time())}}, upsert=True)
    doc = await col("player_hideouts").find_one({"_id": int(uid)}) or {}
    level = int((doc.get("buildings") or {}).get(building, 0))
    if level >= 3:
        return "max", {"level": level, "building": building}
    cost = int(spec["cost"]) * (level + 1)
    need = int(spec["amount"]) * (level + 1)
    resource = spec["resource"]
    stock = await col("world_materials").find_one_and_update(
        {"_id": int(uid), f"items.{resource}": {"$gte": need}},
        {"$inc": {f"items.{resource}": -need}}, return_document=True)
    if not stock:
        return "materials", {"resource": resource, "need": need}
    paid = await col("characters").update_one({"user_id": int(uid), "coins": {"$gte": cost}},
        {"$inc": {"coins": -cost}})
    if not paid.modified_count:
        await col("world_materials").update_one({"_id": int(uid)}, {"$inc": {f"items.{resource}": need}})
        return "coins", {"cost": cost}
    await col("player_hideouts").update_one({"_id": int(uid)},
        {"$inc": {f"buildings.{building}": 1, "level": 1}, "$set": {"updated_at": int(time.time())}})
    return "ok", {"building": building, "level": level + 1, "cost": cost, "resource": resource, "amount": need}


async def set_trait(uid: int, trait: str):
    if trait not in TRAITS:
        return "invalid", {}
    ch = await get_char(uid)
    if not ch:
        return "noreg", {}
    if int(ch.get("level", 1)) < 30:
        return "locked", {"level": 30}
    if ch.get("living_trait") == trait:
        return "same", {}
    left = await try_cooldown(f"living_trait:{int(uid)}", 3)
    if left:
        return "cooldown", {"seconds": left}
    cost = 0 if not ch.get("living_trait") else 10000
    if cost:
        paid = await col("characters").update_one(
            {"user_id": int(uid), "coins": {"$gte": cost}},
            {"$inc": {"coins": -cost}},
        )
        if not paid.modified_count:
            return "coins", {"cost": cost}
    await col("characters").update_one(
        {"user_id": int(uid)}, {"$set": {"living_trait": trait}}
    )
    return "ok", {"trait": trait, "cost": cost}


async def archive(uid: int, limit: int = 10) -> list:
    return await col("world_discoveries").find({"uid": int(uid)}).sort("at", -1).limit(max(1, min(20, int(limit)))).to_list(max(1, min(20, int(limit))))
