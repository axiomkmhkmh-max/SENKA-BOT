"""Public panels for the existing Gotei Trial tournament engine."""
from service_tournament import current, status_text, top_text
from ui import Out, action, head, nav


@action("tour")
async def tournament_panel(ctx, arg):
    doc = await current()
    if not doc:
        empty = "در حال حاضر تورنمنتی فعال یا ثبت‌شده نیست." if ctx.lang == "fa" else "There is no active or recorded tournament."
        return Out(head(ctx, "ttl_tour") + empty, [nav(ctx)])
    status = await status_text()
    if ctx.lang == "fa":
        guide = ("\n\n<b>ورود به رقابت</b>\nدر بازه‌ی تمرین، دوئل‌های Ranked امتیاز تورنمنت می‌سازند. "
                 "براکت پس از پایان تمرین توسط مدیر آغاز می‌شود. تمام شرکت‌کنندگان در براکت کیت یکسان دارند.")
    else:
        guide = ("\n\n<b>How to compete</b>\nRanked duels during the training window earn tournament points. "
                 "The admin starts the bracket after training ends. Every bracket fighter uses the same standard kit.")
    return Out(head(ctx, "ttl_tour") + status + guide,
               [[("📊 " + ("جدول امتیاز" if ctx.lang == "fa" else "Standings"), "tourtop", "")],
                [("🔄 " + ("بروزرسانی" if ctx.lang == "fa" else "Refresh"), "tour", "")],
                nav(ctx)])


@action("tourtop")
async def tournament_standings(ctx, arg):
    text = await top_text(20)
    return Out(head(ctx, "ttl_tour") + text, [
        [("🔄 " + ("بروزرسانی" if ctx.lang == "fa" else "Refresh"), "tourtop", "")],
        nav(ctx, ("tour", "")),
    ])
