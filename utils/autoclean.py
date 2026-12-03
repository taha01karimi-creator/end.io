"""
نگه‌داشتن تاریخچهٔ پیام‌های چت و محافظت از پیام‌های مهم.

• هیچ پیامی از چت کاربر حذف نمی‌شود؛ نه پیام مشتری و نه پیام ربات.
• پیام‌های مهم مثل کد رهگیری علامت‌گذاری می‌شوند تا ویرایش هم نشوند.
• همهٔ پیام‌ها همچنان در دیتابیس ثبت می‌شوند و در پنل مدیریت دیده می‌شوند.
"""

from __future__ import annotations

import logging
from collections import deque

from aiogram import Bot
from aiogram.methods import (
    CopyMessage,
    SendAnimation,
    SendAudio,
    SendDocument,
    SendMessage,
    SendPhoto,
    SendSticker,
    SendVideo,
    SendVideoNote,
    SendVoice,
)
from aiogram.types import Message

import config

logger = logging.getLogger(__name__)

# سقف تعداد چت‌هایی که تاریخچه‌شان در حافظه نگه داشته می‌شود
MAX_TRACKED_CHATS = 2000
MAX_QUEUE = 200

SEND_METHODS = (
    SendMessage,
    SendPhoto,
    SendDocument,
    SendVideo,
    SendAnimation,
    SendVoice,
    SendAudio,
    SendSticker,
)

# نشانه‌های پیام‌های مهم که نباید پاک شوند
IMPORTANT_MARKERS = (
    "CL-",
    "کد رهگیری",
    "شماره پیگیری",
    "جزئیات پروژه",
    "پروژه ثبت شد",
)

# chat_id -> deque[(message_id, keep)]
_history: dict[int, deque[tuple[int, bool]]] = {}


def is_important(text: str | None) -> bool:
    """آیا متن پیام شامل کد رهگیری یا اطلاعات مهم است؟"""
    value = text or ""
    return any(marker in value for marker in IMPORTANT_MARKERS)


def _prune_chats() -> None:
    """جلوگیری از رشد حافظه وقتی چت‌های زیادی ثبت شده‌اند."""
    if len(_history) <= MAX_TRACKED_CHATS:
        return
    for chat_id in list(_history.keys())[: len(_history) - MAX_TRACKED_CHATS]:
        _history.pop(chat_id, None)


async def _prune(bot: Bot, chat_id: int) -> None:
    """هیچ پیامی را حذف نمی‌کند؛ فقط صف داخلی را محدود نگه می‌دارد."""
    queue = _history.get(chat_id)
    if queue and len(queue) > MAX_QUEUE:
        _history[chat_id] = deque(list(queue)[-MAX_QUEUE:], maxlen=MAX_QUEUE)


def promote(chat_id: int | None, message_id: int | None) -> None:
    """ثبت یک پیام به‌عنوان مهم؛ این پیام حتی اگر بعداً ویرایش شود پاک نمی‌شود."""
    if chat_id is None or message_id is None:
        return

    chat_id = int(chat_id)
    if chat_id in config.ADMIN_IDS:
        return

    queue = _history.get(chat_id)
    if queue is None:
        queue = deque(maxlen=MAX_QUEUE)
        _history[chat_id] = queue
        _prune_chats()

    message_id = int(message_id)
    for index, (stored_id, _keep) in enumerate(queue):
        if stored_id == message_id:
            queue[index] = (stored_id, True)
            return
    queue.append((message_id, True))


def is_protected(chat_id: int | None, message_id: int | None) -> bool:
    """آیا این پیام قبلاً مهم تشخیص داده شده و نباید ویرایش یا حذف شود؟"""
    if chat_id is None or message_id is None:
        return False
    queue = _history.get(int(chat_id))
    if not queue:
        return False
    return any(mid == int(message_id) and keep for mid, keep in queue)


async def track(
    bot: Bot,
    chat_id: int | None,
    message_id: int | None,
    keep: bool = False,
) -> None:
    """ثبت یک پیام در تاریخچهٔ چت برای محافظت از پیام‌های مهم."""
    if chat_id is None or message_id is None:
        return

    chat_id = int(chat_id)
    # چت مدیرها (پنل مدیریت) پاک نمی‌شود
    if chat_id in config.ADMIN_IDS:
        return

    queue = _history.get(chat_id)
    if queue is None:
        queue = deque(maxlen=MAX_QUEUE)
        _history[chat_id] = queue
        _prune_chats()

    queue.append((int(message_id), bool(keep)))
    await _prune(bot, chat_id)


def forget(chat_id: int | None = None) -> None:
    """پاک کردن تاریخچهٔ حافظه (برای ریست کامل از پنل)."""
    if chat_id is None:
        _history.clear()
    else:
        _history.pop(int(chat_id), None)


class CleanBot(Bot):
    """رباتی که پیام‌های ارسالی را برای محافظت از پیام‌های مهم ثبت می‌کند."""

    async def __call__(self, method, request_timeout=None):
        result = await super().__call__(method, request_timeout)
        try:
            await self._track_method(method, result)
        except Exception:
            logger.debug("ثبت پیام ارسالی برای پاک‌سازی خودکار ناموفق بود.", exc_info=True)
        return result

    async def _track_method(self, method, result) -> None:
        """تشخیص پیام‌های ارسالی ربات و ثبت آن‌ها."""
        if isinstance(method, CopyMessage):
            await track(self, method.chat_id, getattr(result, "message_id", None))
            return

        if isinstance(method, SEND_METHODS) and isinstance(result, Message):
            text = result.text or result.caption
            await track(
                self,
                result.chat.id,
                result.message_id,
                keep=is_important(text),
            )
