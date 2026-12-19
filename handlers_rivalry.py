"""Player rivalry panels and all-time head-to-head leaderboard."""
from html import escape

from i18n import fnum
from service_rivalry import player_rivals, top_rivalries
from ui import Out, action, head, nav


@action("rival")
async def rivalry_panel(ctx, arg):
    rows = await player_rivals(ctx.uid, 10)
    lines = [head(ctx, "ttl_rival") + ("رقابت‌های شخصی تو" if ctx.lang == "fa" else "Your rivalries")]
    if not rows:
        lines.append("هنوز دوئل Ranked ثبت‌شده‌ای برای رقابت‌هایت وجود ندارد." if ctx.lang == "fa"
                     else "No ranked head-to-head rivalries have been recorded for you yet.")
    for i, row in enumerate(rows, 1):
        is_low = int(row["low"]) == int(ctx.uid)
        rival = row.get("name_high" if is_low else "name_low", "?")
        mine = int(row.get("wins_low" if is_low else "wins_high", 0))
        theirs = int(row.get("wins_high" if is_low else "wins_low", 0))
        lines.append(f"{i}. <b>{escape(str(rival))}</b> · {fnum(mine, ctx.lang)}–{fnum(theirs, ctx.lang)} · {fnum(row.get('duels', 0), ctx.lang)} {('دوئل' if ctx.lang == 'fa' else 'duels')}")
    return Out("\n".join(lines), [
        [("🏆 " + ("رقابت‌های برتر" if ctx.lang == "fa" else "Top rivalries"), "rivtop", "")],
        nav(ctx),
    ])


@action("rivtop")
async def rivalry_leaderboard(ctx, arg):
    rows = await top_rivalries(15)
    lines = [head(ctx, "ttl_rival") + ("برترین رقابت‌های جهان" if ctx.lang == "fa" else "World Rivalry Records")]
    if not rows:
        lines.append("هنوز رقابتی ثبت نشده." if ctx.lang == "fa" else "No rivalries recorded yet.")
    for i, row in enumerate(rows, 1):
        lines.append(f"{i}. <b>{escape(str(row.get('name_low', '?')))} vs {escape(str(row.get('name_high', '?')))}</b> · "
                     f"{fnum(row.get('duels', 0), ctx.lang)} · {fnum(row.get('wins_low', 0), ctx.lang)}–{fnum(row.get('wins_high', 0), ctx.lang)}")
    return Out("\n".join(lines), [nav(ctx, ("rival", ""))])
