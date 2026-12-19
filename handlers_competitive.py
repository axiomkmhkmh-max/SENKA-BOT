"""Player-facing hunter contract board and acceptance actions."""
from html import escape

from service_competitive import CONTRACTS, accept_contract, contract_board
from ui import Out, action, head, nav


@action("hc")
async def hunter_contracts(ctx, arg):
    rows = await contract_board(ctx.uid)
    lines = [head(ctx, "ttl_bty"), ("قراردادهای روزانهٔ شکارچیان" if ctx.lang == "fa" else "Daily hunter contracts")]
    buttons = []
    for row in rows:
        fa = ctx.lang == "fa"
        title = row["title_fa"] if fa else row["title_en"]
        status = row.get("status", "available")
        progress = int(row.get("progress", 0))
        goal = int(row.get("goal", 0))
        if status == "completed":
            state = "تکمیل شد" if fa else "Completed"
        elif status == "active":
            state = "در حال انجام" if fa else "In progress"
        else:
            state = "آمادهٔ پذیرش" if fa else "Available"
        lines.append(f"\n<b>{escape(title)}</b>\n{progress}/{goal} · {state} · +{row['reward']} 🪙")
        if status == "available":
            buttons.append((("پذیرش" if fa else "Accept") + f" · {title}", "hca", row["contract"]))
    return Out("\n".join(lines), ([buttons] if buttons else []) + [nav(ctx, ("bty", ""))])


@action("hca")
async def hunter_contract_accept(ctx, arg):
    result = await accept_contract(ctx.uid, arg)
    if result == "unknown":
        return Out(alert="قرارداد نامعتبر است / Invalid contract.")
    if result == "already":
        return Out(alert="این قرارداد را قبلاً پذیرفته‌ای / Already accepted.")
    out = await hunter_contracts(ctx, "")
    out.alert = "قرارداد پذیرفته شد / Contract accepted."
    return out


@action("os")
async def organization_season_panel(ctx, arg):
    from service_competitive import org_season_board, utc_month
    season = utc_month()
    rows = await org_season_board(10, season)
    fa = ctx.lang == "fa"
    title = "فصل سازمان‌ها" if fa else "Organization Season"
    lines = [head(ctx, "ttl_gld") + f"<b>{title}</b> · {season}"]
    if not rows:
        lines.append("هنوز امتیازی در این فصل ثبت نشده." if fa else "No points have been recorded this season yet.")
    for i, row in enumerate(rows, 1):
        name = row.get("name_fa" if fa else "name_en") or row.get("guild_id", "—")
        lines.append(f"{i}. <b>{escape(str(name))}</b> · {int(row.get('points', 0))} pts")
    lines.append("\\n" + ("امتیازها از فعالیت واقعی سازمان در جنگ قلمرو و کمک‌های خزانه ثبت می‌شوند. جوایز سه رتبهٔ اول پس از پایان ماه به خزانهٔ سازمان واریز می‌شود."
                              if fa else "Points come from real organization activity: territory warfare and treasury contributions. Top-three rewards are deposited into the organization bank after month-end."))
    return Out("\\n".join(lines), [nav(ctx, ("gld", ""))])
