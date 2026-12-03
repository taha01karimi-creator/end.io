"""
میدل‌ور کنترل دسترسی و امنیت پنل.

• کاربر بلاک‌شده هیچ پاسخی از ربات نمی‌گیرد (فقط مدیرها مستثنی هستند).
• هر تلاش غیرمجاز برای ورود به پنل مدیریت یا استفاده از دکمه‌های ادمین
  در گزارش اقدامات پنل ثبت می‌شود تا سابقهٔ امنیتی باقی بماند.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

import config
from database import db
from keyboards import inline as kb

logger = logging.getLogger(__name__)

# مدت اعتبار کش وضعیت بلاک هر کاربر (ثانیه)
BLOCK_CACHE_TTL = 30.0
# فاصلهٔ ثبت تلاش غیرمجاز تکراری برای هر کاربر (ثانیه)
ATTEMPT_LOG_INTERVAL = 60.0
# فاصلهٔ ارسال پیام «محدود شده‌اید» برای هر کاربر (ثانیه)
BLOCKED_NOTICE_INTERVAL = 120.0
MAX_CACHE = 5000
# user_id -> زمان آخرین ارسال پیام محدودیت
_notice_sent: dict[int, float] = {}

# user_id -> (is_blocked, checked_at)
_block_cache: dict[int, tuple[bool, float]] = {}
# user_id -> last logged attempt
_attempt_logged: dict[int, float] = {}


def invalidate(user_id: int) -> None:
    """پاک کردن کش وضعیت یک کاربر تا تغییر بلاک فوراً اعمال شود."""
    _block_cache.pop(int(user_id), None)


async def _is_blocked(user_id: int) -> bool:
    """بررسی بلاک بودن کاربر با کش کوتاه‌مدت برای کم کردن فشار روی دیتابیس."""
    now = time.monotonic()
    cached = _block_cache.get(user_id)
    if cached and now - cached[1] < BLOCK_CACHE_TTL:
        return cached[0]

    if len(_block_cache) > MAX_CACHE:
        _block_cache.clear()

    row = await db.get_user(user_id)
    blocked = bool(row["is_blocked"]) if row is not None else False
    _block_cache[user_id] = (blocked, now)
    return blocked


def _is_start_event(event: TelegramObject) -> bool:
    """آیا رویداد، شروع دوبارهٔ ربات است؟"""
    if isinstance(event, Message):
        text = (event.text or "").strip().lower()
        return text.startswith("/start")
    if isinstance(event, CallbackQuery):
        return (event.data or "") in {"start", "menu"}
    return False


async def _notify_blocked(event: TelegramObject, user_id: int) -> None:
    """اطلاع دادن یک‌بارهٔ محدودیت همراه دکمهٔ صحبت با پشتیبان."""
    now = time.monotonic()
    if now - _notice_sent.get(user_id, 0.0) < BLOCKED_NOTICE_INTERVAL:
        return
    _notice_sent[user_id] = now
    if len(_notice_sent) > MAX_CACHE:
        _notice_sent.clear()
    try:
        if isinstance(event, Message):
            await event.answer(kb.BLOCKED_TEXT, reply_markup=kb.blocked_kb())
        elif isinstance(event, CallbackQuery):
            await event.answer("⛔ دسترسی شما محدود شده است.", show_alert=True)
    except Exception:
        logger.debug("ارسال پیام محدودیت به کاربر %s ناموفق بود.", user_id)


def _is_admin_attempt(event: TelegramObject) -> bool:
    """آیا رویداد تلاشی برای ورود به بخش مدیریت است؟"""
    if isinstance(event, CallbackQuery):
        return (event.data or "").startswith("a:")
    if isinstance(event, Message):
        text = (event.text or "").strip().lower()
        return text.startswith("/admin") or text.startswith("/broadcast")
    return False


async def _log_attempt(user_id: int, detail: str) -> None:
    """ثبت تلاش غیرمجاز؛ برای جلوگیری از پر شدن لاگ، حداکثر هر ۱ دقیقه یک بار."""
    now = time.monotonic()
    last = _attempt_logged.get(user_id, 0.0)
    if now - last < ATTEMPT_LOG_INTERVAL:
        return
    _attempt_logged[user_id] = now
    if len(_attempt_logged) > MAX_CACHE:
        _attempt_logged.clear()
    try:
        await db.log_admin_action(user_id, "تلاش غیرمجاز برای ورود به پنل", detail[:120])
    except Exception:
        logger.debug("ثبت تلاش غیرمجاز ناموفق بود.", exc_info=True)


class AccessGuardMiddleware(BaseMiddleware):
    """جلوگیری از استفادهٔ کاربر بلاک‌شده و ثبت تلاش‌های غیرمجاز ادمین."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None or user.is_bot or user.id in config.ADMIN_IDS:
            return await handler(event, data)

        # تلاش غیرمجاز برای دسترسی به پنل مدیریت
        if _is_admin_attempt(event):
            if isinstance(event, Message):
                await _log_attempt(user.id, (event.text or "")[:120])
                try:
                    await event.answer("⛔ این بخش فقط برای مدیر ربات است.")
                except Exception:
                    pass
                return None
            await _log_attempt(
                user.id,
                getattr(event, "data", "")[:120],
            )
            try:
                await event.answer("⛔ این بخش فقط برای مدیر ربات است.", show_alert=True)
            except Exception:
                pass
            return None

        try:
            if await _is_blocked(user.id):
                # برای /start یک‌بار توضیح می‌دهیم و راه ارتباط با پشتیبانی را باز می‌کنیم
                if _is_start_event(event):
                    await _notify_blocked(event, user.id)
                elif isinstance(event, CallbackQuery):
                    try:
                        await event.answer("⛔ دسترسی شما به ربات محدود شده است.", show_alert=True)
                    except Exception:
                        pass
                return None
        except Exception:
            logger.debug("بررسی وضعیت بلاک کاربر %s ناموفق بود.", user.id, exc_info=True)

        return await handler(event, data)
