#!/usr/bin/env python3
"""
SENKA Userbot - ارسال یک پیام تبلیغاتی به Saved Messages با Telethon.

متغیرهای محیطی:
  TELEGRAM_API_HASH      (اجباری)  API Hash
  TELEGRAM_PHONE         (فقط برای اولین ورود)  شماره با کد کشور، مثل +98912xxxxxxx
  TELEGRAM_LOGIN_CODE    (فقط برای اولین ورود)  کد ورودی که تلگرام می‌فرستد
  TELEGRAM_2FA_PASSWORD  (در صورت فعال بودن 2FA)  رمز تأیید دومرحله‌ای
  SENKA_FORCE_RESEND     (اختیاری)  اگر 1 باشد، با وجود ارسال قبلی دوباره می‌فرستد

هیچ input تعاملی استفاده نمی‌شود و هیچ رمزی چاپ نمی‌شود.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

from telethon import TelegramClient
from telethon.errors import (
    ApiIdInvalidError,
    AuthKeyUnregisteredError,
    FloodWaitError,
    PasswordHashInvalidError,
    PhoneCodeExpiredError,
    PhoneCodeInvalidError,
    PhoneNumberBannedError,
    PhoneNumberInvalidError,
    RPCError,
    SessionPasswordNeededError,
    UserDeactivatedBanError,
    UserDeactivatedError,
)

API_ID = 32347586
SESSION_NAME = "senka_session"

BASE_DIR = Path(__file__).resolve().parent
SESSION_PATH = str(BASE_DIR / SESSION_NAME)
LOGIN_STATE_FILE = BASE_DIR / f"{SESSION_NAME}.login.json"
SENT_MARKER_FILE = BASE_DIR / f"{SESSION_NAME}.sent"

MESSAGE_HTML = """⚔️ <b>بلیچ‌فَن‌ها کجایین؟!</b>

اگه همیشه دوست داشتی وارد دنیای <b>BLEACH</b> بشی، وقتشه!

قدرتت رو بساز، زانپاکتوی خودت رو داشته باش و توی دنیای <b>SENKA</b> برای رسیدن به قله بجنگ!

<blockquote>
🔥 <b>منتظرتیم.</b>
</blockquote>━━━━━━━━━━━━━━━━━━

⚔️ <a href="https://t.me/BleachArenaBot">ورود به دنیای SENKA</a>"""


def log(msg: str) -> None:
    print(msg, flush=True)


def env(name: str) -> str:
    return (os.environ.get(name) or "").strip()


async def login(client: TelegramClient) -> bool:
    """ورود غیرتعاملی. True یعنی وارد شدیم، False یعنی باید مرحله بعد انجام شود."""
    phone = env("TELEGRAM_PHONE")
    if not phone:
        log("❌ سشن معتبر پیدا نشد و TELEGRAM_PHONE تنظیم نشده است.")
        log("   برای اولین ورود، شماره را با کد کشور در TELEGRAM_PHONE بگذارید (مثل +98912xxxxxxx).")
        return False

    code = env("TELEGRAM_LOGIN_CODE").replace(" ", "").replace("-", "")

    # مرحله ۱: درخواست کد
    if not code:
        try:
            sent = await client.send_code_request(phone)
        except PhoneNumberInvalidError:
            log("❌ شماره تلفن نامعتبر است. فرمت درست: +98912xxxxxxx")
            return False
        except PhoneNumberBannedError:
            log("❌ این شماره توسط تلگرام مسدود شده است.")
            return False
        except FloodWaitError as e:
            log(f"❌ تلگرام درخواست‌های زیاد را محدود کرده است. {e.seconds} ثانیه بعد دوباره تلاش کنید.")
            return False

        LOGIN_STATE_FILE.write_text(
            json.dumps({"phone": phone, "phone_code_hash": sent.phone_code_hash}),
            encoding="utf-8",
        )
        try:
            os.chmod(LOGIN_STATE_FILE, 0o600)
        except OSError:
            pass
        log("📨 کد ورود به تلگرام شما ارسال شد.")
        log("   حالا مقدار کد را در TELEGRAM_LOGIN_CODE بگذارید و برنامه را دوباره اجرا کنید.")
        return False

    # مرحله ۲: ورود با کد
    try:
        state = json.loads(LOGIN_STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        log("❌ اطلاعات درخواست کد پیدا نشد. ابتدا بدون TELEGRAM_LOGIN_CODE اجرا کنید تا کد جدید ارسال شود.")
        return False
    if state.get("phone") != phone:
        log("❌ شماره تغییر کرده است. بدون TELEGRAM_LOGIN_CODE اجرا کنید تا کد جدید ارسال شود.")
        return False

    try:
        await client.sign_in(phone=phone, code=code, phone_code_hash=state["phone_code_hash"])
    except SessionPasswordNeededError:
        password = env("TELEGRAM_2FA_PASSWORD")
        if not password:
            log("❌ حساب 2FA دارد ولی TELEGRAM_2FA_PASSWORD تنظیم نشده است.")
            return False
        try:
            await client.sign_in(password=password)
        except PasswordHashInvalidError:
            log("❌ رمز تأیید دومرحله‌ای اشتباه است.")
            return False
    except PhoneCodeInvalidError:
        log("❌ کد ورود اشتباه است.")
        return False
    except PhoneCodeExpiredError:
        log("❌ کد منقضی شده است. بدون TELEGRAM_LOGIN_CODE اجرا کنید تا کد جدید بیاید.")
        try:
            LOGIN_STATE_FILE.unlink()
        except OSError:
            pass
        return False

    try:
        LOGIN_STATE_FILE.unlink()
    except OSError:
        pass
    log("✅ ورود موفق بود.")
    return True


async def main() -> int:
    api_hash = env("TELEGRAM_API_HASH")
    if not api_hash:
        log("❌ متغیر محیطی TELEGRAM_API_HASH تنظیم نشده است.")
        return 1

    if SENT_MARKER_FILE.exists() and env("SENKA_FORCE_RESEND") != "1":
        log("ℹ️ پیام قبلاً ارسال شده است و دوباره ارسال نمی‌شود.")
        log("   برای ارسال مجدد، SENKA_FORCE_RESEND=1 را تنظیم کنید.")
        return 0

    client = TelegramClient(
        SESSION_PATH, API_ID, api_hash, connection_retries=3, retry_delay=2, timeout=20
    )

    try:
        try:
            await client.connect()
        except (ConnectionError, OSError, asyncio.TimeoutError) as e:
            log(f"❌ اتصال به تلگرام برقرار نشد ({type(e).__name__}). اینترنت/پروکسی را بررسی کنید.")
            return 1

        if not await client.is_user_authorized():
            if not await login(client):
                return 2

        sent = await client.send_message(
            "me", MESSAGE_HTML, parse_mode="html", link_preview=False
        )
        SENT_MARKER_FILE.write_text(str(sent.id), encoding="utf-8")
        log(f"✅ پیام با موفقیت در Saved Messages ارسال شد (message id: {sent.id}).")
        return 0

    except ApiIdInvalidError:
        log("❌ API_ID یا API_HASH نامعتبر است.")
        return 1
    except AuthKeyUnregisteredError:
        log("❌ سشن دیگر معتبر نیست. فایل senka_session.session را حذف کنید و دوباره وارد شوید.")
        return 1
    except (UserDeactivatedError, UserDeactivatedBanError):
        log("❌ این اکانت غیرفعال یا مسدود شده است.")
        return 1
    except FloodWaitError as e:
        log(f"❌ محدودیت تلگرام: {e.seconds} ثانیه صبر کنید و دوباره اجرا کنید.")
        return 1
    except RPCError as e:
        log(f"❌ خطای تلگرام: {type(e).__name__}")
        return 1
    except (ConnectionError, OSError, asyncio.TimeoutError) as e:
        log(f"❌ مشکل اتصال در حین کار ({type(e).__name__}).")
        return 1
    finally:
        if client.is_connected():
            await client.disconnect()


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        sys.exit(130)
