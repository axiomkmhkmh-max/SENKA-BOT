"""Hard-gated Divine forging. No random drops, trading, or market bypass."""
from data_divine import DIVINE_BY_ID, DIVINE_BY_CATEGORY
from data_crafting import plan_inputs
from data_items import ALL
from data_weapons import RARITIES
from database import col, try_cooldown
from service_economy import inv_add, inv_get, inv_remove
from service_player import add_coins, get_char

DAILY_FORGE_SECONDS = 24 * 60 * 60
BASE_COINS = 2_500_000

def requirements(item: dict) -> dict:
    rank = int((item.get("divine_power") or {}).get("rank", 1))
    return {
        "level": int(item.get("level_req", 250)),
        "wins": 2000 + rank * 150,
        "coins": BASE_COINS + rank * 350_000,
        "inputs": [
            {"cat": "material", "t": RARITIES.index("Mythic"), "n": 20 + rank},
            {"cat": "evolution", "t": RARITIES.index("Mythic"), "n": 8 + rank // 2},
            {"cat": "relic", "t": RARITIES.index("Mythic"), "n": 4 + rank // 4},
            {"cat": "cosmetic", "t": RARITIES.index("Legendary"), "n": 2 + rank // 5},
        ],
    }

async def _consume(uid: int, plan: dict) -> bool:
    done = []
    for iid, qty in plan.items():
        if not await inv_remove(uid, iid, qty):
            for old_id, old_qty in done:
                await inv_add(uid, old_id, old_qty, force=True)
            return False
        done.append((iid, qty))
    return True

async def forge_status(uid: int, item_id: str):
    item = DIVINE_BY_ID.get(item_id)
    ch = await get_char(uid)
    if not item or not ch:
        return None
    inv = await inv_get(uid)
    req = requirements(item)
    plan = plan_inputs(req["inputs"], inv["items"], ALL)
    return {"item": item, "character": ch, "inventory": inv, "requirements": req,
            "plan": plan, "owned": int(inv["items"].get(item_id, 0)) > 0}

async def forge(uid: int, item_id: str):
    state = await forge_status(uid, item_id)
    if not state:
        return "bad", None
    item, ch, req = state["item"], state["character"], state["requirements"]
    if state["owned"]:
        return "owned", item
    if int(ch.get("level", 1)) < req["level"]:
        return "level", req["level"]
    if int(ch.get("wins", 0)) < req["wins"]:
        return "wins", req["wins"]
    if state["plan"] is None:
        return "materials", req["inputs"]
    if int(ch.get("coins", 0)) < req["coins"]:
        return "coins", req["coins"]
    wait = await try_cooldown(f"divine_forge:{uid}", DAILY_FORGE_SECONDS)
    if wait:
        return "cooldown", wait
    if not await add_coins(uid, -req["coins"], "divine_forge"):
        return "coins", req["coins"]
    if not await _consume(uid, state["plan"]):
        await add_coins(uid, req["coins"], "divine_forge_refund")
        return "materials", req["inputs"]
    if not await inv_add(uid, item_id, 1, force=True):
        # The reward is never silently lost if the bag cannot accept it.
        await inv_add(uid, item_id, 1, force=True)
    await col("characters").update_one({"user_id": uid}, {"$inc": {"divine_forges": 1}})
    return "ok", item
