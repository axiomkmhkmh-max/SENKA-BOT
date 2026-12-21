"""Hollow Chase, solo and in groups. A Hollow runs through three paths; the players call where to chase.

Solo: explore starts a chase and each button press is a vote that resolves at once.
Group: type 'شکار' (or 'hunt') in the chat to release a Hollow. Players reply to its message with
چپ / وسط / راست (or left / mid / right). The round closes after ROUND_SECONDS, or on the scheduler.
"""
import logging
import random
import time
import uuid

from aiogram.exceptions import TelegramAPIError

import engine_chase as E
from database import col
from i18n import bar, esc, fnum
from service_economy import inv_add, roll_drop
from service_player import add_coins, add_xp, bump_quest, get_char
from ui import Out, action, head, nav

log = logging.getLogger("senka.hunt")

ROUND_SECONDS = 60
DIR_LABEL = {"left": ("⬅️ چپ", "⬅️ Left"), "mid": ("⬆️ وسط", "⬆️ Mid"), "right": ("➡️ راست", "➡️ Right")}
WORD_TO_DIR = {"چپ": "left", "left": "left", "وسط": "mid", "mid": "mid", "راست": "right", "right": "right"}
START_WORDS = {"شکار", "hunt"}


# ---- high-level hunt rewards: the old flat formulas paid almost nothing past level ~50 ---------------------------
HUNT_HIGH_FROM = 40          # below this level hunts pay exactly as before


def hunt_high_mult(lvl: int) -> float:
    """1.0 up to level 40, then +1 for every 25 levels (level 135 = 4.8x, level 190 = 7x). Used for group coins."""
    return 1.0 + max(0, int(lvl) - HUNT_HIGH_FROM) / 25


def hunt_base(lvl: int):
    """(xp, coins) of a caught solo Hollow. Never below the old linear pay; from level 40 it moves toward the
    normal-fight formula (80% of it by level 100) so a hunt actually fills the bar of a high-level player."""
    lvl = int(lvl)
    xp, coins = int((18 + lvl * 4) * 2), int((10 + lvl * 3) * 2)
    w = min(1.0, max(0.0, (lvl - HUNT_HIGH_FROM) / 60)) * 0.8
    if w:
        xp = max(xp, int(w * (20 * lvl ** 1.25 + 20)))
        coins = max(coins, int(w * (12 + 8 * lvl + 0.05 * lvl ** 2)))
    return xp, coins


def hunt_drops(lvl: int):
    """(how many items, lowest rarity index) of a caught Hollow: more and better items for high levels."""
    lvl = int(lvl)
    return 1 + lvl // 70, min(3, max(0, (lvl - 40) // 35))


T = {
    "hint": ("🌫 <b>ردپای ریاتسو:</b> {hint}\n{dirs}", "🌫 <b>Reiatsu trail:</b> {hint}\n{dirs}"),
    "round_ok": ("✅ ردش را درست خواندی! {n}/{total} 👣", "✅ You read the trail! {n}/{total} 👣"),
    "round_bad": ("❌ اشتباه رفتی؛ هالو لغزید و جانش ۱ کم شد 💔 {s}", "❌ Wrong way; the Hollow slipped off and lost 1 stamina 💔 {s}"),
    "round_none": ("😴 هیچ‌کس رأی نداد؛ هالو جان از دست داد 💔 {s}", "😴 Nobody voted; the Hollow lost stamina 💔 {s}"),
    "caught": ("🏆 <b>هالو گرفته شد!</b> 💀✨\n{rewards}\n{mvp}", "🏆 <b>The Hollow is caught!</b> 💀✨\n{rewards}\n{mvp}"),
    "escaped": ("💨 هالو در تاریکی ناپدید شد.\n🌑 فقط {xp} ✨ XP گرفتی.", "💨 The Hollow vanished into the dark.\n🌑 You got only {xp} ✨ XP."),
    "busy": ("یک هالو الان در حال تعقیب است. رأی بده!", "A Hollow is already being chased. Vote!"),
    "no_hunt": ("شکاری فعال نداری.", "No active hunt."),
    "vote_ok": ("رأیت ثبت شد.", "Vote recorded."),
    "mvp": ("⭐ برترین شکارچی: {name} 👑", "⭐ MVP: {name} 👑"),
    "reg": ("اول در ربات ثبت‌نام کن.", "Register with the bot first."),
    "discovery": ("🔎 در مسیر شکار یک ذخیره‌ی پنهان پیدا کردی؛ یک آیتم اضافه به کوله اضافه شد.", "🔎 You found a hidden cache on the trail; one bonus item was added to your bag."),
    "escaped_group": ("💨 هالو فرار کرد. ارواح دوباره در این گوشه پیدا می‌شوند.", "💨 The Hollow escaped. Souls will show up again here."),
}


def _t(lang, key, **kw):
    fa, en = T[key]
    return (fa if lang == "fa" else en).format(**kw)


def _dirs_text(lang):
    return "  ".join(DIR_LABEL[d][0 if lang == "fa" else 1] for d in E.DIRECTIONS)


def _meter(chase, lang):
    """Progress bar of the chase and the stamina hearts of the Hollow."""
    hearts = "❤️" * max(0, chase["stamina"]) + "🖤" * max(0, E.STAMINA - chase["stamina"])
    foot = ("👣 ردیابی" if lang == "fa" else "👣 Tracking") + f" {bar(chase['round'], E.CATCH_AT, 8)} {chase['round']}/{E.CATCH_AT}"
    return foot + "\n" + (("👻 جان هالو: " if lang == "fa" else "👻 Hollow stamina: ") + hearts)


def _panel(ctx, chase, extra=""):
    hint = DIR_LABEL[chase["hint"]][0 if ctx.lang == "fa" else 1]
    body = (extra + "\n\n" if extra else "") + _meter(chase, ctx.lang) + "\n\n" + _t(ctx.lang, "hint", hint=hint, dirs="")
    body += "\n" + ("🎯 مسیر را انتخاب کن:" if ctx.lang == "fa" else "🎯 Pick your path:")
    rows = [[(DIR_LABEL[d][0 if ctx.lang == "fa" else 1], "hnt", d) for d in E.DIRECTIONS], nav(ctx)]
    return Out(head(ctx, "ttl_exp") + body, rows)


async def start(ctx, ch):
    """Called by the explore panel: resume an unfinished solo chase, or start one."""
    if ch.get("bx_hunt"):
        return _panel(ctx, ch["bx_hunt"]["chase"], extra=("🔁 ادامه‌ی تعقیب:" if ctx.lang == "fa" else "🔁 Continuing the chase:"))
    chase = E.new_chase(random.Random())
    E.make_hint(chase, random.Random())
    await col("characters").update_one({"user_id": ctx.uid}, {"$set": {"bx_hunt": {"chase": chase}}})
    return _panel(ctx, chase)


async def _rewards_solo(ctx, ch, caught: bool, chase):
    lvl = ch["level"]
    # hunts pay double XP and coins now (was 18+4·lvl and 10+3·lvl)
    base_xp, base_coins = hunt_base(lvl)
    if not caught:
        _, _, xp = await add_xp(ctx.uid, int(base_xp * 0.5), "hunt")
        return _t(ctx.lang, "escaped", xp=fnum(xp, ctx.lang))
    pool = E.catch_pool(base_xp, base_coins, 1)
    _, _, xp = await add_xp(ctx.uid, pool["xp"], "hunt")
    await add_coins(ctx.uid, pool["coins"], "hunt")
    n_items, floor = hunt_drops(lvl)
    got = True
    for _ in range(n_items):
        iid = await roll_drop(ctx.uid, floor_idx=floor)
        got = await inv_add(ctx.uid, iid, 1) and got
    # Exploration pressure creates a small, bounded discovery chance. The hunt already
    # costs energy, so this is a bonus cache rather than another repeatable free action.
    try:
        from service_worldcore import get_world
        from service_mmorpg_evolution import exploration_pressure
        from data_bleach_frontier import frontier_tier, realm_for_location
        world, _ = await get_world()
        realm = realm_for_location(ch.get("location"))
        mastery = min(100, int(frontier_tier(ch, realm) or 0) * 20)
        pressure = exploration_pressure(world.get("threat", 50), world.get("stability", 50), mastery)
        if random.random() < pressure["discovery_chance"]:
            bonus_item = await roll_drop(ctx.uid, floor_idx=floor)
            if await inv_add(ctx.uid, bonus_item, 1):
                got = True
                discovery_note = _t(ctx.lang, "discovery")
            else:
                discovery_note = ""
        else:
            discovery_note = ""
    except Exception:
        log.exception("exploration discovery roll failed for %s", ctx.uid)
        discovery_note = ""
    rewards = f"✨ +{fnum(xp, ctx.lang)} XP   🪙 +{fnum(pool['coins'], ctx.lang)}"
    if discovery_note:
        rewards += "\\n" + discovery_note
    if not got:
        rewards += "\n" + ("🎒 کوله پر است." if ctx.lang == "fa" else "🎒 Your bag is full.")
    return _t(ctx.lang, "caught", rewards=rewards, mvp="")


@action("hnt")
async def solo_vote(ctx, arg):
    ch = await get_char(ctx.uid)
    if not ch or not ch.get("bx_hunt"):
        return Out(alert=_t(ctx.lang, "no_hunt"))
    chase = ch["bx_hunt"]["chase"]
    if arg not in E.DIRECTIONS:
        return Out(alert=_t(ctx.lang, "no_hunt"))
    res = E.resolve_round(chase, {ctx.uid: arg}, random.Random())
    if res["status"] != "running":
        await bump_quest(ctx.uid, "explore", 1)
    if res["status"] == "running":
        E.make_hint(chase, random.Random())
        await col("characters").update_one({"user_id": ctx.uid}, {"$set": {"bx_hunt": {"chase": chase}}})
        msg = _t(ctx.lang, "round_ok" if res["outcome"] == "correct" else "round_bad",
                 n=chase["round"], total=E.CATCH_AT, s=chase["stamina"])
        return _panel(ctx, chase, extra=msg)
    await col("characters").update_one({"user_id": ctx.uid}, {"$unset": {"bx_hunt": ""}})
    text = await _rewards_solo(ctx, ch, res["status"] == "caught", chase)
    again = "🐾 شکار دوباره" if ctx.lang == "fa" else "🐾 Hunt again"
    return Out(head(ctx, "ttl_exp") + text, [[(again, "exp", "go")], nav(ctx)])


async def solo_word(ctx, n: str):
    """Private chat: typing چپ / وسط / راست (or left / mid / right) during a solo chase = pressing that button.
    Returns an Out, or None when this is not a chase word (normal routing continues)."""
    d = WORD_TO_DIR.get(n)
    if not d:
        return None
    ch = await get_char(ctx.uid)
    if not ch or not ch.get("bx_hunt"):
        return None
    out = await solo_vote(ctx, d)
    out.new = True
    return out


# ---- group side ------------------------------------------------------------------------------

def _group_text(lang, chase, names, votes, seconds_left, extra=""):
    hint = DIR_LABEL[chase["hint"]][0 if lang == "fa" else 1]
    voters = len(votes)
    pre = (extra + "\n\n") if extra else ""
    meter = _meter(chase, lang)
    if lang == "fa":
        return pre + (f"👻 <b>هالوی سرگردان در حال فرار است!</b>\n{meter}\n\n🌫 ردپا: <b>{hint}</b>\n"
                      f"🗳 رأی‌ها: {voters}  |  ⏳ {max(0, seconds_left)} ثانیه\n"
                      f"💬 ریپلای کن: چپ / وسط / راست")
    return pre + (f"👻 <b>A wandering Hollow is fleeing!</b>\n{meter}\n\n🌫 Trail: <b>{hint}</b>\n"
                  f"🗳 Votes: {voters}  |  ⏳ {max(0, seconds_left)}s\n"
                  f"💬 Reply: left / mid / right")


async def group_hook(message, n: str) -> bool:
    """Called on every group text. True = handled (a start word or a vote reply)."""
    chat, user = message.chat, message.from_user
    if n in START_WORDS:
        active = await col("group_hunts").find_one({"chat_id": chat.id, "status": "running"})
        if active:
            await message.reply(_t("fa", "busy"))
            return True
        chase = E.new_chase(random.Random())
        E.make_hint(chase, random.Random())
        doc = {"_id": uuid.uuid4().hex, "chat_id": chat.id, "chase": chase, "votes": {}, "names": {},
               "status": "running", "round_ends": int(time.time()) + ROUND_SECONDS}
        msg = await message.bot.send_message(chat.id, _group_text("fa", chase, {}, {}, ROUND_SECONDS))
        doc["msg_id"] = msg.message_id
        doc["msg_ids"] = [msg.message_id]
        await col("group_hunts").insert_one(doc)
        return True
    if n in WORD_TO_DIR and message.reply_to_message is not None:
        rid = message.reply_to_message.message_id
        doc = await col("group_hunts").find_one({"chat_id": chat.id, "status": "running",
                                                "$or": [{"msg_id": rid}, {"msg_ids": rid}]})
        if not doc:
            return False
        await col("group_hunts").update_one(
            {"_id": doc["_id"]},
            {"$set": {f"votes.{user.id}": WORD_TO_DIR[n], f"names.{user.id}": user.full_name or str(user.id)}})
        return True
    return False


async def _finish_group(bot, doc, caught: bool):
    chase = doc["chase"]
    chat_id = doc["chat_id"]
    from render import glang
    from service_world import group_doc
    lang = glang(await group_doc(chat_id))
    if not caught:
        await bot.send_message(chat_id, _t(lang, "escaped_group"))
        return
    players = len(chase["correct_votes"]) or 1
    pool = E.catch_pool(60, 60, players)
    settled = E.settle(chase, pool["coins"])
    lines = []
    for uid, coins in settled["payouts"].items():
        if coins:
            pch = await get_char(int(uid))
            coins = int(coins * hunt_high_mult((pch or {}).get("level", 1)))
            await add_coins(int(uid), coins, "hunt_group")
            name = esc(doc.get("names", {}).get(uid, uid))
            lines.append(f"🏅 {name}: +{fnum(coins, lang)} 🪙")
    mvp = ""
    if settled["mvp"]:
        mvp_name = esc(doc.get("names", {}).get(settled["mvp"], settled["mvp"]))
        mvp = _t(lang, "mvp", name=mvp_name)
        mch = await get_char(int(settled["mvp"]))
        n_items, floor = hunt_drops((mch or {}).get("level", 1))
        for _ in range(n_items):
            iid = await roll_drop(int(settled["mvp"]), floor_idx=floor)
            await inv_add(int(settled["mvp"]), iid, 1)
    await bot.send_message(chat_id, _t(lang, "caught", rewards="\n".join(lines) or "—", mvp=mvp))


async def group_tick(bot) -> int:
    """Scheduler: close every group round whose timer has passed. Returns how many rounds closed."""
    now = int(time.time())
    closed = 0
    async for doc in col("group_hunts").find({"status": "running", "round_ends": {"$lte": now}}):
        try:
            chase = doc["chase"]
            votes = {int(k): v for k, v in (doc.get("votes") or {}).items()}
            res = E.resolve_round(chase, votes, random.Random())
            closed += 1
            if res["status"] == "running":
                E.make_hint(chase, random.Random())
                if res["outcome"] == "correct":
                    extra = _t("fa", "round_ok", n=chase["round"], total=E.CATCH_AT)
                elif res["outcome"] == "wrong":
                    extra = _t("fa", "round_bad", s=chase["stamina"])
                else:
                    extra = _t("fa", "round_none", s=chase["stamina"])
                msg = await bot.send_message(doc["chat_id"],
                                             _group_text("fa", chase, doc.get("names", {}), {}, ROUND_SECONDS, extra))
                await col("group_hunts").update_one(
                    {"_id": doc["_id"]},
                    {"$set": {"chase": chase, "votes": {}, "round_ends": now + ROUND_SECONDS, "msg_id": msg.message_id},
                     "$push": {"msg_ids": msg.message_id}})
            else:
                await col("group_hunts").update_one({"_id": doc["_id"]}, {"$set": {"chase": chase, "status": res["status"]}})
                await _finish_group(bot, {**doc, "chase": chase}, res["status"] == "caught")
        except TelegramAPIError as e:
            # chat deleted / bot kicked or blocked: close this hunt for good, otherwise it fails again on every tick
            log.warning("group hunt %s closed: %s", doc.get("chat_id"), e)
            await col("group_hunts").update_one({"_id": doc["_id"]}, {"$set": {"status": "aborted"}})
    return closed
