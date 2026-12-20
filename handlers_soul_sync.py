"""Soul Synchronization panel and Zanpakuto navigation hook."""
from data_zanpakuto import BLADE_STAGES
from i18n import bar, fnum
from service_player import get_char
from service_soul_sync import SYNC_THRESHOLDS, TIER_NAMES, awaken_blade, sync_state
from ui import Out, action, nav


@action("syn")
async def soul_sync_panel(ctx, arg):
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"), [nav(ctx)])
    if ch.get("race") not in ("shinigami", "visored"):
        return Out(ctx.t("sync_race"), [nav(ctx)])
    state = sync_state(ch)
    bid = state["blade_id"]
    if not bid or bid not in BLADE_STAGES:
        return Out(ctx.t("sync_no_blade"), [nav(ctx, ("znp", ""))])
    blade = BLADE_STAGES[bid]["shikai"][0 if ctx.lang == "fa" else 1]
    tier = state["tier"]
    tier_name = TIER_NAMES[tier][1 if ctx.lang == "fa" else 0]
    if tier >= 5:
        progress = "██████████ 100%"
        next_line = ctx.t("sync_complete")
    else:
        progress = bar(state["xp"] - SYNC_THRESHOLDS[tier],
                       SYNC_THRESHOLDS[tier + 1] - SYNC_THRESHOLDS[tier], 10)
        next_line = ctx.t("sync_progress", current=fnum(state["xp"], ctx.lang),
                          target=fnum(state["next_xp"], ctx.lang))
    hidden = ctx.t("sync_hidden_open" if tier >= 3 else "sync_hidden_locked")
    final = ctx.t("sync_final_open" if tier >= 5 else "sync_final_locked")
    body = ctx.t("sync_body", blade=blade, tier_name=tier_name, tier=tier,
                 progress=progress, next_line=next_line, hidden=hidden, final=final)
    if state.get("awakened"):
        body += "\n" + ctx.t("sync_awakened")
    rows = []
    if tier >= 5 and not state.get("awakened") and (ch.get("zanpakuto") or {}).get("bankai") and int(ch.get("level", 0)) >= 80:
        rows.append([(ctx.t("sync_awaken_button"), "synaw", "")])
    rows.append(nav(ctx, ("znp", "")))
    return Out(body, rows)


@action("synaw")
async def soul_sync_awaken(ctx, arg):
    status = await awaken_blade(ctx.uid)
    if status == "ok":
        return await soul_sync_panel(ctx, "")
    keys = {"race": "sync_awaken_race", "locked": "sync_awaken_locked",
            "sync": "sync_awaken_sync", "already": "sync_awakened"}
    return Out(ctx.t(keys.get(status, "sync_awaken_locked")), [nav(ctx, ("syn", ""))])
