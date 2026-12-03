"""
میدل‌ور جلوگیری از ارسال ویدیو و گیف.

حافظه و ترافیک سرور محدود است؛ بنابراین ویدیو، ویدیوپیام و گیف نه دریافت
می‌شود و نه در ارسال همگانی پذیرفته می‌شود.
"""

from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

logger = logging.getLogger(__name__)

BLOCKED_TYPES = {"video", "video_note", "animation"}

BLOCK_TEXT = (
    "⛔ ارسال ویدیو و گیف در این ربات بسته است.\n\n"
    "برای صرفه‌جویی در فضای سرور، لطفاً توضیحات پروژه رو متنی بفرست؛ "
    "می‌تونی عکس یا فایل هم بفرستی."
)


class MediaGuardMiddleware(BaseMiddleware):
    """رد کردن پیام‌های ویدیویی قبل از رسیدن به هندلرها."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Message) and event.content_type in BLOCKED_TYPES:
            logger.info(
                "پیام ویدیویی از کاربر %s رد شد.",
                getattr(event.from_user, "id", "?"),
            )
            try:
                await event.answer(BLOCK_TEXT)
            except Exception:
                logger.debug("ارسال پیام مسدود بودن ویدیو ممکن نبود.")
            return None
        return await handler(event, data)
