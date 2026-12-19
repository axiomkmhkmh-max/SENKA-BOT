"""Respec and race change.

Stat reset: every point you put into a stat comes back to your spendable points (race base stays). Costs coins
that grow with level, and can be done once per RESPEC_COOLDOWN.

Race change: move to another unlocked race. Free; the only limit is a cooldown (RACE_CHANGE_COOLDOWN, 5 days).
Every allocated stat point comes back to spend again on the new race (the new race brings its own base and home).
The evolution stage is kept (its title and bonuses are the new race's own at that stage). A Visored can go back to
Shinigami and, having passed the Visored Gauntlet once, return to Visored without redoing it. Kidō follows the race
rules: a race that cannot use it loses its spells. The race weapon and race armour turn into the new race's own
(service_raceweapon / service_racegear): the armour keeps its colour, the weapon must be chosen again at the same level.

Both are refused while you are in a fight (PvE, duel, trade) so nothing changes mid-battle.
"""
import time

from data_races import RACES, STATS, race_selectable
from database import col, game_settings
from service_player import add_coins, get_char

RESPEC_COST_PER_LEVEL = 150
RESPEC_COOLDOWN = 24 * 3600
RACE_CHANGE_COST_PER_LEVEL = 0          # race changes are free now
RACE_CHANGE_COOLDOWN = 5 * 86400        # ... limited only by this cooldown
KIDO_RACES = ("shinigami", "visored")


# ---- one-time rebase after the race balance pass ----------------------------------------------------------
REBASE_ID = "race_base_v2"


async def rebase_race_stats_once() -> int:
    """Move existing characters onto the rebalanced race bases. Runs once (marker in `migrations`).
    Characters created after the marker are already on the new base, so they are never touched again."""
    from data_races import OLD_RACE_BASE, PREV_RACE_BASE, rebased_stats
    if await col("migrations").find_one({"_id": REBASE_ID}):
        return 0
    moved, failed = 0, 0
    async for ch in col("characters").find({"race": {"$in": list(OLD_RACE_BASE)}}, {"user_id": 1, "race": 1, "stats": 1}):
        new = rebased_stats(ch["race"], ch.get("stats") or {}, new_base=PREV_RACE_BASE[ch["race"]])
        r = await col("characters").update_one({"_id": ch["_id"], "stats": ch.get("stats") or {}}, {"$set": {"stats": new}})
        moved += int(bool(r.modified_count))
        failed += int(not r.modified_count)
    await col("migrations").update_one({"_id": REBASE_ID}, {"$set": {"moved": moved, "failed": failed, "at": int(time.time())}}, upsert=True)
    return moved


REBASE_V3_ID = "race_base_v3"


async def rebase_race_stats_v3_once() -> int:
    """Second balance pass: move characters from the previous race bases onto the current ones, keeping every point
    they allocated. Runs once (marker in `migrations`); runs after rebase_race_stats_once, which now targets PREV_RACE_BASE."""
    from data_races import PREV_RACE_BASE, rebased_stats
    if await col("migrations").find_one({"_id": REBASE_V3_ID}):
        return 0
    moved, failed = 0, 0
    async for ch in col("characters").find({"race": {"$in": list(PREV_RACE_BASE)}}, {"user_id": 1, "race": 1, "stats": 1}):
        new = rebased_stats(ch["race"], ch.get("stats") or {}, old_base=PREV_RACE_BASE[ch["race"]])
        r = await col("characters").update_one({"_id": ch["_id"], "stats": ch.get("stats") or {}}, {"$set": {"stats": new}})
        moved += int(bool(r.modified_count))
        failed += int(not r.modified_count)
    await col("migrations").update_one({"_id": REBASE_V3_ID}, {"$set": {"moved": moved, "failed": failed, "at": int(time.time())}}, upsert=True)
    return moved


def _allocated(ch):
    base = RACES[ch["race"]]["stats"]
    return {k: max(0, int((ch.get("stats") or {}).get(k, 0)) - int(base.get(k, 0))) for k in STATS}


def respec_quote(ch):
    alloc = _allocated(ch)
    return {"points": sum(alloc.values()), "coins": RESPEC_COST_PER_LEVEL * max(1, int(ch["level"]))}


def race_change_quote(ch):
    return {"coins": RACE_CHANGE_COST_PER_LEVEL * max(1, int(ch["level"]))}


async def _busy(uid):
    from service_combat import active_pve, duel_busy
    from service_trade import busy_session
    from service_combat import blocking_pve
    if await blocking_pve(uid):
        return "fighting"
    if await duel_busy(uid):
        return "fighting"
    if await busy_session(uid):
        return "trading"
    return None


def _cooldown_left(ch, key, span):
    last = int((ch.get(key) or 0))
    return max(0, last + span - int(time.time()))


async def respec_stats(uid: int):
    ch = await get_char(uid)
    if not ch:
        return "noreg", None
    busy = await _busy(uid)
    if busy:
        return busy, None
    left = _cooldown_left(ch, "respec_at", RESPEC_COOLDOWN)
    if left:
        return "cooldown", left
    q = respec_quote(ch)
    if q["points"] <= 0:
        return "nothing", None
    if int(ch.get("coins", 0)) < q["coins"]:
        return "funds", q["coins"]
    if not await add_coins(uid, -q["coins"], "respec"):
        return "funds", q["coins"]
    base = RACES[ch["race"]]["stats"]
    r = await col("characters").update_one(
        {"user_id": uid, "stats": ch["stats"]},
        {"$set": {"stats": {k: int(base.get(k, 0)) for k in STATS}, "respec_at": int(time.time()), "awk_stats": []},
         "$inc": {"points": q["points"]}})
    if not r.modified_count:
        await add_coins(uid, q["coins"], "respec_refund")  # someone else changed stats meanwhile
        return "retry", None
    return "ok", q


async def change_race(uid: int, new_race: str):
    ch = await get_char(uid)
    if not ch:
        return "noreg", None
    if new_race == ch["race"] or new_race not in RACES:
        return "invalid", None
    if not race_selectable(new_race, ch):
        return "locked", None
    busy = await _busy(uid)
    if busy:
        return busy, None
    left = _cooldown_left(ch, "race_changed_at", RACE_CHANGE_COOLDOWN)
    if left:
        return "cooldown", left
    old = ch["race"]
    alloc = _allocated(ch)
    new_base = RACES[new_race]["stats"]
    stats = {k: int(new_base.get(k, 0)) for k in STATS}  # a clean base: every point comes back to spend again
    refund = sum(alloc.values())
    upd = {"race": new_race, "stats": stats, "location": RACES[new_race]["home"],
           "race_changed_at": int(time.time()), "race_from": old}
    if old == "shinigami" and new_race == "visored" or old == "visored":
        upd["visored_unlocked"] = True  # the Gauntlet was passed once: Visored <-> Shinigami without redoing it
    if new_race not in KIDO_RACES:  # no Kidō without the Shinigami/Visored path: clear the spells
        upd.update({"kido_learned": [], "kido": {"had": [], "bak": []}})
    r = await col("characters").update_one({"user_id": uid, "race": old, "stats": ch.get("stats")},
                                           {"$set": upd, "$inc": {"points": refund}})
    if not r.modified_count:
        return "retry", None
    from service_raceweapon import on_race_change as weapon_follow
    from service_racegear import on_race_change as armour_follow
    await weapon_follow(uid, old, new_race)
    await armour_follow(uid, old, new_race)
    return "ok", {"points": refund}


# ---- one-time split of the Shinigami crowd (Dec 19) ----------------------------------------------------------
SPLIT_ID = "shinigami_split_v1"
SPLIT_RACES = ("shinigami", "quincy", "hollow", "arrancar", "fullbringer", "human")  # Visored stays locked (Gauntlet only)


def plan_shinigami_split(shinigamis: list, counts: dict, keep: set = (), seed: int = 20261219) -> dict:
    """{uid: new race}. `shinigamis`: uids of every current Shinigami, `counts`: players per race today,
    `keep`: uids that stay Shinigami (owner, admin). Each player goes to the race that has the fewest players at that moment,
    so the Shinigami crowd ends up spread evenly (the Shinigami race keeps its fair share too). Deterministic for one seed."""
    import random
    keep = set(keep)
    movers = sorted(u for u in shinigamis if u not in keep)
    random.Random(seed).shuffle(movers)
    now = {r: int(counts.get(r, 0)) for r in SPLIT_RACES}
    now["shinigami"] = len(keep & set(shinigamis))  # only the stayers are left in the Shinigami race
    out = {}
    for uid in movers:
        race = min(SPLIT_RACES, key=lambda r: (now[r], SPLIT_RACES.index(r)))
        now[race] += 1
        if race != "shinigami":
            out[uid] = race
    return out


async def split_shinigami_once(keep_ids=()) -> dict:
    """Spread the existing Shinigami players evenly over the playable races. Runs once (marker in `migrations`).
    Same result as /changerace for each moved player (new race base, every allocated point comes back to spend, new home,
    Kidō cleared for races without it, race weapon and race armour follow), without the fight check or the cooldown wait;
    the race-change cooldown starts now so the move is not undone at once. `keep_ids` stay Shinigami."""
    if await col("migrations").find_one({"_id": SPLIT_ID}):
        return {"moved": 0, "skipped": True}
    claim = await col("migrations").update_one({"_id": SPLIT_ID}, {"$setOnInsert": {"state": "running", "at": int(time.time())}}, upsert=True)
    if not claim.upserted_id:
        return {"moved": 0, "skipped": True}
    from service_raceweapon import on_race_change as weapon_follow
    from service_racegear import on_race_change as armour_follow
    counts, shin = {}, []
    async for ch in col("characters").find({}, {"user_id": 1, "race": 1}):
        counts[ch["race"]] = counts.get(ch["race"], 0) + 1
        if ch["race"] == "shinigami":
            shin.append(ch["user_id"])
    plan = plan_shinigami_split(shin, counts, keep=set(int(k) for k in keep_ids if k))
    moved, failed = 0, 0
    try:
        return await _apply_split(plan, weapon_follow, armour_follow)
    except Exception:
        await col("migrations").delete_one({"_id": SPLIT_ID, "state": "running"})  # players already moved are no longer Shinigami: a retry continues
        raise


async def _apply_split(plan, weapon_follow, armour_follow) -> dict:
    moved, failed = 0, 0
    for uid, new_race in plan.items():
        ch = await get_char(uid)
        if not ch or ch["race"] != "shinigami":
            continue
        refund = sum(_allocated(ch).values())
        new_base = RACES[new_race]["stats"]
        upd = {"race": new_race, "stats": {k: int(new_base.get(k, 0)) for k in STATS}, "location": RACES[new_race]["home"],
               "race_changed_at": int(time.time()), "race_from": "shinigami", "split_notice": False, "rw_notice": True}
        if new_race not in KIDO_RACES:
            upd.update({"kido_learned": [], "kido": {"had": [], "bak": []}})
        r = await col("characters").update_one({"user_id": uid, "race": "shinigami", "stats": ch.get("stats")},
                                               {"$set": upd, "$inc": {"points": refund}})
        if not r.modified_count:
            failed += 1
            continue
        await weapon_follow(uid, "shinigami", new_race)
        await armour_follow(uid, "shinigami", new_race)
        moved += 1
    res = {"moved": moved, "failed": failed, "by_race": {r: sum(1 for v in plan.values() if v == r) for r in SPLIT_RACES}}
    await col("migrations").update_one({"_id": SPLIT_ID}, {"$set": {"state": "done", "done_at": int(time.time()), **res}})
    return res


SPLIT_NOTICE = {
    "fa": "🌀 <b>تغییر بزرگ در دنیای سنکا!</b>\n\nبرای بالانس بازی، شینیگامی‌ها بین نژادها تقسیم شدند و نژاد تو عوض شد. "
          "همه‌ی امتیازهای استاتی که خرج کرده بودی به <b>امتیاز آزاد</b> برگشت تا دوباره روی نژاد جدیدت خرج کنی. "
          "سطح، سکه و آیتم‌هایت دست‌نخورده‌اند.\n\n🗡 سلاح نژاد جدیدت را (با همان رنگ، فورج و پیوند قبلی) انتخاب کن؛ تا انتخاب نکنی نمی‌توانی وارد نبرد شوی.",
    "en": "🌀 <b>A big change in the world of SENKA!</b>\n\nFor balance, the Shinigami were spread across the races and your race changed. "
          "Every stat point you had spent came back as <b>free points</b> to spend on your new race. "
          "Your level, coins and items are untouched.\n\n🗡 Choose the weapon of your new race (same colour, forge level and bond as before); you cannot fight until you do.",
}
SPLIT_BTN = {"fa": "🗡 انتخاب سلاح نژاد", "en": "🗡 Choose race weapon"}


async def notify_split(bot, stop) -> None:
    from service_raceweapon import broadcast_flag
    await broadcast_flag(bot, stop, "split_notice", SPLIT_NOTICE, SPLIT_BTN, "rwp")
