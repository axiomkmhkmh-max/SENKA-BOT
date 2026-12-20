"""Soul Rush (مسابقه‌ی روح) screens and announcements, plus the XP happy-hour line.

The rules and the scoring live in data_race.py / service_race.py. Here: the player panel (word «مسابقه» / «race»,
button under Adventure ▸ More), the group + private announcements the scheduler asks for, and one line of text for the
home / world panels. Texts are written in both languages right here (the same way handlers_towerx does it)."""
import time

from data_boost import happy_mult, happy_next_start
from data_race import PARTICIPANT, PODIUM, RACE_KINDS
from database import game_settings
from fmt import nm
from i18n import bar, esc, fnum
from service_race import race_view
from ui import Out, action, head, nav


def _T(L, fa, en):
    return fa if L == "fa" else en


def _mins(sec) -> int:
    return max(0, int(sec)) // 60 + 1


def _dur(sec: int, L: str) -> str:
    sec = max(0, int(sec))
    h, m = sec // 3600, (sec % 3600) // 60
    if L == "fa":
        return (f"{fnum(h, L)} ساعت و " if h else "") + f"{fnum(m, L)} دقیقه"
    return (f"{h}h " if h else "") + f"{m}m"


def kind_name(kind: str, L: str) -> str:
    k = RACE_KINDS[kind]
    return f"{k['icon']} {k['fa'] if L == 'fa' else k['en']}"


def prize_lines(L: str) -> str:
    """The prize table, short enough to sit under the race."""
    p = PODIUM
    return _T(L,
              f"🎁 جایزه: {p[0]['icon']} {fnum(int(p[0]['xp_levels'] * 100), L)}٪ یک لول + سکه + آیتم + شانس اسکین اپیک · "
              f"{p[1]['icon']} {fnum(int(p[1]['xp_levels'] * 100), L)}٪ لول + سکه + آیتم · {p[2]['icon']} {fnum(int(p[2]['xp_levels'] * 100), L)}٪ لول + سکه · "
              f"همه‌ی شرکت‌کنندگان (حداقل ۳۰٪ هدف) {fnum(int(PARTICIPANT['xp_levels'] * 100), L)}٪ لول + سکه",
              f"🎁 Prizes: {p[0]['icon']} {int(p[0]['xp_levels'] * 100)}% of a level + coins + an item + a chance of an Epic skin · "
              f"{p[1]['icon']} {int(p[1]['xp_levels'] * 100)}% + coins + an item · {p[2]['icon']} {int(p[2]['xp_levels'] * 100)}% + coins · "
              f"everyone who took part (30%+ of the target) {int(PARTICIPANT['xp_levels'] * 100)}% of a level + coins")


async def happy_line(L: str) -> str:
    parts = [x for x in (await _happy_only(L), await theme_line(L)) if x]
    return "\n".join(parts)


async def theme_line(L: str) -> str:
    """Today's weekday theme (data_pack7.DAILY_THEMES), one line."""
    st = await game_settings()
    if not st.get("daily_theme_on", True):
        return ""
    from data_boost import tehran_struct
    from data_pack7 import daily_theme
    icon, fa, en, mods = daily_theme(tehran_struct().tm_wday)
    nm = {"drop": ("دراپ", "drops"), "coin": ("سکه", "coins"), "xp": ("تجربه", "XP")}
    txt = " · ".join(f"{nm[k][0]} +{fnum(round((v - 1) * 100), L)}٪" if L == "fa" else f"{nm[k][1]} +{round((v - 1) * 100)}%" for k, v in mods.items())
    return f"{icon} <b>{fa if L == 'fa' else en}</b>: {txt}"


async def _happy_only(L: str) -> str:
    st = await game_settings()
    m = happy_mult(time.time(), st)
    if m > 1.0:
        return _T(L, f"⚡ <b>ساعت طلایی تجربه فعال است: ×{fnum(m, L)}</b> روی همه‌ی تجربه‌ها!",
                  f"⚡ <b>XP happy hour is ON: ×{m:g}</b> on all XP!")
    nxt = happy_next_start(time.time(), st)
    if nxt > 0:
        return _T(L, f"⚡ ساعت طلایی تجربه (×{fnum(float(st.get('happy_mult', 2.0)), L)}) {_dur(nxt, L)} دیگر شروع می‌شود.",
                  f"⚡ XP happy hour (×{float(st.get('happy_mult', 2.0)):g}) starts in {_dur(nxt, L)}.")
    return ""


# ---- the panel -------------------------------------------------------------------------------------------------------
@action("rce")
async def race_panel(ctx, arg):
    L = ctx.lang
    v = await race_view(ctx.uid)
    race = v["race"]
    lines = [head(ctx, "ttl_rce")]
    if race:
        nmap = race.get("nm") or {}
        k = RACE_KINDS[race["kind"]]
        tgt = int(race["target"])
        lines += [f"<b>{kind_name(race['kind'], L)}</b>", "<i>" + (k["desc_fa"] if L == "fa" else k["desc_en"]) + "</i>",
                  _T(L, f"🎯 هدف: <b>{fnum(tgt, L)}</b> امتیاز — اولین نفری که برسد برنده است و مسابقه همان لحظه تمام می‌شود.",
                     f"🎯 Target: <b>{tgt}</b> points — the first to reach it wins and the race ends on the spot."),
                  _T(L, f"⏳ {fnum(_mins(race['end_at'] - time.time()), L)} دقیقه مانده · 👥 {fnum(v['players'], L)} شرکت‌کننده",
                     f"⏳ {_mins(race['end_at'] - time.time())} min left · 👥 {v['players']} racing"),
                  _T(L, f"🏃 امتیاز تو: {bar(min(v['mine'], tgt), tgt, 12)} {fnum(v['mine'], L)}/{fnum(tgt, L)}",
                     f"🏃 You: {bar(min(v['mine'], tgt), tgt, 12)} {v['mine']}/{tgt}")]
        if not v["mine"]:
            lines.append(_T(L, f"ℹ️ از لول {fnum(v['min_level'], L)} به بالا و با حساب غیرتازه‌وارد امتیاز می‌گیری.",
                            f"ℹ️ You score from level {v['min_level']} on, once your account is no longer brand new."))
        medals = ["🥇", "🥈", "🥉", "4.", "5."]
        for i, (uid, pts) in enumerate(v["top"]):
            you = " ← " + _T(L, "تو", "you") if uid == ctx.uid else ""
            lines.append(f"{medals[i]} {esc(nmap.get(str(uid), '?'))} — {fnum(pts, L)}{you}")
        lines += ["", prize_lines(L)]
    else:
        if v["on"]:
            lines.append(_T(L, f"🕓 الان مسابقه‌ای نیست. مسابقه‌ی بعدی خودکار شروع می‌شود، حدود {_dur(v['next_at'] - time.time(), L)} دیگر.",
                            f"🕓 No race right now. The next one starts by itself in about {_dur(v['next_at'] - time.time(), L)}."))
        else:
            lines.append(_T(L, "🕓 مسابقه‌ها فعلاً خاموش‌اند.", "🕓 Races are switched off for now."))
        lines += ["", prize_lines(L)]
    hist = [d for d in v["hist"] if d.get("winner_name")]
    if hist:
        lines += ["", _T(L, "🏆 برنده‌های اخیر:", "🏆 Recent winners:")]
        for d in hist:
            took = max(1, int((d.get("ended_at", 0) - d.get("start_at", 0)) // 60))
            lines.append(f"{RACE_KINDS[d['kind']]['icon']} {esc(d['winner_name'])} — "
                         + (_T(L, f"{fnum(took, L)} دقیقه", f"{took} min") if d.get("reason") == "win" else _T(L, "با پایان وقت", "on time-out")))
    hl = await happy_line(L)
    if hl:
        lines += ["", hl]
    return Out("\n".join(lines), [[(_T(L, "🔄 بروزرسانی", "🔄 Refresh"), "rce", "")], nav(ctx, ("wrd", ""))])


# ---- one line for the home / world panels -------------------------------------------------------------------------------
async def race_line(L: str) -> str:
    from service_race import active_race, race_line_text
    try:
        return race_line_text(await active_race(), L)
    except Exception:
        return ""


# ---- announcements (called by the scheduler) --------------------------------------------------------------------------------
def _start_text(doc, L: str) -> str:
    k = RACE_KINDS[doc["kind"]]
    return _T(L,
              f"🏁 <b>مسابقه‌ی روح شروع شد!</b>\n{kind_name(doc['kind'], L)}\n{k['desc_fa']}\n"
              f"🎯 هدف: {fnum(doc['target'], L)} امتیاز · ⏳ {fnum(_mins(doc['end_at'] - time.time()), L)} دقیقه وقت\n"
              f"⚡ اولین نفری که برسد برنده است و مسابقه خودکار تمام می‌شود! برای دیدن جدول بنویس «مسابقه».\n" + prize_lines("fa"),
              f"🏁 <b>Soul Rush has started!</b>\n{kind_name(doc['kind'], L)}\n{k['desc_en']}\n"
              f"🎯 Target: {doc['target']} points · ⏳ {_mins(doc['end_at'] - time.time())} min\n"
              f"⚡ The first to reach it wins and the race ends by itself! Type “race” for the board.\n" + prize_lines("en"))


async def announce_race_start(bot, doc):
    """Every group the bot is in (not only the recently active ones) and every player in private chat."""
    import asyncio
    from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError, TelegramRetryAfter
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    from database import col
    from render import glang
    from security import make_cb
    from service_pace import bulk_slot
    from handlers_world import _world_announcement_pic
    from service_aiimage import send_panel_pic
    pic = await _world_announcement_pic("rce")
    sent_g = sent_u = 0
    async for g in col("groups").find({"blocked": {"$ne": True}}):
        try:
            body = _start_text(doc, glang(g))
            if pic:
                await send_panel_pic(bot, g["chat_id"], pic, body)
            else:
                await bot.send_message(g["chat_id"], body)
            sent_g += 1
        except TelegramForbiddenError:
            await col("groups").update_one({"chat_id": g["chat_id"]}, {"$set": {"blocked": True}})
        except TelegramRetryAfter as e:
            await asyncio.sleep(min(30, e.retry_after + 1))
        except TelegramAPIError:
            pass
        await bulk_slot()
    btn = {"fa": "🏁 جدول مسابقه", "en": "🏁 Race board"}
    async for u in col("users").find({"blocked_bot": {"$ne": True}, "banned": {"$ne": True}}, {"telegram_id": 1, "lang": 1}):
        L = u.get("lang") if u.get("lang") in ("fa", "en") else "fa"
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=btn[L], callback_data=make_cb("rce", "", u["telegram_id"]))]])
        try:
            body = _start_text(doc, L)
            if pic:
                await send_panel_pic(bot, u["telegram_id"], pic, body, kb)
            else:
                await bot.send_message(u["telegram_id"], body, reply_markup=kb)
            sent_u += 1
        except TelegramForbiddenError:
            await col("users").update_one({"telegram_id": u["telegram_id"]}, {"$set": {"blocked_bot": True}})
        except TelegramRetryAfter as e:
            await asyncio.sleep(min(30, e.retry_after + 1))
        except TelegramAPIError:
            pass
        await bulk_slot()
    import logging
    logging.getLogger("senka.race").info("race start announced: %s groups, %s players", sent_g, sent_u)


async def announce_race_end(bot, doc):
    from handlers_world import _send_groups, _user_lang
    from service_pace import bulk_slot
    rows = doc.get("rows") or []
    podium = [r for r in rows if r.get("podium")][:3]
    took = max(1, int((doc.get("ended_at", 0) - doc.get("start_at", 0)) // 60))
    win = doc.get("reason") == "win"

    def fn(L):
        if not podium:
            return _T(L, f"🏁 مسابقه‌ی روح ({kind_name(doc['kind'], L)}) بدون برنده تمام شد. مسابقه‌ی بعدی خودکار می‌آید!",
                      f"🏁 Soul Rush ({kind_name(doc['kind'], L)}) ended with no winner. The next one comes by itself!")
        board = "\n".join(f"{PODIUM[r['rank']]['icon']} {esc(r['name'])} — {fnum(r['pts'], L)}" for r in podium)
        head_ = _T(L, f"🏁 <b>مسابقه‌ی روح تمام شد!</b> {kind_name(doc['kind'], L)}\n" + (f"🏆 {esc(podium[0]['name'])} در {fnum(took, L)} دقیقه به هدف رسید و برنده شد!" if win
                                                                                                  else "وقت تمام شد؛ جلوترین‌ها برنده شدند."),
                   f"🏁 <b>Soul Rush is over!</b> {kind_name(doc['kind'], L)}\n" + (f"🏆 {esc(podium[0]['name'])} hit the target in {took} min and won!" if win
                                                                                      else "Time ran out; the leaders take the prizes."))
        return head_ + "\n" + board + "\n" + _T(L, f"👥 {fnum(len(rows), L)} نفر جایزه گرفتند.", f"👥 {len(rows)} players were rewarded.")
    await _send_groups(bot, fn, art_code="rce")
    for r in rows[:400]:
        try:
            tl = await _user_lang(r["uid"])
            if r.get("podium"):
                txt = _T(tl, f"{PODIUM[r['rank']]['icon']} <b>مسابقه‌ی روح — رتبه‌ی {fnum(r['rank'] + 1, tl)}!</b>", f"{PODIUM[r['rank']]['icon']} <b>Soul Rush — place #{r['rank'] + 1}!</b>")
            else:
                txt = _T(tl, "🎖️ <b>مسابقه‌ی روح — جایزه‌ی شرکت</b>", "🎖️ <b>Soul Rush — participation prize</b>")
            txt += "\n" + _T(tl, f"+{fnum(r['xp'], tl)} تجربه · +{fnum(r['coins'], tl)} 🪙", f"+{fnum(r['xp'], tl)} XP · +{fnum(r['coins'], tl)} 🪙")
            if r.get("item"):
                txt += "\n🎁 " + nm(r["item"], tl)
            if r.get("skin"):
                from data_skins import skin_by_id
                sk = skin_by_id(r["skin"])
                if sk:
                    txt += "\n🎭 " + (f"اسکین {sk['icon']} {sk['fa']}" if tl == "fa" else f"Skin {sk['icon']} {sk['en']}")
            if r.get("core"):
                txt += "\n🔮 " + _T(tl, "یک هسته‌ی روح هم گرفتی!", "You also found a Soul Core!")
            await bot.send_message(r["uid"], txt)
        except Exception:
            pass
        await bulk_slot()
