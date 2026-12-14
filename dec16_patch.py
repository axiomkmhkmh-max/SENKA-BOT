"""Dec 16 fixes (installed by dec12_patch.install, before the handlers are imported).

1. Forge / armour tempering +6..+10: show the Tempering Stone requirement (the message key was missing).
2. Using or selling an item keeps the player on that item's card instead of jumping to bag page 1.
3. Soul Artifact: really posted to each group every drop_art_pity_hours (6), even when the group is quiet.
No player data is changed or reset.
"""
import asyncio
import logging
import time

log = logging.getLogger("senka.dec16")

STONE = "it_t001"
_last_bag: dict = {}  # uid -> "page:filter:sort:rarity" of the item card the player opened last
_tasks: set = set()

TEXT = {
    "fa": {"frg_stone": "🪨 {n} عدد «سنگ آبدیده‌سازی» لازم است (برای +۶ به بالا).",
           "crf_e_stone": "🪨 {n} عدد «سنگ آبدیده‌سازی» لازم است (برای +۶ به بالا)."},
    "en": {"frg_stone": "🪨 You need {n} Tempering Stone(s) (+6 and above).",
           "crf_e_stone": "🪨 You need {n} Tempering Stone(s) (+6 and above)."},
}


def _install_text():
    import i18n
    for lang, table in TEXT.items():
        i18n.LOCALES[lang].update(table)


async def _stone_line(ctx, kind: str) -> str:
    from service_adventure import stones_needed
    from service_economy import inv_get
    from service_player import get_char
    from i18n import fnum
    ch = await get_char(ctx.uid) or {}
    item = ch.get("weapon_id" if kind == "weapon" else "armor_id")
    if not item:
        return ""
    plus = int((ch.get(f"{kind}_plus") or {}).get(item, 0))
    need = stones_needed(plus) if plus < 10 else 0
    if not need:
        return ""
    have = int((await inv_get(ctx.uid))["items"].get(STONE, 0))
    mark, L = ("✅" if have >= need else "❌"), ctx.lang
    if L == "fa":
        return (f"\n\n{mark} 🪨 سنگ آبدیده‌سازی: {fnum(need, L)} لازم — داری {fnum(have, L)}"
                "\n💡 از ماموریت‌های تابلو شانس گرفتنش را داری.")
    return f"\n\n{mark} 🪨 Tempering Stone: need {need}, you have {have}\n💡 Board missions have a chance to give it."


def _with_stones(fn, kind: str):
    async def wrapped(ctx, arg):
        out = await fn(ctx, arg)
        if out is not None and out.text:
            try:
                out.text += await _stone_line(ctx, kind)
            except Exception:
                log.exception("stone line failed")
        return out
    return wrapped


def _remember(fn):
    async def item_view(ctx, arg):
        _, _, back = (arg or "").partition(":")
        if back:
            _last_bag[ctx.uid] = back
        return await fn(ctx, arg)
    return item_view


def _stay(fn):
    async def stay(ctx, arg):
        out = await fn(ctx, arg)
        # only a successful use / sale redraws a panel AND shows an alert; errors are alert-only
        if out is None or not out.text or not out.alert:
            return out
        import ui
        iid = (arg or "").partition(":")[0]
        back = _last_bag.get(ctx.uid, "0:a:r:")
        from service_economy import inv_get
        if (await inv_get(ctx.uid))["items"].get(iid, 0) > 0:
            new = await ui.REGISTRY["iv"](ctx, f"{iid}:{back}")
        else:
            new = await ui.REGISTRY["bag"](ctx, back)  # last copy used: same page of the bag
        new.alert = out.alert
        return new
    return stay


WRAPPERS = {
    "frg": lambda fn: _with_stones(fn, "weapon"),
    "crv": lambda fn: _with_stones(fn, "armor"),
    "crt": lambda fn: _with_stones(fn, "armor"),
    "iv": _remember,
    "us": _stay,
    "sl": _stay,
}


def _install_actions():
    import ui
    cls = type(ui.REGISTRY)
    if cls is dict:
        raise RuntimeError("ui.REGISTRY cannot be hooked (dec15 pager is not installed)")
    original = cls.__setitem__

    def setitem(self, code, fn):
        wrap = WRAPPERS.get(code)
        if wrap and not getattr(fn, "_dec16", False):
            fn = wrap(fn)
            fn._dec16 = True
        original(self, code, fn)

    cls.__setitem__ = setitem
    for code in WRAPPERS:  # anything registered before this patch
        if code in ui.REGISTRY:
            ui.REGISTRY[code] = ui.REGISTRY[code]


async def post_due_artifacts(bot) -> int:
    """Post a Soul Artifact in every group whose last one is older than drop_art_pity_hours."""
    from database import game_settings
    from handlers_drops import send_drop
    from service_drops import drop_create
    from service_pace import bulk_slot
    from service_world import broadcast_groups, group_doc
    st = await game_settings()
    if not st["drop_enabled"]:
        return 0
    gap = float(st.get("drop_art_pity_hours", 6)) * 3600
    sent = 0
    for g in await broadcast_groups(300):
        try:
            doc_g = await group_doc(g["chat_id"])
            if doc_g.get("drops_off") or doc_g.get("blocked") or time.time() - doc_g.get("last_art_drop", 0) < gap:
                continue
            doc = await drop_create(g["chat_id"], kind="art")
            if doc and await send_drop(bot, g["chat_id"], doc):
                sent += 1
            await bulk_slot()
        except Exception:
            log.exception("timed artifact failed for %s", g.get("chat_id"))
    return sent


def _install_artifact_timer():
    """scheduler does `from service_drops import expire_drops`, so wrap it before the scheduler is imported."""
    import sys

    import service_drops
    original = service_drops.expire_drops

    async def expire_drops():
        out = await original()
        try:
            from database import try_cooldown
            import webapi
            bot = getattr(webapi, "BOT", None)
            if bot and not await try_cooldown("art_timer_scan", 300):
                task = asyncio.ensure_future(post_due_artifacts(bot))  # background: the tick is not held up
                _tasks.add(task)
                task.add_done_callback(_tasks.discard)
        except Exception:
            log.exception("artifact timer failed")
        return out

    service_drops.expire_drops = expire_drops
    if "scheduler" in sys.modules:
        sys.modules["scheduler"].expire_drops = expire_drops


def install() -> bool:
    ok = True
    for name, fn in (("text", _install_text), ("actions", _install_actions), ("artifact timer", _install_artifact_timer)):
        try:
            fn()
            log.info("dec16: %s installed", name)
        except Exception:
            ok = False
            log.exception("dec16: %s failed; the rest still installs", name)
    return ok
