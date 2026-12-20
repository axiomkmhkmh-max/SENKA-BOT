"""Bleach combat-discipline panel."""
from data_bleach_frontier import DISCIPLINES, DISCIPLINE_LEVEL, DISCIPLINE_CHANGE_COST
from service_bleach_frontier import choose_discipline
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
