"""
میدل‌ور ساده ضد اسپم.

برای هر کاربر تعداد پیام‌ها در یک بازه زمانی و فاصله بین دو پیام بررسی می‌شود.
مدیرها از این محدودیت مستثنی هستند.
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

import config

logger = logging.getLogger(__name__)

# سقف تعداد کاربرانی که وضعیت ارسالشان در حافظه نگه داشته می‌شود
MAX_TRACKED_USERS = 5000


class ThrottleMiddleware(BaseMiddleware):
    """جلوگیری از ارسال پشت‌سرهم و انبوه پیام توسط یک کاربر."""

    def __init__(
        self,
        min_interval: float = config.RATE_LIMIT_INTERVAL,
        max_events: int = config.RATE_LIMIT_MAX_EVENTS,
        window: float = config.RATE_LIMIT_WINDOW,
    ) -> None:
        super().__init__()
        self.min_interval = min_interval
        self.max_events = max_events
        self.window = window
        self._events: dict[int, deque[float]] = defaultdict(deque)
        self._last_warning: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None or user.is_bot or user.id in config.ADMIN_IDS:
            return await handler(event, data)

        now = time.monotonic()

        # جلوگیری از رشد بی‌رویه حافظه: حذف کاربران بی‌فعالیت وقتی تعداد زیاد شد
        if len(self._events) > MAX_TRACKED_USERS:
            active = {uid: q for uid, q in self._events.items() if q and now - q[-1] <= self.window}
            self._events = defaultdict(deque, active)
            self._last_warning = {
                uid: ts for uid, ts in self._last_warning.items() if now - ts <= self.window
            }

        events = self._events[user.id]

        # حذف رویدادهای قدیمی‌تر از پنجره زمانی
        while events and now - events[0] > self.window:
            events.popleft()

        # برای کالکبک‌ها (دکمه‌ها) فاصلهٔ حداقلی اعمال نمی‌شود؛ وگرنه کلیک سریع روی
        # «بازگشت» بی‌پاسخ می‌ماند و کاربر چندبار می‌زند. سقف تعداد در پنجره باقی می‌ماند.
        is_callback = isinstance(event, CallbackQuery)
        too_fast = (not is_callback) and bool(events) and (now - events[-1]) < self.min_interval
        too_many = len(events) >= self.max_events

        if too_fast or too_many:
            events.append(now)
            # هر ۱۰ ثانیه حداکثر یک هشدار ارسال می‌شود تا خود هشدار هم اسپم نشود
            last_warning = self._last_warning.get(user.id, 0.0)
            if now - last_warning > 10:
                self._last_warning[user.id] = now
                try:
                    if isinstance(event, Message):
                        await event.answer("🐢 کمی آرام‌تر! لطفاً چند لحظه صبر کن و دوباره تلاش کن.")
                    elif isinstance(event, CallbackQuery):
                        await event.answer("🐢 کمی آرام‌تر! چند لحظه صبر کن.", show_alert=False)
                except Exception:
                    pass
            logger.debug("محدودیت ارسال پیام برای کاربر %s اعمال شد.", user.id)
            return None

        events.append(now)
        return await handler(event, data)
