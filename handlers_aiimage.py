"""/genimg - status, pre-draw and redraw of the AI panel art (Cloudflare Workers AI).

  /genimg                 status: pictures cached, today's use of the daily cap, breaker state
  /genimg all|panel|race|loc|dungeon|boss   draw every missing picture of that kind in the background (stops at the daily cap)
  /genimg redraw <prefix> delete cached pictures whose key starts with the prefix (boss: / race: / loc: / home ...); they are drawn again on next use
"""
import asyncio
import logging

import service_aiimage as A
from handlers_admincmd import Env, acmd
from i18n import fnum

log = logging.getLogger("senka.genimg")
KINDS = ("all", "panel", "race", "loc", "dungeon", "boss", "item")
_job = {"task": None}


async def _warm(e: Env, kind: str):
    import time
    specs = A.all_specs(kind)
    start = (await A.stats())["today"]
    for key, prompt in specs.items():
        if not prompt:
            continue
        if A._off_until > time.time():
            break
        pic = await A.ensure(key, prompt)  # waits for the draw (no timeout): this is a background job
        if pic is None:
            break  # paused (quota / cap / error) or failed: stop instead of burning the rest
        await asyncio.sleep(0.3)
    done = max(0, (await A.stats())["today"] - start)
    st = await A.stats()
    left = sum(1 for k in specs if not A._mem.get(k))
    await e.say(e.t(f"🎨 تموم شد: {fnum(done, 'fa')} عکس جدید ساخته شد. امروز {fnum(st['today'], 'fa')}/{fnum(st['cap'], 'fa')} · وضعیت: {st['breaker']}"
                    + (f"\nℹ️ حدود {fnum(left, 'fa')} تا هنوز مونده؛ فردا یا بعد از ریست سهمیه دوباره بزن." if left else ""),
                    f"🎨 Done: {done} new picture(s). Today {st['today']}/{st['cap']} · breaker {st['breaker']}"
                    + (f"\nℹ️ about {left} still missing; run it again after the quota resets." if left else "")))


@acmd("genimg", 60, "/genimg [all|panel|race|loc|dungeon|boss] | /genimg redraw <prefix>", "عکس‌های هوش مصنوعی پنل‌ها", "AI panel pictures")
async def c_genimg(e: Env):
    a = [x.lower() for x in e.args]
    if not a:
        st = await A.stats()
        return await e.say(e.t(f"🎨 <b>عکس پنل‌ها</b>\nفعال: {'بله' if A.enabled() else 'نه (CF_ACCOUNT_ID / CF_API_TOKEN تنظیم نشده)'}\n"
                               f"ذخیره‌شده: {fnum(st['cached'], 'fa')}\nمصرف امروز: {fnum(st['today'], 'fa')}/{fnum(st['cap'], 'fa')}\nوضعیت: {st['breaker']}\n\n"
                               "<code>/genimg all</code> ساخت همه‌ی عکس‌های نساخته\n<code>/genimg redraw boss:</code> پاک کردن و ساخت دوباره",
                               f"🎨 <b>Panel pictures</b>\nEnabled: {A.enabled()}\nCached: {st['cached']}\nToday: {st['today']}/{st['cap']}\nBreaker: {st['breaker']}\n\n"
                               "<code>/genimg all</code> draw every missing picture\n<code>/genimg redraw boss:</code> delete and redraw"))
    if a[0] == "redraw":
        if len(a) < 2:
            return await e.usage()
        n = await A.forget(e.args[1])
        return await e.say(e.t(f"🗑 {fnum(n, 'fa')} عکس پاک شد؛ دفعه‌ی بعد که دیده بشن دوباره ساخته می‌شن.", f"🗑 {n} picture(s) deleted; they are drawn again when next needed."))
    if a[0] not in KINDS:
        return await e.usage()
    if not A.enabled():
        return await e.say(e.t("❌ CF_ACCOUNT_ID و CF_API_TOKEN رو توی env بذار.", "❌ Set CF_ACCOUNT_ID and CF_API_TOKEN first."))
    t = _job["task"]
    if t and not t.done():
        return await e.say(e.t("⏳ یه کار ساخت عکس همین الان در حال اجراست.", "⏳ A drawing job is already running."))
    total = len(A.all_specs(a[0]))
    _job["task"] = asyncio.ensure_future(_warm(e, a[0]))
    await e.say(e.t(f"🎨 شروع شد؛ {fnum(total, 'fa')} عکس در لیسته (فقط نساخته‌ها ساخته می‌شن). وقتی تموم شد خبر می‌دم.",
                    f"🎨 Started: {total} picture(s) on the list (only missing ones are drawn). I will report when it ends."))
