"""Telegram Reiatsu Mastery panel, registered through the existing UI registry."""
from i18n import fnum
from ui import Out, action, head, nav
import service_reiatsu as S


@action("irm")
async def reiatsu_mastery(ctx, arg):
    result = await S.upgrade(ctx.uid) if arg == "up" else {"status": "view", "state": await S.get_state(ctx.uid)}
    st = result.get("state")
    if not st or not st.get("path"):
        return Out(alert=ctx.t("rm_locked"))
    if result["status"] not in ("view", "ok"):
        return Out(alert=ctx.t("rm_" + result["status"]))
    path = st["path"]
    nxt = ctx.t("rm_max") if st["next_xp"] is None else ctx.t(
        "rm_next", xp=fnum(st["next_xp"], ctx.lang), coins=fnum(st["cost"], ctx.lang))
    mods = ", ".join(f"{ctx.t('rm_mod_' + k)} +{int(v * 100)}%" for k, v in st["mods"].items()) or "—"
    text = head(ctx, "rm_title") + ctx.t("rm_state", path=ctx.t("rm_path_" + path),
        tier=fnum(st["tier"], ctx.lang), xp=fnum(st["xp"], ctx.lang), mods=mods, next=nxt)
    if result["status"] == "ok":
        text += "\n\n" + ctx.t("rm_ok")
    rows = [] if st["next_xp"] is None else [[(ctx.t("rm_upgrade"), "irm", "up")]]
    return Out(text, rows + [nav(ctx, ("isp", ""))])
