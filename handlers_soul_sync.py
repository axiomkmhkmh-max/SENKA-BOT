"""Soul Synchronization panel and Zanpakuto navigation hook."""
from data_zanpakuto import BLADE_STAGES
from i18n import bar, fnum
from service_player import get_char
from service_soul_sync import SYNC_THRESHOLDS, TIER_NAMES, sync_state
from ui import Out, action, nav


@action("syn")
async def soul_sync_panel(ctx, arg):
    ch = await get_char(ctx.uid)
    if not ch:
        return Out(ctx.t("not_registered"), [nav(ctx)])
    if ch.get("race") not in ("shinigami", "visored"):
        return Out("این مسیر فقط برای شینیگامی و ویزورد است." if ctx.lang == "fa" else
                   "Soul Synchronization is available to Shinigami and Visored only.", [nav(ctx)])
    state = sync_state(ch)
    bid = state["blade_id"]
    if not bid or bid not in BLADE_STAGES:
        return Out("ابتدا یک زانپاکتو انتخاب کن." if ctx.lang == "fa" else
                   "Choose a Zanpakuto first.", [nav(ctx, ("znp", ""))])
    blade = BLADE_STAGES[bid]["shikai"][0 if ctx.lang == "fa" else 1]
    tier = state["tier"]
    tier_name = TIER_NAMES[tier][1 if ctx.lang == "fa" else 0]
    if tier >= 5:
        progress = "██████████ 100%"
        next_line = "به همگامی کامل رسیده‌ای." if ctx.lang == "fa" else "Perfect synchronization reached."
    else:
        progress = bar(state["xp"] - SYNC_THRESHOLDS[tier],
                       SYNC_THRESHOLDS[tier + 1] - SYNC_THRESHOLDS[tier], 10)
        next_line = (f"پیشرفت تا مرحله بعد: {fnum(state['xp'], ctx.lang)}/{fnum(state['next_xp'], ctx.lang)}"
                     if ctx.lang == "fa" else
                     f"Progress to next tier: {fnum(state['xp'], ctx.lang)}/{fnum(state['next_xp'], ctx.lang)}")
    if ctx.lang == "fa":
        body = (f"⚔️ <b>همگامی روح</b>\nتیغه: <b>{blade}</b>\nمرحله: <b>{tier_name}</b> ({tier}/5)\n"
                f"{progress}\n{next_line}\n\n"
                f"پیروزی‌های واقعی با شیکای فعال، همگامی را افزایش می‌دهند. پیشرفت برای هر تیغه جداگانه ذخیره می‌شود.\n"
                f"{'توانایی پنهان هم‌آوایی باز شده است.' if tier >= 3 else 'توانایی پنهان در مرحله سوم بیدار می‌شود.'}\n"
                f"{'همگامی کامل: نفوذ اضافه در دفاع دشمن.' if tier >= 5 else 'مرحله پنجم، اثر نهایی تیغه را آزاد می‌کند.'}")
    else:
        body = (f"⚔️ <b>Soul Synchronization</b>\nBlade: <b>{blade}</b>\nTier: <b>{tier_name}</b> ({tier}/5)\n"
                f"{progress}\n{next_line}\n\n"
                f"Real victories with Shikai active increase synchronization. Progress is saved separately for each blade.\n"
                f"{'Hidden Resonance is unlocked.' if tier >= 3 else 'Hidden Resonance awakens at tier 3.'}\n"
                f"{'Perfect Sync: bonus defence pierce.' if tier >= 5 else 'Tier 5 unlocks the blade’s final resonance.'}")
    return Out(body, [nav(ctx, ("znp", ""))])
