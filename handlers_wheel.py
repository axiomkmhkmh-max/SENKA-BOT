"""Gotei wheels (گردونه‌ها): category list (`whl`), one wheel page (`whw`), odds (`whx`), spin (`whs`), ten spins (`wsx`).

Rules live in data_wheels (pure) and service_wheels (DB). This module only draws.
The prize is decided by service_wheels BEFORE the animation starts, so a failed frame edit
(flood limit, deleted message) never changes or repeats a result.
"""
import asyncio
import logging
import random

from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter

from config import settings
from data_wheels import CATEGORIES, RARITY_ICON, can_spin, min_level, odds_table, spin_cost, wheel_by_id, wheels_in
from fmt import nm
from i18n import esc, fnum
from service_wheels import spin, wallet, wheel_info
from ui import SEP, Out, action, markup, nav

log = logging.getLogger("senka.wheel")

FRAME_DELAYS = (0.35, 0.4, 0.5, 0.65)  # pause after each animation frame; the wheel slows down
GROUP_FRAME_DELAYS = (0.9, 1.1)  # groups have a much stricter edit limit: fewer, slower frames
ICONS = list(RARITY_ICON.values())
MULTI = 10  # spins in one tap of the multi-spin button


def T(ctx, fa, en):
    return fa if ctx.lang == "fa" else en


def _title(sub: str = "") -> str:
    return f"⚔️ <b>𝖲𝖤𝖭𝖪𝖠</b> | <b>گردونه‌ها / Wheels</b>\n{SEP}\n" + (f"{sub}\n" if sub else "")


def _pairs(items: list) -> list:
    return [items[i:i + 2] for i in range(0, len(items), 2)]


def _locked(ctx, wid: str) -> bool:
    return not can_spin(wid, ctx.uid, settings.owner_id)


def _name(ctx, w: dict) -> str:
    return w["fa"] if ctx.lang == "fa" else w["en"]


def _cat_name(ctx, cat: str) -> str:
    fa, en, _ = CATEGORIES[cat]
    return fa if ctx.lang == "fa" else en


def _spin_error(ctx, status: str) -> str:
    msgs = {
        "off": T(ctx, "⏸ گردونه‌ها موقتاً خاموش‌اند.", "⏸ Wheels are temporarily off."),
        "bad": T(ctx, "⚠️ گردونه پیدا نشد.", "⚠️ Wheel not found."),
        "locked": T(ctx, "🔒 این گردونه فقط برای مالک است.", "🔒 This wheel is owner-only."),
        "wait": T(ctx, "⏳ یک لحظه صبر کن.", "⏳ One moment."),
        "funds": T(ctx, "🔮 هسته‌ی روح کافی نداری.", "🔮 Not enough Soul Cores."),
        "lowlvl": T(ctx, "🔒 این گردونه از سطح ۱۵۰ به بالا باز می‌شه.", "🔒 This wheel opens at level 150."),
    }
    return msgs.get(status, T(ctx, "⚠️ نشد. دوباره تلاش کن.", "⚠️ Failed. Try again."))


# ---------------------------------------------------------------------------------------------
@action("whl")
async def wheels_home(ctx, arg):
    w = await wallet(ctx.uid)
    body = T(ctx,
             "هر گردونه با «هسته‌ی روح» 🔮 می‌چرخد.\nهرچه یک گردونه را بیشتر بچرخانی، گرانتر می‌شود.\n"
             "ضمانت دارد: جایزه‌ی بزرگ دیرتر ولی حتماً می‌آید.\n\n"
             "🔮 هسته‌ی روح از سخت‌ترین کوئست‌ها، دانجن‌های «ورطه» و «افسانه‌ای»، دانجن‌های جدید "
             "(از سختی «کابوس») و پاداش ایونت‌ها به‌دست می‌آید، و شانسش کم است.\n"
             "🎭 گردونه‌ها اسکین و ارتقای کاتانا هم می‌دهند.",
             "Each wheel spins for Soul Cores 🔮.\nThe more you spin one wheel, the pricier it gets.\n"
             "Pity guarantees a big prize eventually.\n\n"
             "🔮 Soul Cores drop from the hardest quests, the Abyss and Legendary dungeons, the new dungeons "
             "(from Nightmare up) and event rewards, and the chance is low.\n"
             "🎭 Wheels can also give skins and katana boosts.")
    body += f"\n\n🔮 {T(ctx, 'هسته‌ی روح', 'Soul Cores')}: <b>{fnum(w['cores'], ctx.lang)}</b>"
    rows = [[(_cat_name(ctx, c), "whc", c) for c in pair] for pair in _pairs(list(CATEGORIES))]
    rows.append([(T(ctx, "🎭 اسکین‌های من", "🎭 My Skins"), "skn", "")])
    rows.append(nav(ctx, ("mg", "fun")))
    return Out(_title() + body, rows)


@action("whc")
async def wheels_category(ctx, arg):
    if arg not in CATEGORIES:
        return Out(alert=T(ctx, "⚠️ دسته پیدا نشد.", "⚠️ Category not found."))
    rows = []
    for pair in _pairs(wheels_in(arg)):
        line = []
        for wid in pair:
            w = wheel_by_id(wid)
            lock = " 🔒" if _locked(ctx, wid) else ""
            line.append((f"{w['icon']} {_name(ctx, w)} · {w['base_cost']}🔮{lock}", "whw", wid))
        rows.append(line)
    rows.append(nav(ctx, ("whl", "")))
    return Out(_title(_cat_name(ctx, arg)) + T(ctx, "یک گردونه را انتخاب کن:", "Pick a wheel:"), rows)


def _multi_label(ctx, wid: str, info: dict) -> str:
    """Button text of the multi-spin: the free daily spins come first, the rest is priced by the tiers (a skin discount may lower it)."""
    costs = [spin_cost(wid, int(info["done"]) + i + 1) for i in range(MULTI)]
    total = sum(costs[int(info["free_left"]):])
    tag = T(ctx, "🎁 رایگان", "🎁 Free") if total <= 0 else f"≈{fnum(total, ctx.lang)} 🔮"
    return f"🎡 {T(ctx, f'{MULTI} چرخش', f'{MULTI} spins')} ({tag})"


@action("whw")
async def wheel_page(ctx, arg):
    w = wheel_by_id(arg)
    if w is None:
        return Out(alert=T(ctx, "⚠️ گردونه پیدا نشد.", "⚠️ Wheel not found."))
    info = await wheel_info(ctx.uid, arg)
    L = ctx.lang
    locked = _locked(ctx, arg)
    lines = [
        f"{w['icon']} <b>{esc(_name(ctx, w))}</b>",
        f"{T(ctx, 'دسته', 'Category')}: {_cat_name(ctx, w['cat'])}",
        "",
        f"🔮 {T(ctx, 'هسته‌ی روح تو', 'Your Soul Cores')}: <b>{fnum(info['cores'], L)}</b>",
        f"🎡 {T(ctx, 'چرخش‌های تو روی این گردونه', 'Your spins on this wheel')}: <b>{fnum(info['done'], L)}</b>",
        f"💸 {T(ctx, 'قیمت چرخش بعدی', 'Next spin costs')}: <b>{fnum(info['next_cost'], L)}</b> 🔮",
        f"🎁 {T(ctx, 'چرخش رایگان امروز', 'Free spins today')}: {'✅' if info['free_left'] else '❌'} ({fnum(info['free_left'], L)}/{fnum(info['free_daily'], L)})",
        "",
        f"🟧 {T(ctx, 'ضمانت Legendary', 'Legendary pity')}: {info['leg']}/{info['leg_at']}",
        f"🟥 {T(ctx, 'ضمانت Mythic', 'Mythic pity')}: {info['myth']}/{info['myth_at']}",
    ]
    if min_level(arg):
        lines.insert(2, f"📶 {T(ctx, 'سطح لازم', 'Level required')}: <b>{fnum(min_level(arg), L)}</b>")
    if locked:
        lines += ["", "🔒 " + T(ctx, "این گردونه فقط برای مالک ربات است.", "This wheel is for the bot owner only.")]
    rows = []
    if not locked:
        tag = T(ctx, "🎁 رایگان", "🎁 Free") if info["free_left"] else f"{fnum(info['next_cost'], L)} 🔮"
        rows.append([(f"🎡 {T(ctx, 'چرخش', 'Spin')} ({tag})", "whs", arg)])
        rows.append([(_multi_label(ctx, arg, info), "wsx", arg)])
    rows.append([(T(ctx, "📊 جدول شانس", "📊 Odds"), "whx", arg)])
    rows.append(nav(ctx, ("whc", w["cat"])))
    return Out(_title() + "\n".join(lines), rows)


@action("whx")
async def wheel_odds(ctx, arg):
    w = wheel_by_id(arg)
    if w is None:
        return Out(alert=T(ctx, "⚠️ گردونه پیدا نشد.", "⚠️ Wheel not found."))
    info = await wheel_info(ctx.uid, arg)
    lines = [f"{RARITY_ICON[r]} {r}: {p:.2f}%" for r, p in odds_table()]
    lines += [
        "",
        T(ctx, f"ضمانت: بعد از {info['leg_at']} چرخش بدون Legendary، یکی حتماً می‌آید؛ "
               f"بعد از {info['myth_at']} چرخش بدون Mythic، حتماً Mythic یا بالاتر.",
          f"Pity: after {info['leg_at']} spins with no Legendary, one is guaranteed; "
          f"after {info['myth_at']} with no Mythic, a Mythic or better is guaranteed."),
        T(ctx, "قیمت هر چرخش: ۱۰ اول ×۱، ۳۰ بعدی ×۲، ۵۰ بعدی ×۴، بقیه ×۸.",
          "Price per spin: first 10 ×1, next 30 ×2, next 50 ×4, after that ×8."),
    ]
    return Out(_title(f"{w['icon']} {_name(ctx, w)}") + "\n".join(lines), [nav(ctx, ("whw", arg))])


# ---------------------------------------------------------------------------------------------
async def _show(ctx, text: str) -> bool:
    try:
        await ctx.message.edit_text(text, reply_markup=None)
        return True
    except TelegramRetryAfter as e:
        log.warning("wheel frame flood-limited (%ss): animation stops", getattr(e, "retry_after", "?"))
        return False
    except TelegramBadRequest as e:
        if "not modified" not in str(e):
            log.warning("wheel frame failed: %s", e)
        return False
    except Exception:
        log.exception("wheel frame crashed")
        return False


async def _deliver_result(ctx, text: str, rows) -> bool:
    """Put the final result on the screen no matter what: edit, wait out a flood limit and retry, then fall back to a new message.
    The spin is already paid and granted, so the player must always see the prize (before, a flood-limited last edit left the message on the last frame)."""
    kb = markup(ctx, rows)
    for attempt in range(3):
        try:
            await ctx.message.edit_text(text, reply_markup=kb)
            return True
        except TelegramRetryAfter as e:
            await asyncio.sleep(min(float(getattr(e, "retry_after", 1) or 1), 8.0) + 0.3)
        except TelegramBadRequest as e:
            if "not modified" in str(e):
                return True
            log.warning("wheel result edit failed (%s); sending a new message", e)
            break
        except Exception:
            log.exception("wheel result edit crashed")
            await asyncio.sleep(0.8)
    for attempt in range(3):
        try:
            await ctx.bot.send_message(ctx.chat_id, text, reply_markup=kb)
            return True
        except TelegramRetryAfter as e:
            await asyncio.sleep(min(float(getattr(e, "retry_after", 1) or 1), 8.0) + 0.3)
        except Exception:
            log.exception("wheel result send failed")
            await asyncio.sleep(0.8)
    return False


def _reward_lines(ctx, res: dict) -> str:
    L = ctx.lang
    out = []
    if res["coins"]:
        out.append(f"🪙 +{fnum(res['coins'], L)}")
    if res["xp"]:
        out.append(f"✨ +{fnum(res['xp'], L)} XP")
    if res["cores_won"]:
        out.append(f"🔮 +{res['cores_won']} {T(ctx, 'هسته‌ی روح', 'Soul Core')}")
    if res["item"]:
        out.append(f"🎁 {nm(res['item'], L)} · " + (T(ctx, "🎒 داخل کوله‌ات", "🎒 in your bag") if res.get("in_bag")
                                                          else T(ctx, "⚠️ به کوله نرسید؛ به ادمین خبر بده", "⚠️ not added; tell an admin")))
    b = res.get("bonus")
    if b and b["kind"] == "skin":
        from data_skins import RARITY_ICON as SK_ICON, bonus_text, skin_by_id
        sk = skin_by_id(b["skin"])
        nm_ = sk["fa"] if L == "fa" else sk["en"]
        out.append(f"🎭 {T(ctx, 'اسکین', 'Skin')}: {sk['icon']} <b>{esc(nm_)}</b> {SK_ICON[sk['rarity']]}")
        out.append(f"   {bonus_text(sk, L)}")
        out.append(T(ctx, "   ✅ به مجموعه‌ات اضافه شد (از «اسکین‌ها» بپوشش)", "   ✅ added to your collection (wear it in Skins)")
                   if b["status"] == "new" else
                   T(ctx, f"   🔁 تکراری بود؛ {fnum(b['coins'], L)} 🪙 گرفتی", f"   🔁 duplicate; you got {fnum(b['coins'], L)} 🪙"))
    elif b and b["kind"] == "katana":
        out.append(T(ctx, "🗡️ <b>کاتانا ارتقا گرفت!</b> سلاح نژادی‌ات رایگان یک رنگ بالا رفت.",
                     "🗡️ <b>Katana boost!</b> Your race weapon rose one colour for free."))
    elif b and b["kind"] == "katana_relic":
        out.append(T(ctx, "🗡️ کاتانا بالا نرفت (حد سطح/رنگ)، پس سوخت تکامل گرفتی: ", "🗡️ The katana could not rise (level/colour cap), so you got evolution fuel: ")
                   + nm(b["item"], L))
    return "\n".join(out)


def _safe_reward_lines(ctx, res: dict) -> str:
    """A bad detail line (a missing skin or item record) must never stop the result from showing: the spin is already paid."""
    try:
        return _reward_lines(ctx, res)
    except Exception:
        log.exception("wheel reward lines failed")
        parts = []
        if res.get("coins"):
            parts.append(f"🪙 +{fnum(res['coins'], ctx.lang)}")
        if res.get("xp"):
            parts.append(f"✨ +{fnum(res['xp'], ctx.lang)} XP")
        if res.get("item"):
            parts.append("🎁 " + T(ctx, "جایزه به کوله‌ات اضافه شد", "prize added to your bag"))
        return "\n".join(parts)


@action("whs")
async def wheel_spin_cb(ctx, arg):
    status, res = await spin(ctx.uid, arg, settings.owner_id)
    if status != "ok":
        return Out(alert=_spin_error(ctx, status))

    # the result is already paid and granted: from here on it is only drawing
    w = wheel_by_id(arg)
    if ctx.cb is not None and ctx.message is not None:
        try:
            await ctx.cb.answer()
        except Exception:
            pass
        head = f"⚔️ <b>𝖲𝖤𝖭𝖪𝖠</b> | <b>{esc(_name(ctx, w))}</b>\n{SEP}\n"
        for delay in (FRAME_DELAYS if ctx.chat_type == "private" else GROUP_FRAME_DELAYS):
            frame = " ".join(random.choice(ICONS) for _ in range(5))
            if not await _show(ctx, head + T(ctx, "🎡 در حال چرخش...", "🎡 Spinning...") + f"\n\n{frame}"):
                break
            await asyncio.sleep(delay)

    L = ctx.lang
    paid = (T(ctx, "🎁 چرخش رایگان امروز", "🎁 Free daily spin") if res["free"]
            else f"🔮 -{fnum(res['cost'], L)}")
    name = esc(res["fa"] if L == "fa" else res["en"])
    big = res["rarity"] in ("Legendary", "Mythic", "Legacy")
    text = (_title()
            + f"{w['icon']} <b>{esc(_name(ctx, w))}</b> · #{fnum(res['n'], L)}\n{paid}\n{SEP}\n"
            + f"{res['rarity_icon']} <b>{res['rarity']}</b>\n{res['icon']} <b>{name}</b>\n"
            + (_safe_reward_lines(ctx, res) or "—")
            + (f"\n\n✨ {T(ctx, 'جایزه‌ی بزرگ!', 'Big win!')}" if big else "")
            + f"\n\n🔮 {T(ctx, 'هسته‌ی روح باقی‌مانده', 'Soul Cores left')}: <b>{fnum(res['cores_left'], L)}</b>")
    rows = []
    if can_spin(arg, ctx.uid, settings.owner_id):
        rows.append([(f"🎡 {T(ctx, 'دوباره', 'Again')}", "whs", arg), (f"🎡 ×{MULTI}", "wsx", arg)])
    rows.append(nav(ctx, ("whw", arg)))
    if ctx.cb is not None and ctx.message is not None:
        await _deliver_result(ctx, text, rows)
        return Out()  # already on screen; an empty Out only acknowledges the callback
    return Out(text, rows)


def _multi_summary(ctx, w: dict, results: list, stop: str) -> str:
    """One message for a whole multi-spin: a line per spin, then the totals. Every spin is already paid and granted."""
    L = ctx.lang
    lines = []
    coins = xp = cores = spent = free_n = 0
    items: dict = {}
    not_in_bag = 0
    extras = []
    for i, r in enumerate(results, 1):
        nm_ = esc(r["fa"] if L == "fa" else r["en"])
        lines.append(f"{i}. {r['rarity_icon']} {r['icon']} {nm_}" + (" 🎁" if r["free"] else ""))
        coins += int(r["coins"] or 0)
        xp += int(r["xp"] or 0)
        cores += int(r["cores_won"] or 0)
        spent += int(r["cost"] or 0)
        free_n += 1 if r["free"] else 0
        if r["item"]:
            items[r["item"]] = items.get(r["item"], 0) + 1
            if not r.get("in_bag"):
                not_in_bag += 1
        b = r.get("bonus")
        try:
            if b and b["kind"] == "skin":
                from data_skins import skin_by_id
                sk = skin_by_id(b["skin"])
                sname = sk["fa"] if L == "fa" else sk["en"]
                extras.append(f"🎭 {sk['icon']} <b>{esc(sname)}</b> " + ("✅" if b["status"] == "new" else f"🔁 +{fnum(b['coins'], L)} 🪙"))
            elif b and b["kind"] == "katana":
                extras.append(T(ctx, "🗡️ <b>کاتانا ارتقا گرفت!</b>", "🗡️ <b>Katana boost!</b>"))
            elif b and b["kind"] == "katana_relic":
                extras.append("🗡️ " + nm(b["item"], L))
        except Exception:
            log.exception("wheel multi bonus line failed")
    tot = []
    if coins:
        tot.append(f"🪙 +{fnum(coins, L)}")
    if xp:
        tot.append(f"✨ +{fnum(xp, L)} XP")
    if cores:
        tot.append(f"🔮 +{cores} {T(ctx, 'هسته‌ی روح', 'Soul Core')}")
    for iid, n in items.items():
        tot.append(f"🎁 {nm(iid, L)}" + (f" ×{n}" if n > 1 else ""))
    if not_in_bag:
        tot.append(T(ctx, "⚠️ بعضی جایزه‌ها به کوله نرسید؛ به ادمین خبر بده", "⚠️ some prizes did not reach the bag; tell an admin"))
    big = any(r["rarity"] in ("Legendary", "Mythic", "Legacy") for r in results)
    out = [_title() + f"{w['icon']} <b>{esc(_name(ctx, w))}</b> · ×{fnum(len(results), L)}",
           f"🔮 -{fnum(spent, L)}" + (f" · 🎁 ×{fnum(free_n, L)} {T(ctx, 'رایگان', 'free')}" if free_n else ""), SEP]
    out += lines
    out += [SEP] + (tot or ["—"]) + extras
    if big:
        out.append(f"\n✨ {T(ctx, 'جایزه‌ی بزرگ!', 'Big win!')}")
    if stop:
        out.append("\n" + stop)
    out.append(f"\n🔮 {T(ctx, 'هسته‌ی روح باقی‌مانده', 'Soul Cores left')}: <b>{fnum(results[-1]['cores_left'], L)}</b>")
    return "\n".join(out)


@action("wsx")
async def wheel_spin_multi_cb(ctx, arg):
    """Ten normal spins in a row: same price tiers, free daily spins first, pity per spin. Only the first spin takes the 2 s tap
    cooldown, so a double tap cannot start two batches; it stops at the first failure (usually not enough Soul Cores)."""
    w = wheel_by_id(arg)
    if w is None:
        return Out(alert=T(ctx, "⚠️ گردونه پیدا نشد.", "⚠️ Wheel not found."))
    results, status = [], "ok"
    for i in range(MULTI):
        status, res = await spin(ctx.uid, arg, settings.owner_id, cooldown=(i == 0))
        if status != "ok":
            break
        results.append(res)
    if not results:
        return Out(alert=_spin_error(ctx, status))
    stop = ""
    if len(results) < MULTI:
        stop = T(ctx, f"⏹ بعد از {fnum(len(results), ctx.lang)} چرخش متوقف شد: ", f"⏹ Stopped after {fnum(len(results), ctx.lang)} spins: ") + _spin_error(ctx, status)
    if ctx.cb is not None and ctx.message is not None:
        try:
            await ctx.cb.answer()
        except Exception:
            pass
        head = f"⚔️ <b>𝖲𝖤𝖭𝖪𝖠</b> | <b>{esc(_name(ctx, w))}</b>\n{SEP}\n"
        frame = " ".join(random.choice(ICONS) for _ in range(5))
        await _show(ctx, head + T(ctx, "🎡 در حال چرخش...", "🎡 Spinning...") + f"\n\n{frame}")
        await asyncio.sleep(0.5)
    try:
        text = _multi_summary(ctx, w, results, stop)
    except Exception:
        log.exception("wheel multi summary failed")
        text = _title() + T(ctx, f"🎡 {len(results)} چرخش انجام شد و جایزه‌ها به حسابت اضافه شد.", f"🎡 {len(results)} spins done; the prizes are on your account.")
    rows = []
    if can_spin(arg, ctx.uid, settings.owner_id):
        rows.append([(f"🎡 ×{MULTI}", "wsx", arg), (f"🎡 {T(ctx, 'یکی', 'One')}", "whs", arg)])
    rows.append(nav(ctx, ("whw", arg)))
    if ctx.cb is not None and ctx.message is not None:
        await _deliver_result(ctx, text, rows)
        return Out()
    return Out(text, rows)
