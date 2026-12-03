"""
هندلر پیام‌های آزاد کاربر و تشخیص کلمات کلیدی.

اگر کاربر از دکمه‌ها استفاده نکند و کلمه‌ای مثل «قیمت» یا «پشتیبانی» بنویسد،
ربات به‌صورت هوشمند واکنش نشان می‌دهد؛ در غیر این صورت راهنمای منو می‌فرستد.
"""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

import config
from data import detect_keyword
from keyboards import inline as kb

router = Router(name="fallback")
logger = logging.getLogger(__name__)


def _keyword_markup(action: str):
    """ساخت دکمه‌های مناسب برای هر نوع کلیدواژه تشخیص داده‌شده."""
    builder = InlineKeyboardBuilder()
    if action == "contact":
        builder.row(InlineKeyboardButton(text="💬 پشتیبانی", url=config.CONTACT_LINK))
    elif action == "services":
        builder.row(InlineKeyboardButton(text="💼 دیدن خدمات و شرایط همکاری", callback_data="services"))
    elif action == "order":
        builder.row(InlineKeyboardButton(text="💼 دیدن خدمات و شرایط", callback_data="services"))
    return builder.as_markup()


@router.message()
async def free_text_handler(message: Message) -> None:
    """پاسخ هوشمند به پیام‌های آزاد کاربران."""
    text = (message.text or "").strip()

    if not text:
        # پیام غیرمتنی در حالت عادی (عکس، استیکر و ...)
        await message.answer(
            "🤖 این نوع پیام رو فعلاً پردازش نمی‌کنم.\n"
            "اگر می‌خوای پیامی بفرستی، از دکمهٔ «پشتیبانی» استفاده کن.\n\n"
            "برای دیدن گزینه‌ها دستور /start را بفرست."
        )
        return

    rule = detect_keyword(text)
    if rule:
        await message.answer(rule["reply"], reply_markup=_keyword_markup(rule["action"]))
        return

    await message.answer(
        "متوجه نشدم 🤔\n\n"
        "برای اینکه سریع‌تر کمکت کنم، از دکمه‌های زیر استفاده کن:\n"
        "• 🗂 نمونه‌کارها رو ببین\n"
        "• 💼 خدمات و شرایط همکاری رو بررسی کن\n"
        "• یا روی «پشتیبانی» بزن تا مستقیم در تلگرام جواب بدم.\n\n"
        "برای شروع دوباره دستور /start را بفرست."
    )


@router.callback_query()
async def expired_callback(callback: CallbackQuery) -> None:
    """پاسخ به دکمه‌های منقضی‌شده یا ناشناخته."""
    await callback.answer("این گزینه دیگه فعال نیست. لطفاً دستور /start را بفرست.", show_alert=False)
