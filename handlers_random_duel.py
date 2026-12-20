"""Random ranked duels: same-group matchmaking queue and surprise group duel events."""
import random
import time
import uuid

from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardMarkup
from pymongo import ReturnDocument

from database import col, try_cooldown
from service_combat import duel_accept, duel_challenge
from service_player import get_char
from service_world import group_doc
from ui import Out, action, make_button
from security import make_cb


QUEUE_TTL = 300
EVENT_INTERVAL = 3 * 60 * 60
EVENT_TTL = 5 * 60


async def _start_pair(ctx, chat_id: int, first_uid: int, second_uid: int):
    """Create and start a ranked duel immediately for two players who opted into the same random pool."""
    status, extra = await duel_challenge(chat_id, first_uid, second_uid, True, "std")
    if status != "ok":
        return Out(ctx.t("duel_e_" + status, n=extra or ""))
    doc = await duel_accept(extra["sid"], second_uid)
    if not doc:
        return Out(ctx.t("duel_gone"))
    import handlers_combat
    gd = await group_doc(chat_id)
    text, kb = await handlers_combat._pvp_panel(gd.get("lang", "fa"), ctx, doc, [])
    sent = await ctx.bot.send_message(chat_id, text, reply_markup=kb)
    await col("battles").update_one({"sid": doc["sid"], "mode": "pvp"}, {"$set": {"msg_id": sent.message_id}})
    return Out(ctx.t("rdq_matched", a=doc["a_name"], b=doc["b_name"]))


async def join_queue(ctx):
    """Join the random queue scoped to this group; the second queued player starts the ranked duel."""
    if ctx.chat_type not in ("group", "supergroup"):
        return Out(ctx.t("rdq_group_only"))
    if not await get_char(ctx.uid):
        return Out(ctx.t("not_registered"))
    if await try_cooldown(f"rdq:tap:{ctx.uid}", 3):
        return Out(ctx.t("rdq_wait"))
    now = int(time.time())
    await col("pvp_queue").delete_many({"uid": int(ctx.uid), "chat_id": int(ctx.chat_id)})
    other = await col("pvp_queue").find_one_and_delete(
        {"chat_id": int(ctx.chat_id), "uid": {"$ne": int(ctx.uid)}, "expires_at": {"$gt": now}})
    if other:
        return await _start_pair(ctx, int(ctx.chat_id), int(other["uid"]), int(ctx.uid))
    await col("pvp_queue").insert_one({"_id": f"{ctx.chat_id}:{ctx.uid}:{uuid.uuid4().hex[:8]}",
        "uid": int(ctx.uid), "chat_id": int(ctx.chat_id), "created_at": now, "expires_at": now + QUEUE_TTL})
    return Out(ctx.t("rdq_queued", seconds=QUEUE_TTL))


@action("rdq")
async def queue_button(ctx, arg):
    return await join_queue(ctx)


@action("rdj")
async def join_surprise_event(ctx, arg):
    if not await get_char(ctx.uid):
        return Out(alert=ctx.t("not_registered"))
    event = await col("pvp_events").find_one({"_id": arg, "status": "open", "expires_at": {"$gt": int(time.time())}})
    if not event:
        return Out(alert=ctx.t("rdq_event_gone"))
    if await try_cooldown(f"rdj:tap:{arg}:{ctx.uid}", 2):
        return Out(alert=ctx.t("rdq_wait"))
    await col("pvp_events").update_one({"_id": arg, "status": "open"},
                                       {"$addToSet": {"participants": int(ctx.uid)}})
    fresh = await col("pvp_events").find_one({"_id": arg, "status": "open"})
    if not fresh or len(fresh.get("participants") or []) < 2:
        return Out(alert=ctx.t("rdq_event_joined"))
    claimed = await col("pvp_events").find_one_and_update(
        {"_id": arg, "status": "open", "participants.1": {"$exists": True}},
        {"$set": {"status": "matched", "matched_at": int(time.time())}},
        return_document=ReturnDocument.AFTER)
    if not claimed:
        return Out(ctx.t("rdq_event_joined"))
    a, b = claimed["participants"][:2]
    return await _start_pair(ctx, int(claimed["chat_id"]), int(a), int(b))


async def tick(bot):
    """Expire old queue entries and occasionally publish an opt-in surprise duel in an active group."""
    now = int(time.time())
    await col("pvp_queue").delete_many({"expires_at": {"$lte": now}})
    await col("pvp_events").update_many({"status": "open", "expires_at": {"$lte": now}},
                                        {"$set": {"status": "expired"}})
    if await try_cooldown("random_duel_event_tick", EVENT_INTERVAL):
        return
    groups = await col("groups").find({"blocked": {"$ne": True}, "last_active": {"$gte": now - 7 * 86400}}).sort(
        "last_active", -1).limit(100).to_list(100)
    if not groups:
        return
    group = random.choice(groups)
    chat_id = int(group["chat_id"])
    sid = uuid.uuid4().hex[:10]
    event = {"_id": sid, "chat_id": chat_id, "status": "open", "participants": [],
             "created_at": now, "expires_at": now + EVENT_TTL}
    await col("pvp_events").insert_one(event)
    lang = group.get("lang", "fa")
    fa = lang == "fa"
    text = ("⚔️ <b>دوئل ناگهانی SENKA</b>\nدو مبارز اولی که ثبت‌نام کنند، وارد یک دوئل رنکد تصادفی می‌شوند.\nزمان ثبت‌نام: ۵ دقیقه."
            if fa else "⚔️ <b>SENKA Surprise Duel</b>\nThe first two players to join will be matched into a random ranked duel.\nRegistration closes in 5 minutes.")
    button = make_button("⚔️ ورود به دوئل" if fa else "⚔️ Join Duel", make_cb("rdj", sid), "rdj")
    try:
        await bot.send_message(chat_id, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[button]]))
    except TelegramAPIError:
        await col("pvp_events").update_one({"_id": sid}, {"$set": {"status": "failed"}})
