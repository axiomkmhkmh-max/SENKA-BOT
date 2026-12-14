"""Dec 19: the Reishi Crucible, a special dungeon whose keys cannot be bought or crafted in the normal menu.

A player has to COLLECT relics (the dec15 relic items, ids it_n15_r{kind}{tier}) and MIX them in the Crucible panel (code `crc`, a button inside
the craft menu `crf`). One recipe per difficulty: "N different relic kinds of tier T" + coins. The key is then used like any other dungeon key.

Installed by dec12_patch.install() (last in its list). The dungeon, its keys and the recipes are installed at once; the panel is registered a
moment later, once every handler module has been imported (same reason as dec16 and dec18).

TODO (needs the world-location API): let the panel work only inside one special realm. CRUCIBLE_REALM is the knob; None = everywhere.
"""
import asyncio
import logging
import sys

log = logging.getLogger("senka.dec19")

DUNGEON_ID = "reishi_crucible"
DUNGEON = ("کوره‌ی ریشی", "Reishi Crucible", 70, 7,
           ("نگهبان کوره", "The Crucible Warden"),
           [("غول مذاب", "Molten Colossus"), ("روح شعله‌ور", "Blazing Spirit"), ("آهنگر سایه", "Shadow Smith")], 18)
DIFFS = ["normal", "hard", "nightmare", "abyss", "legendary"]
DIFF_FA = {"normal": "عادی", "hard": "سخت", "nightmare": "کابوس", "abyss": "ورطه", "legendary": "افسانه‌ای"}
CRUCIBLE_REALM = None     # a location id, or None for "anywhere"
MIX_DAILY_CAP = 5

RELIC_KINDS = 8           # dec15_items.RELICS has 8 kinds, tiers 0..3 (Cracked, Polished, Gilded, Sovereign)
# difficulty index -> (relic tier, how many DIFFERENT kinds, coins)
RECIPES = {0: (0, 3, 5_000), 1: (1, 3, 20_000), 2: (2, 3, 60_000), 3: (3, 3, 150_000), 4: (3, 5, 400_000)}
_installed = False


def relic_id(kind: int, tier: int) -> str:
    return f"it_n15_r{kind}{tier}"


def pick_relics(items: dict, tier: int, kinds: int):
    """Item ids of `kinds` different relic kinds at `tier` that the player owns (one of each), or None when there are not enough."""
    got = [relic_id(k, tier) for k in range(RELIC_KINDS) if int(items.get(relic_id(k, tier), 0) or 0) > 0]
    return got[:kinds] if len(got) >= kinds else None


def have_kinds(items: dict, tier: int) -> int:
    return sum(1 for k in range(RELIC_KINDS) if int(items.get(relic_id(k, tier), 0) or 0) > 0)


def key_id(diff_idx: int) -> str:
    return f"it_k13_{DUNGEON_ID}_{diff_idx}"


def T(ctx, fa, en):
    return fa if ctx.lang == "fa" else en


# ---- data ------------------------------------------------------------------------------------------------------------------------
def _install_dungeon():
    import data_crafting as C
    import data_items as I
    import data_races as R
    from data_weapons import PRICE, RARITIES
    from dec13_patch import key_item
    fa, en, lvl, stages, boss, foes, k = DUNGEON
    if DUNGEON_ID in R.DUNGEONS:
        return
    R.DUNGEONS[DUNGEON_ID] = {"fa": fa, "en": en, "level": lvl, "stages": stages}
    R.DUNGEON_ENEMIES[DUNGEON_ID] = {"race": None, "boss": boss, "enemies": foes}
    for lst in {id(I.DUNGEON_IDS): I.DUNGEON_IDS, id(C.DUNGEON_IDS): C.DUNGEON_IDS}.values():
        if DUNGEON_ID not in lst:
            lst.append(DUNGEON_ID)
    C._KEY_COST_K[DUNGEON_ID] = k
    for i in range(5):
        it = key_item(DUNGEON_ID, fa, en, i, PRICE, RARITIES)
        it["desc_en"] += " Mixed in the Reishi Crucible from relics."
        it["desc_fa"] += " در کوره‌ی ریشی از یادگارها ساخته می‌شود."
        I.ALL[it["_id"]] = it
        I.ITEMS.append(it)


# ---- panel -----------------------------------------------------------------------------------------------------------------------
async def crucible_panel(ctx, arg):
    from i18n import fnum
    from service_economy import inv_get
    from service_player import get_char
    from ui import Out, head, nav
    L = ctx.lang
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"), [nav(ctx)])
    items = (await inv_get(ctx.uid))["items"]
    coins = int(ch.get("coins", 0))
    lines = [T(ctx, "🔥 <b>کوره‌ی ریشی</b>\nکلید دانجن «کوره‌ی ریشی» را فقط از ترکیب یادگارها می‌شود ساخت؛ نه می‌خری، نه در منوی ساخت پیدا می‌شود.\n"
                    "هر سختی چند نوع یادگار <i>متفاوت</i> از یک رده لازم دارد.",
              "🔥 <b>Reishi Crucible</b>\nThe key to the Reishi Crucible dungeon can only be made by mixing relics: it is not sold and not in the craft menu.\n"
              "Each difficulty needs several <i>different</i> relic kinds of one tier."), ""]
    rows = []
    tier_fa = ["ترک‌خورده", "صیقلی", "زرین", "سلطنتی"]
    tier_en = ["Cracked", "Polished", "Gilded", "Sovereign"]
    for i, d in enumerate(DIFFS):
        tier, kinds, cost = RECIPES[i]
        have = have_kinds(items, tier)
        mark = "✅" if have >= kinds and coins >= cost else "❌"
        lines.append(T(ctx, f"{mark} {DIFF_FA[d]}: {fnum(kinds, L)} یادگار {tier_fa[tier]} متفاوت (داری {fnum(have, L)}) + {fnum(cost, L)} 🪙",
                       f"{mark} {d.title()}: {kinds} different {tier_en[tier]} relics (you have {have}) + {cost} 🪙"))
        rows.append([(T(ctx, f"🔥 ترکیب کلید {DIFF_FA[d]}", f"🔥 Mix {d} key"), "crm", str(i))])
    lines.append("")
    lines.append(T(ctx, "یادگارها از دراپ، فروشگاه و صندوق‌ها می‌آیند. هر ترکیب یکی از هر نوع را مصرف می‌کند.",
                   "Relics come from drops, shops and chests. Each mix uses one of each kind."))
    rows.append(nav(ctx, ("crf", "")))
    return Out(head(ctx, "ttl_crf") + "\n".join(lines), rows)


async def crucible_mix(ctx, arg):
    from data_items import ALL
    from data_world import day_id
    from database import bump_counter, col, try_cooldown
    from fmt import nm
    from service_economy import inv_add, inv_get, inv_remove
    try:
        idx = int(arg)
        tier, kinds, cost = RECIPES[idx]
    except (ValueError, KeyError):
        return await crucible_panel(ctx, "")
    if key_id(idx) not in ALL:
        out = await crucible_panel(ctx, "")
        out.alert = T(ctx, "کوره فعلاً در دسترس نیست.", "The Crucible is not available right now.")
        return out
    if await try_cooldown(f"crm:{ctx.uid}", 2):
        out = await crucible_panel(ctx, "")
        out.alert = T(ctx, "⏳ یک لحظه صبر کن.", "⏳ One moment.")
        return out
    items = (await inv_get(ctx.uid))["items"]
    chosen = pick_relics(items, tier, kinds)
    if chosen is None:
        out = await crucible_panel(ctx, "")
        out.alert = T(ctx, "یادگار کافی از انواع متفاوت نداری.", "You do not have enough different relics.")
        return out
    if not await bump_counter(f"crm:{ctx.uid}:{day_id()}", 1, MIX_DAILY_CAP):
        out = await crucible_panel(ctx, "")
        out.alert = T(ctx, "سقف ترکیب امروز پر است.", "Today's mixing limit is reached.")
        return out
    r = await col("characters").update_one({"user_id": ctx.uid, "coins": {"$gte": cost}}, {"$inc": {"coins": -cost}})
    if not getattr(r, "matched_count", r.modified_count):
        out = await crucible_panel(ctx, "")
        out.alert = T(ctx, "سکه‌ی کافی نداری.", "Not enough coins.")
        return out
    taken = []
    for iid in chosen:
        if await inv_remove(ctx.uid, iid, 1):
            taken.append(iid)
            continue
        for back in taken:   # undo: never eat a half-paid mix
            await inv_add(ctx.uid, back, 1, force=True)
        await col("characters").update_one({"user_id": ctx.uid}, {"$inc": {"coins": cost}})
        out = await crucible_panel(ctx, "")
        out.alert = T(ctx, "ترکیب انجام نشد؛ موجودی‌ات را چک کن.", "Mixing failed; check your bag.")
        return out
    await inv_add(ctx.uid, key_id(idx), 1, force=True)
    out = await crucible_panel(ctx, "")
    out.alert = T(ctx, f"🔥 کلید ساخته شد: {nm(key_id(idx), 'fa')}", f"🔥 Key made: {nm(key_id(idx), 'en')}")
    return out


# ---- install ---------------------------------------------------------------------------------------------------------------------
async def _late_install():
    try:
        for _ in range(240):
            if all(m in sys.modules for m in ("scheduler", "handlers_battlerank", "handlers_wheel")):
                break
            await asyncio.sleep(0.5)
        await asyncio.sleep(1.0)
        import ui
        from dec18_patch import _wrap_rows
        reg = ui.REGISTRY
        reg["crc"], reg["crm"] = crucible_panel, crucible_mix
        if "crf" in reg:
            reg["crf"] = _wrap_rows(reg["crf"], "🔥 کوره‌ی ریشی", "🔥 Reishi Crucible", "crc")
        log.info("dec19 panel installed")
    except Exception:
        log.exception("dec19 panel failed; the Crucible panel is off")


def install() -> bool:
    global _installed
    if _installed:
        return False
    _install_dungeon()
    try:
        asyncio.get_running_loop().create_task(_late_install())
    except RuntimeError:
        log.warning("dec19: no running loop; panel not installed")
    _installed = True
    log.info("dec19 installed")
    return True
