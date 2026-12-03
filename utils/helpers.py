"""
ابزارهای کمکی مشترک ربات.

شامل: قالب‌بندی متن‌های فارسی، فرار دادن HTML، تولید شماره پیگیری،
نمایش امن پیام‌ها و ارسال پیام به مدیرها.
"""

from __future__ import annotations

import html
import logging
import random
from datetime import datetime
from typing import Any

from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import Message

import config
from utils import autoclean

logger = logging.getLogger(__name__)

# برچسب فارسی وضعیت پروژه‌ها
STATUS_LABELS: dict[str, str] = {
    "pending": "🕓 در انتظار بررسی",
    "reviewing": "🔍 در حال بررسی",
    "accepted": "✅ پذیرفته شد",
    "rejected": "❌ رد شد",
}

# نام فارسی انواع پیام‌ها برای نمایش در پنل گفتگوها
MESSAGE_KIND_LABELS: dict[str, str] = {
    "text": "متن",
    "photo": "عکس",
    "video": "ویدیو",
    "voice": "پیام صوتی",
    "audio": "فایل صوتی",
    "document": "فایل",
    "sticker": "استیکر",
    "animation": "گیف",
    "video_note": "ویدیو پیام",
    "location": "موقعیت مکانی",
    "contact": "مخاطب",
    "poll": "نظرسنجی",
    "dice": "تاس",
    "callback": "کلیک روی دکمه",
    "other": "پیام",
}


def esc(value: Any) -> str:
    """فرار دادن کاراکترهای HTML تا متن کاربر باعث خطای پارس نشود."""
    return html.escape(str(value if value is not None else ""), quote=False)


def shorten(text: str, limit: int = 40) -> str:
    """کوتاه کردن متن برای استفاده در دکمه‌ها."""
    clean = " ".join(str(text).split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def describe_callback(callback_data: str | None) -> str:
    """تبدیل داده خام دکمه به یک توضیح فارسی برای گزارش گفتگو."""
    raw = (callback_data or "").strip()
    if not raw:
        return "کلیک روی دکمه"

    simple = {
        "start": "بازگشت به صفحه شروع",
        "menu": "بازگشت به صفحه شروع",
        "portfolio": "مشاهده نمونه‌کارها",
        "services": "مشاهده خدمات",
        "order_start": "شروع ثبت پروژه",
        "order_confirm": "تایید و ثبت پروژه",
        "order_cancel": "لغو ثبت پروژه",
        "phone_ok": "تایید شماره تماس",
        "phone_edit": "اصلاح شماره تماس",
        "contact": "باز کردن ارتباط با پشتیبانی",
        "contact_write": "نوشتن پیام برای پشتیبانی",
        "contact_cancel": "لغو نوشتن پیام",
        "faq": "مشاهده سوالات متداول",
        "problem": "گزارش مشکل",
        "noop": "کلیک روی دکمه بدون عملیات",
    }
    if raw in simple:
        return simple[raw]

    try:
        if raw.startswith("pf:"):
            from data import get_portfolio_item

            item = get_portfolio_item(raw.split(":", 1)[1])
            return f"مشاهده نمونه‌کار: {item['title']}" if item else "مشاهده نمونه‌کار"
        if raw.startswith("cat:"):
            from data import get_category

            category = get_category(raw.split(":", 1)[1])
            return f"انتخاب دسته: {category['title']}" if category else "انتخاب دسته خدمات"
        if raw.startswith("svc:"):
            from data import get_service

            service = get_service(raw.split(":", 1)[1])
            return f"مشاهده خدمت: {service['title']}" if service else "مشاهده خدمت"
        if raw.startswith("order_service:"):
            from data import get_service

            service = get_service(raw.split(":", 1)[1])
            return f"انتخاب خدمت: {service['title']}" if service else "انتخاب خدمت"
        if raw.startswith("faq:"):
            from data import FAQ

            index = int(raw.split(":", 1)[1])
            return f"مشاهده سوال: {FAQ[index]['question']}" if 0 <= index < len(FAQ) else "مشاهده سوال متداول"
        if raw.startswith("budget:"):
            return "انتخاب بودجه تقریبی"
        if raw.startswith("deadline:"):
            return "انتخاب زمان تحویل"
    except (IndexError, ValueError, KeyError):
        pass

    if raw.startswith("a:"):
        return "اقدام در پنل مدیریت"
    return f"کلیک روی دکمه ({shorten(raw, 40)})"


def now_str() -> str:
    """تاریخ و ساعت فعلی به‌صورت رشته قابل خواندن."""
    return datetime.now().strftime("%Y/%m/%d - %H:%M")


def today_prefix() -> str:
    """پیشوند تاریخ امروز برای فیلتر کردن پروژه‌های امروز."""
    return datetime.now().strftime("%Y/%m/%d") + "%"


def generate_tracking_code() -> str:
    """ساخت یک شماره پیگیری یکتا مثل CL-8K3M2Q."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "CL-" + "".join(random.choices(alphabet, k=6))


def describe_message(message: Message) -> tuple[str, str]:
    """تشخیص نوع پیام و استخراج متن یا توضیح جایگزین آن."""
    content_type = message.content_type or "other"
    kind = content_type if content_type in MESSAGE_KIND_LABELS else "other"
    text = message.text or message.caption or ""
    if not text:
        text = f"[{MESSAGE_KIND_LABELS[kind]}]"
    return kind, text


def display_name(full_name: str | None, username: str | None = "", user_id: int | None = None) -> str:
    """ساخت نام نمایشی کاربر همراه با نام کاربری و آیدی عددی."""
    name = (full_name or "کاربر").strip()
    username_part = f" (@{username})" if username else ""
    id_part = f" | {user_id}" if user_id is not None else ""
    return f"{name}{username_part}{id_part}"


CAPTION_LIMIT = 1000


def _not_modified(error: Exception) -> bool:
    """آیا خطا فقط به این معناست که محتوای پیام تغییری نکرده است؟"""
    return "not modified" in str(error).lower()


async def safe_edit(message: Message, text: str, reply_markup=None) -> None:
    """
    ویرایش همان پیام قبلی؛ بدون حذف و بدون فرستادن دوبارهٔ صفحه.

    پیام‌های مهم (کد رهگیری و جزئیات پروژه) هیچ‌وقت ویرایش نمی‌شوند؛ برای همین
    منوی تازه در پیامی جدا نمایش داده می‌شود تا خودِ پیام مهم دست‌نخورده بماند.
    """
    current = message.text or message.caption or ""
    protected = autoclean.is_important(current) or autoclean.is_protected(
        getattr(message.chat, "id", None), message.message_id
    )
    if protected:
        await message.answer(text=text, reply_markup=reply_markup)
        return

    is_media = bool(
        getattr(message, "photo", None)
        or getattr(message, "video", None)
        or getattr(message, "animation", None)
        or getattr(message, "document", None)
        or message.caption is not None
    )

    if is_media and len(text) <= CAPTION_LIMIT:
        try:
            await message.edit_caption(caption=text, reply_markup=reply_markup)
            return
        except TelegramBadRequest as error:
            if _not_modified(error):
                return

    if not is_media:
        try:
            await message.edit_text(text=text, reply_markup=reply_markup)
            return
        except TelegramBadRequest as error:
            if _not_modified(error):
                return

    # ویرایش ممکن نبود (مثلاً متن بلندتر از کپشن بود)؛ پیام قبلی حذف نمی‌شود.
    logger.debug("ویرایش پیام ممکن نبود؛ صفحهٔ تازه بدون حذف پیام قبلی ارسال می‌شود.")
    await message.answer(text=text, reply_markup=reply_markup)


async def show(callback, text: str, reply_markup=None) -> None:
    """نمایش یک صفحه در پاسخ به کالکبک؛ اگر پیام قابل ویرایش نبود پیام جدید ارسال می‌شود."""
    if callback.message:
        await safe_edit(callback.message, text, reply_markup)
    else:
        await callback.bot.send_message(callback.from_user.id, text, reply_markup=reply_markup)


async def notify_admins(bot, text: str, reply_markup=None) -> list[Message]:
    """ارسال یک پیام به همه مدیرها؛ خطای یک مدیر مانع بقیه نمی‌شود."""
    sent: list[Message] = []
    for admin_id in sorted(config.ADMIN_IDS):
        try:
            sent.append(await bot.send_message(admin_id, text, reply_markup=reply_markup))
        except TelegramForbiddenError:
            logger.warning("مدیر %s هنوز ربات را استارت نکرده یا آن را بلاک کرده است.", admin_id)
        except Exception:
            logger.exception("خطا در ارسال پیام به مدیر %s", admin_id)
    return sent


def format_order_card(order: Any) -> str:
    """ساخت متن کامل و مرتب یک پروژه برای نمایش در پنل مدیریت."""
    status = STATUS_LABELS.get(order["status"], str(order["status"]))
    lines = [
        f"🧾 <b>پروژه {esc(order['code'])}</b>",
        f"وضعیت: {status}",
        "",
        f"👤 نام مشتری: {esc(order['name'])}",
        f"🏷 پیج / برند: {esc(order['brand'] or '—')}",
        f"📞 شماره تماس: {esc(order['phone'] or order['contact'])}",
        f"🆔 آیدی عددی: <code>{int(order['user_id'])}</code>",
        f"🧩 خدمت: {esc(order['service'])}",
        f"💰 بودجه: {esc(order['budget'])}",
        f"⏳ زمان مورد نیاز: {esc(order['deadline'])}",
    ]
    try:
        discount = int(order["discount_percent"] or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        discount = 0
    if discount:
        lines.append(f"🎁 تخفیف فعال: {discount}٪ (قیمت اعلامی باید با همین تخفیف محاسبه شود)")
    lines.extend([
        f"🗓 تاریخ ثبت: {esc(order['created_at'])}",
        "",
        "📝 <b>توضیحات مشتری برای پشتیبانی:</b>",
        esc(order["description"]),
    ])
    return "\n".join(lines)


def format_order_detail(order: Any) -> str:
    """نمایش امن وضعیت پروژه ثبت‌شده برای مشتری؛ اطلاعات تماس و توضیحات خصوصی نمایش داده نمی‌شود."""
    status = STATUS_LABELS.get(order["status"], str(order["status"]))
    lines = [
        "🧾 <b>جزئیات پروژه</b>",
        "",
        f"🔖 کد رهگیری: <code>{esc(order['code'])}</code>",
        f"🧩 خدمت: {esc(order['service'])}",
        f"🏷 پیج / برند: {esc(order['brand'] or '—')}",
        f"📌 وضعیت: {status}",
        f"🗓 تاریخ ثبت: {esc(order['created_at'])}",
        f"🔄 آخرین بروزرسانی: {esc(order['updated_at'])}",
    ]
    try:
        discount = int(order["discount_percent"] or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        discount = 0
    if discount:
        lines.append(f"🎁 تخفیف فعال: {discount}٪ (در قیمت نهایی لحاظ می‌شود)")
    lines.extend([
        "",
        "برای هماهنگی بیشتر یا تغییر جزئیات، از دکمهٔ «پشتیبانی» استفاده کن.",
    ])
    return "\n".join(lines)


def format_user_card(user: Any, orders_count: int = 0, messages_count: int = 0) -> str:
    """ساخت متن خلاصه اطلاعات یک کاربر."""
    blocked = "🚫 بلاک کرده" if user["is_blocked"] else "✅ فعال"
    username = f"@{user['username']}" if user["username"] else "ندارد"
    lines = [
        "👤 <b>اطلاعات کاربر</b>",
        "",
        f"نام: {esc(user['full_name'])}",
        f"نام کاربری: {esc(username)}",
        f"آیدی عددی: <code>{int(user['user_id'])}</code>",
        f"وضعیت: {blocked}",
        f"اولین فعالیت: {esc(user['first_seen'])}",
        f"آخرین فعالیت: {esc(user['last_seen'])}",
        "",
        f"📦 تعداد پروژه: {orders_count}",
        f"💬 تعداد پیام: {messages_count}",
    ]
    return "\n".join(lines)
