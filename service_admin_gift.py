"""One-time gift for the game admin: the existing owner-grade ice set, plus new exclusive items a bit weaker than it.
Both the admin and the owner get a message. Ids of existing things come from the game's own catalogs."""
import asyncio
import logging

from pymongo.errors import DuplicateKeyError

from database import col

log = logging.getLogger("senka")

OWNER_ID = 8766176697
ADMIN_ID = 8268866362

SET_BLADE = "hyorinmaru"
SET_ARTIFACT = "art_ice"
SET_WHEELS = ("w_hitsugaya", "w_hyorinmaru")   # items named after these wheels belong to the set
EXTRA_BLADES = ("haineko", "benihime")

# id, category, slot type, stats, effect, qty, en, fa, desc fa. The ice artifact gives 32% def / 28% dmg: these stay below it.
EXCLUSIVE = [
    ("it_vip01", "accessory", "ring", {"stat": "kido", "bonus": 22}, None, 1, "Ashcat Ring", "انگشتر گربه‌ی خاکستر", "+۲۲ کیدو"),
    ("it_vip02", "accessory", "necklace", {"stat": "reiatsu", "bonus": 22}, None, 1, "Rosedust Pendant", "آویز غبار گلگون", "+۲۲ ریاتسو"),
    ("it_vip03", "accessory", "ring", {"stat": "zanjutsu", "bonus": 22}, None, 1, "Shadow Merchant's Band", "حلقه‌ی تاجر سایه", "+۲۲ زنجوتسو"),
    ("it_vip04", "accessory", "necklace", {"stat": "hoho", "bonus": 28}, None, 1, "Wooden Sandal Token", "نشان صندل چوبی", "+۲۸ هوهو"),
    ("it_vip05", "potion", None, {}, {"type": "buff", "stat": "dmg", "pct": 0.22, "minutes": 90}, 20, "Ashcat Storm Vial", "شیشه‌ی توفان خاکستر", "+۲۲٪ آسیب تا ۹۰ دقیقه"),
    ("it_vip06", "potion", None, {}, {"type": "buff", "stat": "def", "pct": 0.25, "minutes": 90}, 20, "Shadow Merchant's Barrier", "سد تاجر سایه", "+۲۵٪ دفاع تا ۹۰ دقیقه"),
    ("it_vip07", "potion", None, {}, {"type": "buff", "stat": "crit", "pct": 0.14, "minutes": 90}, 20, "Hidden Cane Edge", "تیغ پنهان عصا", "+۱۴٪ کریتیکال تا ۹۰ دقیقه"),
]


def register_items():
    import data_items as I
    from data_mega_pack import item_doc
    for iid, cat, sub, stats, eff, _q, en, fa, d_fa in EXCLUSIVE:
        x = item_doc(iid, cat, eff, "Mythic", 30000, en, fa, desc=("Exclusive admin gear.", d_fa), tradeable=False)
        if cat == "accessory":
            x.update({"subtype": sub, "slot": "accessory", "stats": dict(stats), "stack_max": 1})
        if iid not in I.ALL:
            I.ITEMS.append(x)
            I.ALL[iid] = x


def allow_admin_blade():
    """Let the admin use the owner-only set blade (call before the handlers are imported)."""
    import znp_lock
    original = znp_lock.blade_allowed

    async def blade_allowed(uid, blade_id):
        if uid == ADMIN_ID and blade_id == SET_BLADE:
            return True
        return await original(uid, blade_id)

    znp_lock.blade_allowed = blade_allowed


def protect_from_purge():
    """The season patch removes owner-only blades from everyone else: keep the admin's copy (call after handlers import)."""
    try:
        import trophy_patch
        original = trophy_patch.purge_locked_blades
    except Exception:
        log.exception("admin gift: purge hook not found")
        return

    async def purge(*a, **kw):
        me = await col("characters").find_one({"user_id": ADMIN_ID}, {"zanpakuto": 1})
        result = await original(*a, **kw)
        before = (me or {}).get("zanpakuto") or {}
        if SET_BLADE in (before.get("owned") or []):
            await col("characters").update_one({"user_id": ADMIN_ID}, {"$addToSet": {"zanpakuto.owned": SET_BLADE}})
        if before.get("blade_id") == SET_BLADE:
            await col("characters").update_one({"user_id": ADMIN_ID}, {"$set": {"zanpakuto.blade_id": SET_BLADE}})
        return result

    trophy_patch.purge_locked_blades = purge


def set_item_ids():
    import data_items as I
    from data_wheels import WHEELS
    words = [WHEELS[w]["en"].split()[-1] for w in SET_WHEELS if w in WHEELS]
    return [i for i, x in I.ALL.items() if not x.get("retired") and any(w in x.get("name_en", "") for w in words)]


async def _grant():
    from data_items import iname
    from service_admin_tools import artifact_give
    from service_raceweapon import admin_give
    given, failed = [], []
    await col("characters").update_one({"user_id": ADMIN_ID, "zanpakuto": None}, {"$set": {"zanpakuto": {}}})
    for blade in (SET_BLADE, *EXTRA_BLADES):
        await col("characters").update_one({"user_id": ADMIN_ID}, {"$addToSet": {"zanpakuto.owned": blade}})
        given.append(f"🗡 {blade}")
    status, _ = await artifact_give(SET_ARTIFACT, ADMIN_ID, replace=False)
    if status in ("ok", "already"):
        given.append(f"🔱 {SET_ARTIFACT}")
    else:
        failed.append(f"{SET_ARTIFACT}: {status}")  # never taken from another player or replaced silently
    wanted = [(i, 1) for i in set_item_ids()] + [(e[0], e[5]) for e in EXCLUSIVE]
    for iid, qty in wanted:
        try:
            res = await admin_give(ADMIN_ID, iid, qty)
            if res in ("ok", "equipped"):
                given.append(f"📦 {iname(iid, 'fa')} ×{qty}")
            else:
                failed.append(f"{iid}: {res}")
        except Exception as e:
            log.exception("admin gift item %s failed", iid)
            failed.append(f"{iid}: {type(e).__name__}")
    return given, failed


async def _send(bot, uid, text):
    try:
        await bot.send_message(uid, text[:4000])
    except Exception:
        log.warning("admin gift: could not message %s (has this account started the bot?)", uid)


async def run(bot, stop: asyncio.Event):
    """Waits until the admin has a character, grants once, then tells both accounts."""
    key = {"_id": "admin_gift_v1"}
    while not stop.is_set():
        try:
            if await col("settings").find_one(key):
                return
            if await col("characters").find_one({"user_id": ADMIN_ID}, {"_id": 1}):
                try:
                    await col("settings").insert_one(dict(key))  # claim first: never granted twice
                except DuplicateKeyError:
                    return
                given, failed = await _grant()
                body = "\n".join(given)
                if failed:
                    body += "\n\n⚠️ داده نشد:\n" + "\n".join(failed)
                await _send(bot, ADMIN_ID, "🎁 این‌ها به تو داده شد:\n\n" + body)
                await _send(bot, OWNER_ID, f"📣 این‌ها به ادمین ({ADMIN_ID}) داده شد:\n\n" + body)
                return
        except Exception:
            log.exception("admin gift failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=60)
        except asyncio.TimeoutError:
            pass
