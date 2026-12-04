"""Race Awakening (بیداری نژاد): requirements, the trial and the payout. Rules in data_awaken.py.
The trial is an evolution-style PvE fight (trial={"stage": n, "awk": True}); relics and coins are taken only when it is won."""
from data_awaken import AWAKEN_MAX, awaken_stage, next_requirement, plan_relics
from data_crafting import evo_stage, plan_inputs
from data_items import ALL
from data_races import RACES
from database import col, try_cooldown
from service_economy import inv_get
from service_player import add_coins, get_char


def _evo_done(ch: dict) -> bool:
    return evo_stage(ch) >= len(RACES[ch["race"]]["evo"]) - 1


async def status(uid: int):
    """-> (ch, nxt, plan, have_ok) ; nxt None when maxed; plan None when the relics are missing."""
    ch = await get_char(uid)
    if not ch:
        return None, None, None, False
    nxt = next_requirement(ch)
    if not nxt:
        return ch, None, None, True
    _s, _gate, _coins, n, tier = nxt
    inv = await inv_get(uid)
    from data_weapons import RARITIES
    owned = [(i, RARITIES.index(ALL[i]["rarity"]), q) for i, q in inv["items"].items() if q > 0 and i in ALL and ALL[i].get("category") == "evolution"]
    plan, held = plan_relics(n, tier, owned)  # Dec 3: lower colours count for less instead of not at all
    return ch, nxt, plan, held   # 4th value: relic points held


async def start(uid: int, lang: str):
    """-> (status, data). status: ok | nochar | evo | max | level | coins | items | busy | wait"""
    from service_combat import blocking_pve, pve_start
    ch, nxt, plan, _ = await status(uid)
    if not ch:
        return "nochar", None
    if not _evo_done(ch):
        return "evo", None
    if not nxt:
        return "max", None
    stage, gate, coins, n, _t = nxt
    if int(ch["level"]) < gate:
        return "level", gate
    if int(ch.get("coins", 0)) < coins:
        return "coins", coins
    if plan is None:
        return "items", n
    if await blocking_pve(uid):
        return "busy", None
    if await try_cooldown(f"awk:{uid}", 20):
        return "wait", None
    return "ok", await pve_start(uid, lang, trial={"stage": stage, "awk": True})


async def complete(uid: int, stage: int):
    """Called once when the trial is won: re-check, take coins and relics, raise `rawake` (conditional, so never twice)."""
    from service_crafting import _consume
    ch, nxt, plan, _ = await status(uid)
    if not ch or not nxt or nxt[0] != stage or plan is None or not _evo_done(ch):
        return None
    if not await add_coins(uid, -nxt[2], "race_awakening"):
        return None
    if not await _consume(uid, plan):
        await add_coins(uid, nxt[2], "race_awakening_refund")
        return None
    r = await col("characters").update_one({"user_id": uid, "rawake": {"$in": [stage - 1] + ([None] if stage == 1 else [])}},
                                           {"$set": {"rawake": stage}})
    if not r.modified_count:
        await add_coins(uid, nxt[2], "race_awakening_refund")
        return None
    from data_awaken import title
    return {"stage": stage, "title_fa": title(ch["race"], stage, "fa"), "title_en": title(ch["race"], stage, "en"), "max": stage >= AWAKEN_MAX}
