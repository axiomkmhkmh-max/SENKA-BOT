"""Player-facing AI support chat and idea submission."""
import html
import logging
import time

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import settings
from database import col
from service_player import user_lang
from ui import Out, action
import service_ai_support

router = Router()
log = logging.getLogger("senka.ai_support.handlers")


def _fa(lang):
    return lang == "fa"


@action("ais")
async def open_ai_support(ctx, arg):
    await col("inputs").update_one({"user_id": ctx.uid},
        {"$set": {"kind": "ai_support", "at": time.time()}}, upsert=True)
    return Out("پشتیبانی هوشمند SENKA فعال شد. سوالت درباره بازی رو در پیام بعدی بفرست. برای خروج /endsupport را بزن."
               if _fa(ctx.lang) else
               "SENKA AI Support is active. Send your game question in the next message. Use /endsupport to leave.")


@action("ide")
async def open_idea_submission(ctx, arg):
    await col("inputs").update_one({"user_id": ctx.uid},
        {"$set": {"kind": "idea_submission", "at": time.time()}}, upsert=True)
    return Out("ایده‌ات رو در پیام بعدی کامل بنویس تا برای مالک SENKA ارسال بشه."
               if _fa(ctx.lang) else
               "Write your idea in the next message. It will be forwarded to the SENKA owner.")


def _home_kb(lang):
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="پایان گفتگو" if _fa(lang) else "End chat", callback_data="ais_end"),
        InlineKeyboardButton(text="پاک‌کردن گفتگو" if _fa(lang) else "Clear chat", callback_data="ais_clear"),
    ]])


@router.message(Command("support"))
async def support_command(message: Message):
    if message.chat.type != "private" or not message.from_user:
        return
    lang = await user_lang(message.from_user.id) or "en"
    await col("inputs").update_one({"user_id": message.from_user.id},
        {"$set": {"kind": "ai_support", "at": time.time()}}, upsert=True)
    await message.answer(
        "پشتیبانی هوشمند SENKA فعال شد. سوالت درباره بازی رو بفرست. برای خروج /endsupport رو بزن."
        if _fa(lang) else
        "SENKA AI Support is active. Send your game question. Use /endsupport to leave.",
        reply_markup=_home_kb(lang))


@router.message(Command("idea"))
async def idea_command(message: Message):
    if message.chat.type != "private" or not message.from_user:
        return
    lang = await user_lang(message.from_user.id) or "en"
    await col("inputs").update_one({"user_id": message.from_user.id},
        {"$set": {"kind": "idea_submission", "at": time.time()}}, upsert=True)
    await message.answer(
        "ایده‌ات رو در یک پیام کامل بنویس تا برای مالک SENKA ارسال بشه."
        if _fa(lang) else "Write your idea in one complete message. It will be sent to the SENKA owner.")


@router.message(Command("endsupport"))
async def end_support(message: Message):
    if not message.from_user:
        return
    await col("inputs").delete_one({"user_id": message.from_user.id})
    lang = await user_lang(message.from_user.id) or "en"
    await message.answer("گفتگوی پشتیبانی پایان یافت." if _fa(lang) else "Support chat ended.")


@router.callback_query(F.data.in_({"ais_end", "ais_clear"}))
async def support_buttons(call: CallbackQuery):
    uid = call.from_user.id
    lang = await user_lang(uid) or "en"
    if call.data == "ais_end":
        await col("inputs").delete_one({"user_id": uid})
        await call.answer("پایان یافت" if _fa(lang) else "Ended")
        if call.message:
            await call.message.answer("گفتگوی پشتیبانی پایان یافت." if _fa(lang) else "Support chat ended.")
    else:
        await service_ai_support.clear_history(uid)
        await call.answer("گفتگو پاک شد." if _fa(lang) else "Conversation cleared.")


class PendingSupportFilter:
    async def __call__(self, message: Message) -> bool:
        if message.chat.type != "private" or not message.from_user or not message.text or message.text.startswith("/"):
            return False
        pending = await col("inputs").find_one({"user_id": message.from_user.id}, {"kind": 1})
        return bool(pending and pending.get("kind") in {"ai_support", "idea_submission"})


@router.message(F.text, PendingSupportFilter())
async def pending_support_text(message: Message):
    if message.chat.type != "private" or not message.from_user or message.text.startswith("/"):
        return
    uid = message.from_user.id
    pending = await col("inputs").find_one({"user_id": uid})
    if not pending or pending.get("kind") not in {"ai_support", "idea_submission"}:
        return
    lang = await user_lang(uid) or "en"
    text = message.text.strip()
    if not text:
        return
    if pending["kind"] == "idea_submission":
        if len(text) < 10:
            await message.answer("ایده رو کمی کامل‌تر بنویس (حداقل ۱۰ کاراکتر)." if _fa(lang) else "Please add a little more detail (at least 10 characters).")
            return
        if not settings.owner_id:
            await message.answer("شناسه مالک در تنظیمات ربات ثبت نشده؛ ایده ذخیره شد اما ارسال نشد." if _fa(lang) else "Owner ID is not configured. The idea was saved but not forwarded.")
            await col("player_ideas").insert_one({"user_id": uid, "username": message.from_user.username,
                "name": message.from_user.full_name, "text": text[:4000], "created_at": time.time(), "status": "pending"})
            await col("inputs").delete_one({"user_id": uid})
            return
        doc = {"user_id": uid, "username": message.from_user.username, "name": message.from_user.full_name,
               "text": text[:4000], "created_at": time.time(), "status": "sent"}
        result = await col("player_ideas").insert_one(doc)
        owner_text = ("پیشنهاد جدید برای SENKA\n"
            f"از: {html.escape(message.from_user.full_name)} (@{html.escape(message.from_user.username or 'بدون‌آیدی')})\n"
            f"شناسه: <code>{uid}</code>\n"
            f"کد پیشنهاد: <code>{result.inserted_id}</code>\n\n{html.escape(text[:4000])}")
        try:
            await message.bot.send_message(settings.owner_id, owner_text)
        except Exception:
            log.exception("Could not forward player idea to owner")
            await col("player_ideas").update_one({"_id": result.inserted_id}, {"$set": {"status": "delivery_failed"}})
            await message.answer("ایده ذخیره شد، اما ارسال به مالک ناموفق بود. بعداً دوباره تلاش می‌کنیم." if _fa(lang) else "Your idea was saved, but forwarding failed. The team can retry.")
            await col("inputs").delete_one({"user_id": uid})
            return
        await col("inputs").delete_one({"user_id": uid})
        await message.answer("ایده‌ات با موفقیت برای مالک SENKA ارسال شد. ممنون از پیشنهادت." if _fa(lang) else "Your idea was sent to the SENKA owner. Thanks for contributing.")
        return
    if len(text) > 3000:
        await message.answer("پیامت رو کوتاه‌تر کن (حداکثر ۳۰۰۰ کاراکتر)." if _fa(lang) else "Please shorten your message (maximum 3,000 characters).")
        return
    await message.bot.send_chat_action(message.chat.id, "typing")
    reply = await service_ai_support.answer(uid, text)
    await message.answer(reply, reply_markup=_home_kb(lang))


@router.message(Command("supportstop"))
async def support_stop_alias(message: Message):
    await end_support(message)
