"""Dec 16 fixes: forge/temper panels list what is missing, item use keeps the item panel, Soul Artifact every 6h."""
import logging
import time

log = logging.getLogger("senka.dec16")
STONE = "it_t001"
ART_TTL = 3600           # a scheduled artifact waits one hour for a claimer
_last_back: dict = {}    # (uid, item id) -> bag position the item card was opened from
_installed = False


def _fa(ctx):
    return ctx.lang == "fa"


def _line(ctx, label, need, have):
    from i18n import fnum
    mark = "✅" if have >= need else "❌"
    own = "داری" if _fa(ctx) else "you have"
    return f"{mark} {label}: {fnum(need, ctx.lang)} ({own} {fnum(have, ctx.lang)})"


def _missing_alert(ctx, missing):
    head = "کم داری: " if _fa(ctx) else "Missing: "
    return (head + "، ".join(missing))[:190]


def _stone_help(ctx):
    return ("💎 سنگ آبدیده از باس سطح، فروشگاه نخبگان و جک‌پات رول به دست میاد."
            if _fa(ctx) else "💎 Tempering Stones come from level bosses, the elite shop and roll jackpots.")


# ---- forge ----------------------------------------------------------------------------------------
async def _forge_needs(ctx, ch, wid, plus):
    from data_crafting import forge_value
    from data_items import ALL
    from i18n import fnum
    from service_adventure import stones_needed
    from service_economy import forge_cost, inv_get
    items = (await inv_get(ctx.uid))["items"]
    coins, mats = forge_cost(wid, plus)
    points = sum(q * forge_value(ALL[i]["rarity"]) for i, q in items.items()
                 if q > 0 and ALL.get(i, {}).get("category") == "material")
    fa = _fa(ctx)
    rows = [("سکه 🪙" if fa else "Coins 🪙", coins, int(ch.get("coins", 0))),
            ("امتیاز مواد 🧱" if fa else "Material points 🧱", mats, points)]
    stones = stones_needed(plus)
    if stones:
        rows.append(("سنگ آبدیده 💎" if fa else "Tempering Stone 💎", stones, int(items.get(STONE, 0))))
    lines = ["\n" + ("📋 <b>لازم برای این ضربه:</b>" if fa else "📋 <b>Needed for this strike:</b>")]
    lines += [_line(ctx, *r) for r in rows]
    lines.append("<i>" + ("هر ماده: معمولی/غیرمعمول ۱، نادر/حماسی ۲، افسانه‌ای/اساطیری ۳ امتیاز. ارزون‌ترها اول مصرف می‌شن."
                          if fa else "Each material: Common/Uncommon 1, Rare/Epic 2, Legendary/Mythic 3 points. Cheapest go first.") + "</i>")
    if stones:
        lines.append(_stone_help(ctx))
    missing = [f"{label} ×{fnum(need - have, ctx.lang)}" for label, need, have in rows if have < need]
    return "\n".join(lines), missing


def _wrap_forge(orig):
    async def forge_panel(ctx, arg):
        from data_items import ALL
        from service_player import get_char
        ch = await get_char(ctx.uid)
        wid = ch.get("weapon_id")
        if wid not in ALL:
            return await orig(ctx, arg)
        plus = (ch.get("weapon_plus") or {}).get(wid, 0)
        missing = []
        if arg == "go" and plus < 10:
            _, missing = await _forge_needs(ctx, ch, wid, plus)
        out = await orig(ctx, "" if missing else arg)
        if missing:
            out.alert = _missing_alert(ctx, missing)
        ch = await get_char(ctx.uid)
        plus = (ch.get("weapon_plus") or {}).get(wid, 0)
        if plus < 10:
            text, _ = await _forge_needs(ctx, ch, wid, plus)
            out.text += text
        return out
    return forge_panel


# ---- armour tempering ----------------------------------------------------------------------------
async def _temper_state(ctx):
    """(char, armour id, plus, settings, recipe or None when there is nothing to temper)."""
    from data_crafting import temper_recipe
    from data_items import ALL
    from database import game_settings
    from service_player import get_char
    ch = await get_char(ctx.uid)
    st = await game_settings()
    aid = ch.get("armor_id")
    plus = (ch.get("armor_plus") or {}).get(aid, 0) if aid else 0
    if aid not in ALL or plus >= int(st["temper_max"]):
        return ch, aid, plus, st, None
    return ch, aid, plus, st, temper_recipe(plus, ALL[aid])


async def _temper_missing(ctx, ch, plus, st, r):
    from data_items import ALL
    from data_crafting import plan_inputs
    from i18n import fnum
    from service_adventure import stones_needed
    from service_crafting import scaled_coins
    from service_economy import inv_get
    items = (await inv_get(ctx.uid))["items"]
    coins, have = scaled_coins(r, st), int(ch.get("coins", 0))
    stones, own = stones_needed(plus), int(items.get(STONE, 0))
    fa, missing = _fa(ctx), []
    if plan_inputs(r["in"], items, ALL) is None:
        missing.append("مواد ساخت" if fa else "materials")
    if have < coins:
        missing.append(f"🪙 ×{fnum(coins - have, ctx.lang)}")
    if own < stones:
        missing.append(("سنگ آبدیده" if fa else "Tempering Stone") + f" ×{fnum(stones - own, ctx.lang)}")
    return missing, items, coins, have, stones, own


async def temper_view(ctx, arg):
    from data_items import ALL
    from fmt import nm
    from handlers_world import _req_lines
    from i18n import fnum
    from ui import Out, head, nav
    ch, aid, plus, st, r = await _temper_state(ctx)
    L = ctx.lang
    if aid not in ALL:
        return Out(head(ctx, "ttl_crf") + ctx.t("tmp_none"), [nav(ctx, ("crf", ""))])
    if r is None:
        return Out(head(ctx, "ttl_crf") + ctx.t("tmp_max", item=nm(aid, L), plus=fnum(plus, L)), [nav(ctx, ("crf", ""))])
    _, items, coins, have, stones, own = await _temper_missing(ctx, ch, plus, st, r)
    fa = _fa(ctx)
    lines = [head(ctx, "ttl_crf") + ctx.t("tmp_body", item=nm(aid, L), plus=fnum(plus, L), nxt=fnum(plus + 1, L),
                                          pct=fnum(round(float(st["temper_def_pct"]) * 100), L), chance=fnum(r["chance"], L))]
    lines += _req_lines(ctx, r["in"], items)
    lines.append(_line(ctx, "سکه 🪙" if fa else "Coins 🪙", coins, have))
    if stones:
        lines.append(_line(ctx, "سنگ آبدیده 💎" if fa else "Tempering Stone 💎", stones, own))
        lines.append(_stone_help(ctx))
    return Out("\n".join(lines), [[(ctx.t("b_temper"), "crt", "")], nav(ctx, ("crf", ""))])


async def temper_do(ctx, arg):
    from i18n import fnum
    from service_crafting import temper
    ch, aid, plus, st, r = await _temper_state(ctx)
    if r is not None:
        missing = (await _temper_missing(ctx, ch, plus, st, r))[0]
        if missing:
            out = await temper_view(ctx, "")
            out.alert = _missing_alert(ctx, missing)
            return out
    res, data = await temper(ctx.uid)
    out = await temper_view(ctx, "")
    if res in ("ok", "fail"):
        out.alert = ctx.t("tmp_" + res, n=fnum(data, ctx.lang))
    elif res == "wait":
        out.alert = "یه لحظه صبر کن." if _fa(ctx) else "Wait a moment."
    elif res == "max":
        out.alert = "به آخرین سطح رسیده." if _fa(ctx) else "Already at the maximum."
    else:
        out.alert = "انجام نشد؛ موجودیت رو چک کن." if _fa(ctx) else "Failed; check your bag."
    return out


# ---- keep the item panel after using / equipping / selling ---------------------------------------
def _wrap_view(orig):
    async def item_view(ctx, arg):
        iid, _, back = (arg or "").partition(":")
        if len(_last_back) > 5000:
            _last_back.clear()
        _last_back[(ctx.uid, iid)] = back or "0:a:r:"
        return await orig(ctx, arg)
    return item_view


def _wrap_stay(orig):
    async def stay(ctx, arg):
        out = await orig(ctx, arg)
        # only a successful action repaints the bag with a popup; errors and other panels stay as they are
        if not (out.alert and out.rows and any(b[1] == "bag" for row in out.rows for b in row)):
            return out
        import ui
        back = _last_back.get((ctx.uid, arg), "0:a:r:")
        from service_economy import inv_get
        if (await inv_get(ctx.uid))["items"].get(arg, 0) > 0:
            new = await ui.REGISTRY["iv"](ctx, f"{arg}:{back}")
        else:
            new = await ui.REGISTRY["bag"](ctx, back)
        new.alert = out.alert
        return new
    return stay


# ---- a Soul Artifact in every group, every 6 hours -----------------------------------------------
async def art_tick(bot):
    """Runs from the scheduler (every 5 minutes through its own cooldown). Dec 14 audit: it now logs one line per run that had
    due groups (how many groups, how many were due, how many got an artifact, how many found none free), so a silent run is visible
    in the Railway log. The usual silent cause is `no_free_artifact`: every artifact copy is held or already on another drop."""
    try:
        from database import col, game_settings, try_cooldown
        from handlers_drops import send_drop
        from service_drops import drop_create
        from service_pace import bulk_slot
        from service_world import broadcast_groups, group_doc
        if await try_cooldown("dec16_art", 300):
            return
        st = await game_settings()
        period = int(float(st.get("drop_art_pity_hours", 6)) * 3600)
        if not st["drop_enabled"] or period <= 0:
            log.info("6h artifact tick skipped: drop_enabled=%s period=%s", st.get("drop_enabled"), period)
            return
        groups = await broadcast_groups(1000)
        due = made = none_free = send_failed = 0
        for g in groups:
            cid = g["chat_id"]
            gd = await group_doc(cid)
            if gd.get("drops_off") or time.time() - gd.get("last_art_drop", 0) < period:
                continue
            due += 1
            if await try_cooldown(f"artforce:{cid}", 900):
                continue
            doc = await drop_create(cid, kind="art")
            if not doc:  # every artifact copy is taken right now
                none_free += 1
                continue
            doc["end_at"] = doc["created_at"] + ART_TTL
            await col("drops").update_one({"_id": doc["_id"]}, {"$set": {"end_at": doc["end_at"]}})
            if await send_drop(bot, cid, doc):
                made += 1
            else:
                send_failed += 1
            await bulk_slot()
        if due or not groups:
            log.info("6h artifact tick: groups=%s due=%s posted=%s no_free_artifact=%s send_failed=%s", len(groups), due, made, none_free, send_failed)
    except Exception:
        log.exception("6h artifact tick failed")


def install():
    """Every replacement is installed on its own, so one missing registry code can no longer switch the whole pack off."""
    global _installed
    if _installed:
        return
    import handlers_items  # noqa: F401
    import handlers_world  # noqa: F401
    import ui
    reg = ui.REGISTRY
    done, failed = [], []

    def put(code, fn=None, wrap=None):
        try:
            reg[code] = wrap(reg[code]) if wrap else fn
            done.append(code)
        except Exception:
            failed.append(code)
            log.exception("dec16: could not install %s", code)

    put("frg", wrap=_wrap_forge)
    put("crv", fn=temper_view)
    put("crt", fn=temper_do)
    put("iv", wrap=_wrap_view)
    for code in ("us", "eq", "sl"):
        put(code, wrap=_wrap_stay)
    _installed = True
    log.info("dec16 fixes installed: %s%s", ",".join(done), (" | FAILED: " + ",".join(failed)) if failed else "")
