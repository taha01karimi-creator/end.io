"""
میدل‌ور ثبت کاربران و همه پیام‌ها.

هر پیامی که به ربات برسد (متن، عکس، فایل و ...) در دیتابیس ذخیره می‌شود
تا مدیر بتواند از داخل پنل مدیریت، تمام گفتگوهای ربات را ببیند.
"""

from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from database import db
from utils.helpers import describe_callback, describe_message

logger = logging.getLogger(__name__)


class ChatLogMiddleware(BaseMiddleware):
    """ثبت اطلاعات کاربر و متن/نوع پیام او در دیتابیس."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Message) and event.from_user and not event.from_user.is_bot:
            try:
                user = event.from_user
                await db.add_or_update_user(user.id, user.full_name, user.username or "")
                kind, text = describe_message(event)
                # محدود کردن حجم متن ذخیره‌شده برای جلوگیری از پر شدن دیتابیس
                await db.log_message(user.id, "in", kind, text[:4000])
            except Exception:
                # خطای ثبت نباید مانع پاسخ‌دهی ربات به کاربر شود
                logger.exception("خطا در ثبت پیام کاربر در دیتابیس")

        elif isinstance(event, CallbackQuery) and event.from_user and not event.from_user.is_bot:
            try:
                user = event.from_user
                await db.add_or_update_user(user.id, user.full_name, user.username or "")
                action = describe_callback(event.data)
                # کلیک روی دکمه‌ها هم مثل پیام در پنل گفتگوها ثبت می‌شود
                await db.log_message(user.id, "in", "callback", action[:4000])
            except Exception:
                logger.exception("خطا در ثبت کلیک کاربر در دیتابیس")

        return await handler(event, data)
