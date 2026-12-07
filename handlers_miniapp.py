"""/app - opens the SENKA Mini App (the separate Node/React web app) inside Telegram.

Needs MINIAPP_URL (public https:// address of the mini-app server, e.g. https://senka-miniapp.up.railway.app).
Telegram only allows web_app buttons in private chats, so in groups the command points the player to the bot's DM."""
import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

from config import settings
from i18n import esc
from service_player import touch_user, user_lang

log = logging.getLogger("senka.miniapp")
router = Router()  # included in main.py BEFORE the core router, whose catch-all text handler would otherwise swallow "/app"


def _url() -> str:
    u = (getattr(settings, "miniapp_url", "") or "").strip()
    return u if u.startswith("https://") else ""


@router.message(Command("app", "miniapp"))
async def on_app(message: Message):
    user = message.from_user
    if user is None or user.is_bot:
        return
    try:
        await touch_user(user)
    except Exception:
        log.exception("touch_user failed in /app")
    fa = (await user_lang(user.id) or "fa") == "fa"

    url = _url()
    if not url:
        log.warning("/app used but MINIAPP_URL is empty or not https://")
        return await message.answer(
            "⚠️ مینی‌اپ هنوز تنظیم نشده. ادمین باید <code>MINIAPP_URL</code> را (با https) در تنظیمات ربات بگذارد."
            if fa else
            "⚠️ The Mini App isn't configured yet. The admin must set <code>MINIAPP_URL</code> (https) in the bot's environment.")

    if message.chat.type != "private":
        me = await message.bot.get_me()
        return await message.answer(
            f"📱 مینی‌اپ فقط در چت خصوصی باز می‌شود: @{esc(me.username or '')}" if fa
            else f"📱 The Mini App only opens in a private chat: @{esc(me.username or '')}")

    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🌀 باز کردن مینی‌اپ سنکا" if fa else "🌀 Open SENKA Mini App",
                             web_app=WebAppInfo(url=url))]])
    await message.answer("📱 <b>SENKA Mini App</b>\n" + ("برای ورود دکمه‌ی زیر را بزن." if fa else "Tap the button below to enter."),
                         reply_markup=kb)
