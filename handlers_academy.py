"""Shinigami Academy (acd), Hollow Hunt (hnt / hntg) and the Captain stipend (cpt). Formulas live in data_academy."""
from data_academy import (CAPTAIN_STIPEND_CAP, HUNT_DAILY_CAP, HUNT_TIERS, TRAIN_DAILY_CAP, captain_stipend,
                          hunt_reward, train_xp)
from data_world import day_id
from database import bump_counter
from service_player import add_coins, add_xp, get_char, spend_energy
from ui import SEP, Out, action, nav


def _T(ctx, fa, en):
    return fa if ctx.lang == "fa" else en


def _head(ctx, fa, en):
    return f"⚔️ <b>𝖲𝖤𝖭𝖪𝖠</b> | <b>{_T(ctx, fa, en)}</b>\n{SEP}\n"


@action("acd")
async def academy(ctx, arg):
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"))
    text = _head(ctx, "🥋 آکادمی شینیگامی", "🥋 Shinigami Academy") + _T(
        ctx, f"تمرین رایگان: +{train_xp(ch['level'])} تجربه. روزانه تا {TRAIN_DAILY_CAP} بار.",
        f"Free training: +{train_xp(ch['level'])} XP. Up to {TRAIN_DAILY_CAP} a day.")
    return Out(text, [[(_T(ctx, "🥋 تمرین", "🥋 Train"), "acdt", "")], nav(ctx, ("mg", "grow"))])


@action("acdt")
async def academy_train(ctx, arg):
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"))
    if not await bump_counter(f"acd:{ctx.uid}:{day_id()}", 1, TRAIN_DAILY_CAP):
        return Out(alert=_T(ctx, "⏳ تمرین‌های امروزت تمام شد.", "⏳ You used today's training."))
    xp = train_xp(ch["level"])
    await add_xp(ctx.uid, xp, "academy")
    return Out(alert=_T(ctx, f"🥋 +{xp} تجربه", f"🥋 +{xp} XP"))


@action("hnt")
async def hunt_menu(ctx, arg):
    rows = []
    for tier, t in HUNT_TIERS.items():
        rows.append([(f"{_T(ctx, t['fa'], t['en'])} · ⚡{t['energy']}", "hntg", tier)])
    rows.append(nav(ctx, ("mg", "grow")))
    text = _head(ctx, "👹 شکار هالوها", "👹 Hollow Hunt") + _T(
        ctx, f"هر شکار انرژی می‌خواد و روزانه تا {HUNT_DAILY_CAP} شکار داری.",
        f"Each hunt costs energy. You get up to {HUNT_DAILY_CAP} hunts a day.")
    return Out(text, rows)


@action("hntg")
async def hunt_go(ctx, arg):
    if arg not in HUNT_TIERS:
        return Out(alert=_T(ctx, "⚠️ این شکار پیدا نشد.", "⚠️ Unknown hunt."))
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"))
    if not await bump_counter(f"hnt:{ctx.uid}:{day_id()}", 1, HUNT_DAILY_CAP):
        return Out(alert=_T(ctx, "⏳ شکارهای امروزت تمام شد.", "⏳ You used today's hunts."))
    ok, _cur, _nxt = await spend_energy(ctx.uid, HUNT_TIERS[arg]["energy"])
    if not ok:
        return Out(alert=_T(ctx, "⚡ انرژی کافی نداری.", "⚡ Not enough energy."))
    coins, xp = hunt_reward(arg, ch["level"])
    await add_coins(ctx.uid, coins, "hunt")
    await add_xp(ctx.uid, xp, "hunt")
    return Out(alert=_T(ctx, f"👹 +{coins} سکه، +{xp} تجربه", f"👹 +{coins} coins, +{xp} XP"))


@action("cpt")
async def captain_claim(ctx, arg):
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"))
    if not ch.get("division"):
        return Out(alert=_T(ctx, "🎖 اول باید دیویژن انتخاب کنی.", "🎖 Pick a division first."))
    if not await bump_counter(f"cpt:{ctx.uid}:{day_id()}", 1, CAPTAIN_STIPEND_CAP):
        return Out(alert=_T(ctx, "🎖 پاداش امروزت گرفته شده.", "🎖 You already claimed today."))
    coins = captain_stipend(ch["level"])
    await add_coins(ctx.uid, coins, "captain")
    return Out(alert=_T(ctx, f"🎖 +{coins} سکه", f"🎖 +{coins} coins"))
