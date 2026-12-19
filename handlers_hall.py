"""Player-facing Hall of Fame panels."""
from html import escape

from i18n import fnum
from service_hall import CATEGORIES, top_records
from ui import Out, action, head, nav


LABELS = {
    "season": ("قهرمانان فصل", "Season champions"),
    "pvp": ("رکوردداران PvP", "PvP records"),
    "tournament": ("قهرمانان تورنمنت", "Tournament champions"),
    "bounty": ("شکارچیان جایزه‌بگیر", "Bounty hunters"),
    "organization": ("سازمان‌های برتر", "Top organizations"),
    "rivalry": ("رقابت‌های تاریخی", "Historic rivalries"),
}


@action("hof")
async def hall_home(ctx, arg):
    rows = [
        [(LABELS["season"][0 if ctx.lang == "fa" else 1], "hofc", "season"),
         (LABELS["pvp"][0 if ctx.lang == "fa" else 1], "hofc", "pvp")],
        [(LABELS["tournament"][0 if ctx.lang == "fa" else 1], "hofc", "tournament"),
         (LABELS["bounty"][0 if ctx.lang == "fa" else 1], "hofc", "bounty")],
        [(LABELS["organization"][0 if ctx.lang == "fa" else 1], "hofc", "organization"),
         (LABELS["rivalry"][0 if ctx.lang == "fa" else 1], "hofc", "rivalry")],
        nav(ctx),
    ]
    title = "تالار افتخارات SENKA" if ctx.lang == "fa" else "SENKA Hall of Fame"
    desc = ("رکوردهای ماندگار فصل‌ها، دوئل‌ها، رقابت‌های شخصی، تورنمنت‌ها، شکارچیان و سازمان‌ها."
            if ctx.lang == "fa" else
            "Permanent records from seasons, head-to-head rivalries, tournaments, bounty hunters and organizations.")
    return Out(head(ctx, "ttl_hof") + title + "\n" + desc, rows)


@action("hofc")
async def hall_category(ctx, arg):
    if arg not in CATEGORIES:
        return await hall_home(ctx, "")
    rows = await top_records(arg, 15)
    title = LABELS[arg][0 if ctx.lang == "fa" else 1]
    lines = [head(ctx, "ttl_hof") + f"<b>{escape(title)}</b>"]
    if not rows:
        lines.append("هنوز رکوردی ثبت نشده." if ctx.lang == "fa" else "No records have been recorded yet.")
    for i, row in enumerate(rows, 1):
        name = escape(str(row.get("name") or row.get("guild_name") or "?"))
        value = fnum(int(row.get("value", 0)), ctx.lang)
        label = row.get("title_fa" if ctx.lang == "fa" else "title_en") or title
        lines.append(f"{i}. <b>{name}</b> — {escape(str(label))} · {value}")
    return Out("\n".join(lines), [
        [(LABELS["season"][0 if ctx.lang == "fa" else 1], "hofc", "season"),
         (LABELS["pvp"][0 if ctx.lang == "fa" else 1], "hofc", "pvp")],
        [(LABELS["tournament"][0 if ctx.lang == "fa" else 1], "hofc", "tournament"),
         (LABELS["bounty"][0 if ctx.lang == "fa" else 1], "hofc", "bounty")],
        [(LABELS["organization"][0 if ctx.lang == "fa" else 1], "hofc", "organization"),
         (LABELS["rivalry"][0 if ctx.lang == "fa" else 1], "hofc", "rivalry")],
        nav(ctx, ("hof", "")),
    ])
