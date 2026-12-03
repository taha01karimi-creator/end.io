"""
نقطه شروع ربات کدلاین.

وظایف این فایل:
• راه‌اندازی لاگ‌گیری
• ساخت ربات و دیسپچر
• ثبت میدل‌ورها و روترها
• مدیریت خطاها و خاموش‌شدن تمیز
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramUnauthorizedError
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    BotCommand,
    BotCommandScopeChat,
    BotCommandScopeDefault,
    ErrorEvent,
)

import config
from data import PROMO
from database import db
from handlers import admin, fallback, order, start
from middlewares.access import AccessGuardMiddleware
from middlewares.mediaguard import MediaGuardMiddleware
from middlewares.throttle import ThrottleMiddleware
from middlewares.tracker import ChatLogMiddleware
from utils.autoclean import CleanBot

logger = logging.getLogger(__name__)


class RedactTokenFilter(logging.Filter):
    """پاک کردن توکن ربات از متن همهٔ لاگ‌ها تا در فایل لاگ لو نرود."""

    def __init__(self, secret: str) -> None:
        super().__init__()
        self.secret = (secret or "").strip()

    def filter(self, record: logging.LogRecord) -> bool:
        if not self.secret:
            return True
        try:
            message = record.getMessage()
        except Exception:
            return True
        if self.secret in message:
            record.msg = message.replace(self.secret, "***")
            record.args = ()
        return True


def setup_logging() -> None:
    """تنظیم لاگ‌گیری در فایل و کنسول."""
    config.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.LOG_FILE.touch(exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger()
    root.setLevel(getattr(logging, config.LOG_LEVEL, logging.INFO))
    root.handlers.clear()

    file_handler = RotatingFileHandler(
        config.LOG_FILE, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(RedactTokenFilter(config.BOT_TOKEN))
    root.addHandler(file_handler)

    # در ویندوز، کنسول ممکن است با ایموجی‌ها مشکل داشته باشد؛ خروجی را utf-8 می‌کنیم
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(RedactTokenFilter(config.BOT_TOKEN))
    root.addHandler(console_handler)

    # لاگ‌های پرحجم کتابخانه‌ها را کم‌تر می‌کنیم
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)


def secure_local_files() -> None:
    """دسترسی فایل‌های حساس (توکن، لاگ و دیتابیس) را فقط برای خود برنامه باز می‌گذارد."""
    if os.name == "nt":
        return
    for path in (config.BASE_DIR / ".env", config.LOG_FILE, config.DB_PATH):
        try:
            if path.exists():
                path.chmod(0o600)
        except OSError:
            logger.debug("تعیین دسترسی فایل %s ممکن نبود.", path)


async def set_commands(bot: Bot) -> None:
    """ثبت دستورهای ربات در منوی تلگرام."""
    user_commands = [
        BotCommand(command="start", description="شروع ربات"),
    ]
    try:
        await bot.set_my_commands(user_commands, scope=BotCommandScopeDefault())
    except Exception as error:
        logger.warning("ثبت دستورهای عمومی ناموفق بود: %s", error)

    admin_commands = user_commands + [
        BotCommand(command="admin", description="پنل مدیریت"),
        BotCommand(command="broadcast", description="ارسال پیام همگانی"),
    ]
    for admin_id in sorted(config.ADMIN_IDS):
        try:
            await bot.set_my_commands(admin_commands, scope=BotCommandScopeChat(chat_id=admin_id))
        except Exception:
            logger.warning("ثبت دستورهای مدیریتی برای %s ناموفق بود.", admin_id)


def build_dispatcher() -> Dispatcher:
    """ساخت دیسپچر، ثبت میدل‌ورها و روترها."""
    dp = Dispatcher(storage=MemoryStorage())

    # مسدود کردن ویدیو و گیف (حافظه و ترافیک سرور محدود است)
    dp.message.outer_middleware(MediaGuardMiddleware())

    # کنترل دسترسی: بلاک کاربران و ثبت تلاش غیرمجاز ورود به پنل
    # (قبل از ثبت پیام‌ها، تا کاربر بلاک‌شده نتواند دیتابیس را با پیام پر کند)
    dp.message.outer_middleware(AccessGuardMiddleware())
    dp.callback_query.outer_middleware(AccessGuardMiddleware())

    # میدل‌ور ثبت کاربر، پیام‌ها و کلیک روی دکمه‌ها (برای مشاهده همه فعالیت‌ها در پنل)
    dp.message.outer_middleware(ChatLogMiddleware())
    dp.callback_query.outer_middleware(ChatLogMiddleware())

    # میدل‌ور ضد اسپم
    dp.message.outer_middleware(ThrottleMiddleware())
    dp.callback_query.outer_middleware(ThrottleMiddleware())

    # ترتیب روترها مهم است: پنل مدیریت اول، سپس منو، سفارش، ارتباط و در آخر fallback
    dp.include_router(admin.router)
    dp.include_router(start.router)
    dp.include_router(order.router)
    dp.include_router(fallback.router)

    @dp.errors()
    async def error_handler(event: ErrorEvent) -> bool:
        """گرفتن خطاهای پیش‌بینی‌نشده تا ربات هیچ‌وقت کرش نکند."""
        logger.error("خطای پیش‌بینی‌نشده در پردازش آپدیت", exc_info=event.exception)
        try:
            if event.update.message:
                await event.update.message.answer(
                    "⚠️ یه خطای غیرمنتظره رخ داد. لطفاً دوباره تلاش کن یا دستور /start را بفرست."
                )
            elif event.update.callback_query:
                await event.update.callback_query.answer(
                    "⚠️ خطایی رخ داد. لطفاً دوباره تلاش کن.", show_alert=True
                )
        except Exception:
            logger.debug("ارسال پیام خطا به کاربر ممکن نبود.")
        return True

    return dp


async def wait_for_telegram(bot: Bot):
    """تلاش مداوم برای اتصال به تلگرام؛ اگر پروکسی خاموش باشد ربات نمی‌میرد."""
    attempt = 0
    while True:
        try:
            return await bot.get_me()
        except TelegramUnauthorizedError:
            logger.error("توکن ربات نامعتبر است. مقدار BOT_TOKEN را در .env بررسی کن.")
            return None
        except Exception as error:
            attempt += 1
            if attempt == 1:
                logger.error("اتصال به تلگرام برقرار نشد: %s", error)
                logger.error(
                    "اگر پروکسی محلی خاموش است آن را روشن کن؛ تنظیم فعلی PROXY_URL: %s",
                    config.PROXY_URL or "خالی (اتصال مستقیم)",
                )
            elif attempt % 12 == 0:
                logger.warning(
                    "هنوز به تلگرام وصل نشدم (تلاش %s)؛ پروکسی/VPN را بررسی می‌کنم و دوباره تلاش می‌کنم.",
                    attempt,
                )
            await asyncio.sleep(5)


async def main() -> None:
    """اجرای اصلی ربات."""
    setup_logging()

    if not config.BOT_TOKEN:
        logger.error(
            "توکن ربات تنظیم نشده است. فایل .env را باز کن و مقدار BOT_TOKEN را از BotFather وارد کن."
        )
        return

    secure_local_files()
    if not config.ADMIN_IDS:
        logger.warning(
            "ADMIN_ID در .env تنظیم نشده است؛ پنل مدیریت فقط با تعیین آیدی عددی در دسترس می‌شود."
        )

    await db.init_db()

    # اعلامیهٔ صفحهٔ شروع یک‌بار با متن جدید همگام می‌شود؛ بعد از آن مدیر می‌تواند آزادانه تغییرش بدهد.
    try:
        announcement_version = int(await db.get_setting("announcement_version") or 0)
    except (TypeError, ValueError):
        announcement_version = 0
    if announcement_version < 3:
        await db.set_setting("announcement", PROMO["announcement"])
        await db.set_setting("announcement_version", "3")

    # اگر در .env پروکسی تنظیم شده باشد، همه درخواست‌ها از آن عبور می‌کنند
    session = AiohttpSession(proxy=config.PROXY_URL or None)
    # CleanBot پیام‌های ارسالی را برای محافظت از پیام‌های مهم ثبت می‌کند و چیزی را حذف نمی‌کند
    bot = CleanBot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        session=session,
    )
    dp = build_dispatcher()

    me = await wait_for_telegram(bot)
    if me is None:
        await bot.session.close()
        return

    logger.info("ربات @%s با موفقیت راه‌اندازی شد.", me.username)
    await set_commands(bot)

    try:
        # پیام‌هایی که هنگام خاموش بودن ربات آمده‌اند حذف نشوند و بعد از اتصال پردازش شوند
        try:
            await bot.delete_webhook(drop_pending_updates=False)
        except Exception as error:
            logger.warning("حذف وبهوک قبلی ناموفق بود؛ polling دوباره تلاش می‌کند: %s", error)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        logger.info("ربات متوقف شد.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("\nربات متوقف شد. خدانگهدار!")
