"""Race Awakening panel (بیداری نژاد): rules in data_awaken.py, service in service_awaken.py."""
from data_awaken import AWAKEN_MAX, PATHS, awaken_stage, desc, title
from data_items import ALL
from data_races import RACES
from data_weapons import RARITIES, RARITY_ICON
from i18n import fnum
from service_awaken import _evo_done, start, status
from ui import Out, action, head, nav


def _T(ctx, fa, en):
    return fa if ctx.lang == "fa" else en


@action("awk")
async def awaken_panel(ctx, arg):
    ch, nxt, plan, _ = await status(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"))
    L = ctx.lang
    race = ch["race"]
    cur = awaken_stage(ch)
    rname = RACES[race]["name_fa" if L == "fa" else "name_en"]
    lines = [_T(ctx, f"🌌 <b>بیداری نژاد — {rname}</b>\nراهِ پس از آخرین تکامل: سه بیداری، هر کدام با آزمونی بسیار سخت‌تر از تکامل.",
                f"🌌 <b>Race Awakening — {rname}</b>\nThe road past the last evolution: three awakenings, each with a trial far harder than evolution.")]
    for i in range(AWAKEN_MAX):
        mark = "✅" if i < cur else "▶️" if i == cur else "🔒"
        lines.append(f"{mark} <b>{title(race, i + 1, L)}</b> — {desc(race, i + 1, L)}")
    rows = []
    if not _evo_done(ch):
        lines.append(_T(ctx, "\n🔒 اول باید تکامل نژادت را کامل کنی.", "\n🔒 Finish your whole evolution path first."))
    elif not nxt:
        lines.append(_T(ctx, "\n👑 هر سه بیداری را گرفته‌ای.", "\n👑 You hold all three awakenings."))
    else:
        stage, gate, coins, n, tier = nxt
        have_items = bool(plan)
        lines.append(_T(ctx, f"\n<b>بیداری بعدی: {title(race, stage, L)}</b>\n"
                             f"{'✅' if ch['level'] >= gate else '▫️'} سطح {fnum(ch['level'], L)}/{fnum(gate, L)}\n"
                             f"{'✅' if ch.get('coins', 0) >= coins else '▫️'} 🪙 {fnum(coins, L)}\n"
                             f"{'✅' if have_items else '▫️'} یادگار تکامل {RARITY_ICON[RARITIES[tier]]}+ ×{fnum(n, L)}\n"
                             "فقط پیروزی در آزمون سکه و یادگارها را مصرف می‌کند.",
                        f"\n<b>Next: {title(race, stage, L)}</b>\n"
                        f"{'✅' if ch['level'] >= gate else '▫️'} Level {ch['level']}/{gate}\n"
                        f"{'✅' if ch.get('coins', 0) >= coins else '▫️'} 🪙 {fnum(coins, L)}\n"
                        f"{'✅' if have_items else '▫️'} Evolution relics {RARITY_ICON[RARITIES[tier]]}+ ×{n}\n"
                        "Only winning the trial spends the coins and relics."))
        if ch["level"] >= gate and ch.get("coins", 0) >= coins and have_items:
            rows.append([(_T(ctx, "🌌 شروع آزمون بیداری", "🌌 Begin the awakening trial"), "awkgo", "")])
    rows.append(nav(ctx, ("rpath", "")))
    return Out(head(ctx, "ttl_race_path") + "\n".join(lines), rows)


@action("awkgo")
async def awaken_go(ctx, arg):
    res, data = await start(ctx.uid, ctx.lang)
    if res != "ok":
        msg = {"evo": _T(ctx, "اول تکاملت را کامل کن.", "Finish your evolution first."),
               "max": _T(ctx, "چیزی بالاتر نمانده.", "Nothing higher remains."),
               "level": _T(ctx, f"سطح {data} لازم است.", f"Level {data} is required."),
               "coins": _T(ctx, "سکه کافی نداری.", "Not enough coins."),
               "items": _T(ctx, f"{data} یادگار تکامل با نایابی لازم نیاز داری.", f"You need {data} evolution relics of the required rarity."),
               "busy": _T(ctx, "اول نبردت را تمام کن.", "Finish your fight first."),
               "wait": _T(ctx, "آهسته‌تر.", "Slow down.")}.get(res, "…")
        return Out(alert=msg)
    from handlers_combat import battle_panel
    return await battle_panel(ctx, data, [])
