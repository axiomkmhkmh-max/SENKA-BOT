"""Bleach combat-discipline panel."""
from data_bleach_frontier import DISCIPLINES, DISCIPLINE_LEVEL, DISCIPLINE_CHANGE_COST
from service_bleach_frontier import (claim_convergence, choose_discipline, frontier_state, start_rift)
from service_player import get_char
from ui import Out, action, head, nav


@action("bfd")
async def discipline_panel(ctx, arg):
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"))
    fa = ctx.lang == "fa"
    current = ch.get("bleach_discipline")
    lines = [
        head(ctx, "ttl_wrd"),
        ctx.t("bfd_title"),
        ctx.t("bfd_unlock", level=DISCIPLINE_LEVEL),
        ctx.t("bfd_current", name=DISCIPLINES[current]["fa" if fa else "en"] if current in DISCIPLINES else ctx.t("bfd_none")),
        "",
    ]
    rows = []
    for key, spec in DISCIPLINES.items():
        name = spec["fa" if fa else "en"]
        desc = spec["desc_fa" if fa else "desc_en"]
        mark = "✓ " if current == key else ""
        rows.append([(f"{mark}{name} — {desc}", "bfc", key)])
    if current:
        lines.append(ctx.t("bfd_change_cost", cost=DISCIPLINE_CHANGE_COST))
    rows.append(nav(ctx, ("lwv", "")))
    return Out("\n".join(lines), rows)


@action("bfc")
async def discipline_choose(ctx, arg):
    status, data = await choose_discipline(ctx.uid, arg)
    fa = ctx.lang == "fa"
    if status == "ok":
        name = DISCIPLINES[arg]["fa" if fa else "en"]
        msg = ctx.t("bfd_selected", name=name)
        if data.get("cost"):
            msg += ctx.t("bfd_paid", cost=data["cost"])
    elif status == "locked":
        msg = ctx.t("bfd_locked", level=data["level"])
    elif status == "coins":
        msg = ctx.t("bfd_coins", cost=data["cost"])
    elif status == "same":
        msg = ctx.t("bfd_same")
    elif status == "cooldown":
        msg = ctx.t("bfd_wait")
    else:
        msg = ctx.t("bfd_retry")
    out = await discipline_panel(ctx, "")
    out.alert = msg
    return out


@action("bfr")
async def frontier_panel(ctx, arg):
    data = await frontier_state(ctx.uid)
    if not data.get("realms"):
        return Out(ctx.t("not_registered"))
    fa = ctx.lang == "fa"
    lines = [head(ctx, "ttl_wrd"), ctx.t("bfr_title"), ctx.t("bfr_current", name=data["current"]["name_fa" if fa else "name_en"]),
             ctx.t("bfr_current_rank", rank=data["current"]["tier"], points=data["current"]["points"]),
             ctx.t("bfr_current_bonus", dmg=data["current"]["bonus_dmg"], defense=data["current"]["bonus_def"]), ""]
    for realm in data["realms"]:
        name = realm["name_fa" if fa else "name_en"]
        next_line = ctx.t("bfr_max") if realm["next"] is None else ctx.t("bfr_next", points=realm["next"])
        lines.append(f"▪️ <b>{name}</b> — {ctx.t('bfr_rank_points', rank=realm['tier'], points=realm['points'])} · {next_line}")
    lines += ["", ctx.t("bfr_rift_info", runs=2), ctx.t("bfr_convergence_ready" if data["can_converge"] else "bfr_convergence_locked")]
    rows = [[(ctx.t("bfr_rift_button"), "bfrun", "")], [(ctx.t("bfr_convergence_button"), "bfcv", "")],
            [(ctx.t("bfd_menu"), "bfd", "")], nav(ctx, ("lwv", ""))]
    return Out("\\n".join(lines), rows)


@action("bfrun")
async def frontier_rift_start(ctx, arg):
    status, data = await start_rift(ctx.uid, ctx.lang)
    if status == "ok":
        from handlers_combat import battle_panel
        from data_bleach_frontier import RIFT_AFFIXES
        affix = RIFT_AFFIXES[data["affix"]]["fa" if ctx.lang == "fa" else "en"]
        out = await battle_panel(ctx, data["battle"], [])
        out.text = ctx.t("bfr_rift_started", dungeon=data["name_fa" if ctx.lang == "fa" else "name_en"], affix=affix) + "\\n\\n" + out.text
        return out
    messages = {
        "daily": ctx.t("bfr_rift_daily"), "busy": ctx.t("bt_busy"), "level": ctx.t("bfr_rift_locked"),
        "locked": ctx.t("bfr_rift_locked"), "noreg": ctx.t("not_registered"),
    }
    return Out(alert=messages.get(status, ctx.t("bfr_rift_failed")))


@action("bfcv")
async def frontier_convergence_claim(ctx, arg):
    status, data = await claim_convergence(ctx.uid)
    if status == "ok":
        msg = ctx.t("bfr_convergence_success", cost=data["cost"])
    elif status == "locked":
        msg = ctx.t("bfr_convergence_locked")
    elif status == "frontier":
        msg = ctx.t("bfr_convergence_need_realm")
    elif status == "owned":
        msg = ctx.t("bfr_convergence_owned")
    elif status == "coins":
        msg = ctx.t("bfr_convergence_coins", cost=data["cost"])
    else:
        msg = ctx.t("not_registered")
    out = await frontier_panel(ctx, "")
    out.alert = msg
    return out
