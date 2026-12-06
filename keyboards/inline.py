"""
کیبوردهای شیشه‌ای (Inline) ربات.

هر بخش دکمهٔ «🏠 خانه» دارد که کاربر را به صفحهٔ شروع برمی‌گرداند و
دکمه‌های بازگشت فقط داخل همان بخش جابه‌جا می‌شوند.
"""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

import config
from data import FAQ, PORTFOLIO, SERVICE_CATEGORIES, all_services
from utils.helpers import STATUS_LABELS, shorten


def _btn(text: str, callback_data: str | None = None, url: str | None = None) -> InlineKeyboardButton:
    """ساخت یک دکمه شیشه‌ای (لینک یا callback)."""
    if url:
        return InlineKeyboardButton(text=text, url=url)
    return InlineKeyboardButton(text=text, callback_data=callback_data or "noop")


# ------------------------------------------------------------------
# صفحه شروع
# ------------------------------------------------------------------
# پیام و دکمهٔ کاربری که مدیر دسترسی‌اش را محدود کرده است
BLOCKED_TEXT = (
    "⛔ <b>دسترسی شما به ربات محدود شده است</b>\n\n"
    "مدیر ربات دسترسی شما را محدود کرده و ربات به پیام‌هات پاسخ نمی‌ده."
    "\n\nاگر فکر می‌کنی اشتباهی رخ داده، از دکمهٔ زیر با پشتیبانی صحبت کن؛ "
    "چت مستقیم با پشتیبانی برات باز می‌شه."
)


def blocked_kb() -> InlineKeyboardMarkup:
    """دکمهٔ صحبت با پشتیبانی برای کاربر محدودشده."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn("💬 صحبت با پشتیبانی", url=config.CONTACT_LINK))
    return builder.as_markup()


def main_menu_kb() -> InlineKeyboardMarkup:
    """گزینه‌های صفحه شروع ربات."""
    builder = InlineKeyboardBuilder()
    builder.row(
        _btn("🗂 نمونه‌کارها", "portfolio"),
        _btn("🌐🤖 ثبت پروژه", "services"),
    )
    builder.row(
        _btn("📦 پروژه‌های ثبت شده", "my_orders"),
        _btn("❓ سوالات متداول", "faq"),
    )
    builder.row(_btn("💬 پشتیبانی", url=config.CONTACT_LINK))
    builder.row(_btn("📸 پیج اینستاگرام", url=config.INSTAGRAM_LINK))
    return builder.as_markup()


def cancel_kb(callback_data: str = "order_cancel", label: str = "❌ انصراف") -> InlineKeyboardMarkup:
    """دکمه انصراف که در تمام مراحل فرم نمایش داده می‌شود."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn(label, callback_data))
    return builder.as_markup()


def step_kb() -> InlineKeyboardMarkup:
    """دکمه‌های مرحله‌های فرم: برگشت به مرحلهٔ قبل و انصراف."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn("🔙 مرحله قبل", "order_back"), _btn("❌ انصراف", "order_cancel"))
    return builder.as_markup()


# ------------------------------------------------------------------
# نمونه‌کارها
# ------------------------------------------------------------------
def portfolio_list_kb() -> InlineKeyboardMarkup:
    """دکمه‌های صفحه نمونه‌کارها؛ در حالت خالی، لینک به خدمات."""
    builder = InlineKeyboardBuilder()
    if not PORTFOLIO:
        builder.row(_btn("💼 مشاهده خدمات", "services"))
    else:
        for index, item in enumerate(PORTFOLIO, 1):
            builder.row(_btn(f"{index}. {shorten(item['title'], 35)}", f"pf:{item['id']}"))
    builder.row(_btn("🏠 خانه", "start"))
    return builder.as_markup()


def portfolio_item_kb(item: dict) -> InlineKeyboardMarkup:
    """دکمه‌های صفحه جزئیات نمونه‌کار: دمو، سایت و سورس گیت‌هاب."""
    builder = InlineKeyboardBuilder()
    links = item.get("links") or {}
    if links.get("site"):
        builder.row(_btn("🌐 مشاهده سایت", url=links["site"]))
    if links.get("demo"):
        builder.row(_btn("🚀 مشاهده دموی زنده", url=links["demo"]))
    if links.get("telegram"):
        builder.row(_btn("🤖 شروع ربات در تلگرام", url=links["telegram"]))
    if links.get("github"):
        builder.row(_btn("💻 سورس در گیت‌هاب", url=links["github"]))
    if len(PORTFOLIO) == 1:
        builder.row(_btn("🏠 خانه", "start"))
    else:
        builder.row(_btn("🔙 بازگشت", "portfolio"), _btn("🏠 خانه", "start"))
    return builder.as_markup()


def order_card_kb() -> InlineKeyboardMarkup:
    """دکمه‌های کارت یک پروژهٔ ثبت‌شده."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn("💬 پشتیبانی", url=config.CONTACT_LINK))
    builder.row(_btn("📦 پروژه‌های ثبت شده", "my_orders"))
    builder.row(_btn("🏠 خانه", "start"))
    return builder.as_markup()


def my_orders_kb(orders: list) -> InlineKeyboardMarkup:
    """فهرست پروژه‌های خود مشتری؛ هر پروژه با کد رهگیری خودش باز می‌شود."""
    builder = InlineKeyboardBuilder()
    for order in orders:
        icon = STATUS_LABELS.get(order["status"], "•")[:2]
        builder.row(
            _btn(f"{icon} {order['code']} — {shorten(order['service'], 20)}", f"mo:{order['code']}")
        )
    builder.row(_btn("🏠 خانه", "start"))
    return builder.as_markup()


# ------------------------------------------------------------------
# خدمات
# ------------------------------------------------------------------
def services_menu_kb() -> InlineKeyboardMarkup:
    """دکمه‌های دسته‌بندی خدمات."""
    builder = InlineKeyboardBuilder()
    for category in SERVICE_CATEGORIES:
        builder.row(_btn(category["title"], f"cat:{category['id']}"))
    builder.row(_btn("💬 مشاورهٔ رایگان", url=config.CONTACT_LINK))
    builder.row(_btn("🏠 خانه", "start"))
    return builder.as_markup()


def category_services_kb(category: dict) -> InlineKeyboardMarkup:
    """دکمه‌های خدمات یک دسته‌بندی."""
    builder = InlineKeyboardBuilder()
    for item in category["items"]:
        builder.row(_btn(f"🔍 {shorten(item['title'], 38)}", f"svc:{item['id']}"))
    builder.row(_btn("🔙 بازگشت", "services"), _btn("🏠 خانه", "start"))
    return builder.as_markup()


def service_detail_kb(service: dict) -> InlineKeyboardMarkup:
    """دکمه‌های صفحه جزئیات خدمت."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn("✍️ درخواست این خدمت", f"order_service:{service['id']}"))
    builder.row(
        _btn("🔙 بازگشت", f"cat:{service['category_id']}"),
        _btn("🏠 خانه", "start"),
    )
    return builder.as_markup()


def order_services_kb() -> InlineKeyboardMarkup:
    """انتخاب نوع خدمت در ابتدای فرم پروژه."""
    builder = InlineKeyboardBuilder()
    for service in all_services():
        builder.row(_btn(shorten(service["title"], 40), f"order_service:{service['id']}"))
    builder.row(_btn("❌ انصراف", "order_cancel"))
    return builder.as_markup()


# ------------------------------------------------------------------
# سوالات متداول
# ------------------------------------------------------------------
def faq_list_kb() -> InlineKeyboardMarkup:
    """لیست سوالات متداول."""
    builder = InlineKeyboardBuilder()
    for index, item in enumerate(FAQ):
        builder.row(_btn(f"❓ {shorten(item['question'], 40)}", f"faq:{index}"))
    builder.row(_btn("🏠 خانه", "start"))
    return builder.as_markup()


def faq_item_kb() -> InlineKeyboardMarkup:
    """دکمه‌های صفحه پاسخ یک سوال."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn("🔙 بازگشت", "faq"), _btn("🏠 خانه", "start"))
    return builder.as_markup()


# ------------------------------------------------------------------
# فرم پروژه
# ------------------------------------------------------------------
# گزینه‌های بودجه فقط برای انتخاب مشتری در فرم ثبت پروژه هستند.
BUDGET_OPTIONS: dict[str, list[str]] = {
    "website": [
        "۵ تا ۱۰ میلیون تومان",
        "۱۰ تا ۲۰ میلیون تومان",
        "۲۰ تا ۳۰ میلیون تومان",
        "۳۰ تا ۴۰ میلیون تومان",
        "بالای ۴۰ میلیون تومان",
        "نمی‌دانم / نیاز به مشاوره دارم",
    ],
    "bot": [
        "۲ تا ۵ میلیون تومان",
        "۵ تا ۱۰ میلیون تومان",
        "۱۰ تا ۲۰ میلیون تومان",
        "بیشتر از ۲۰ میلیون تومان",
        "نمی‌دانم / نیاز به مشاوره دارم",
    ],
    "default": [
        "۲ تا ۵ میلیون تومان",
        "۵ تا ۱۰ میلیون تومان",
        "۱۰ تا ۲۰ میلیون تومان",
        "بیشتر از ۲۰ میلیون تومان",
        "نمی‌دانم / نیاز به مشاوره دارم",
    ],
}


def budget_options(category_id: str | None) -> list[str]:
    """گزینه‌های بودجهٔ قابل انتخاب برای یک دستهٔ خدمات."""
    return BUDGET_OPTIONS.get(category_id or "") or BUDGET_OPTIONS["default"]

DEADLINE_OPTIONS: dict[str, list[str]] = {
    "website": [
        "فوری (۵ روزه)",
        "۱ هفته‌ای",
        "۱۰ روزه",
        "عجله‌ای نیست",
    ],
    "bot": [
        "۳ روزه",
        "۵ روزه",
        "۱ هفته‌ای",
    ],
    "default": [
        "۳ روزه",
        "۵ روزه",
        "۱ هفته‌ای",
        "۱۰ روزه",
        "عجله‌ای نیست",
    ],
}


def deadline_options(category_id: str | None) -> list[str]:
    """زمان‌های تحویل قابل انتخاب برای یک دستهٔ خدمات."""
    return DEADLINE_OPTIONS.get(category_id or "") or DEADLINE_OPTIONS["default"]


def phone_confirm_kb() -> InlineKeyboardMarkup:
    """تایید یا اصلاح شمارهٔ موبایل واردشده."""
    builder = InlineKeyboardBuilder()
    builder.row(
        _btn("✅ شماره درسته", "phone_ok"),
        _btn("✏️ اصلاح شماره", "phone_edit"),
    )
    builder.row(_btn("🔙 مرحله قبل", "order_back"), _btn("❌ انصراف", "order_cancel"))
    return builder.as_markup()


def budget_kb(options: list[str]) -> InlineKeyboardMarkup:
    """انتخاب بودجهٔ تقریبی بر اساس دستهٔ خدمت."""
    builder = InlineKeyboardBuilder()
    for index, option in enumerate(options):
        builder.row(_btn(option, f"budget:{index}"))
    builder.row(_btn("🔙 مرحله قبل", "order_back"), _btn("❌ انصراف", "order_cancel"))
    return builder.as_markup()


def deadline_kb(
    category_id: str | None = None, options: list[str] | None = None
) -> InlineKeyboardMarkup:
    """انتخاب زمان مورد نیاز بر اساس نوع خدمت."""
    builder = InlineKeyboardBuilder()
    for index, option in enumerate(options or deadline_options(category_id)):
        builder.row(_btn(option, f"deadline:{index}"))
    builder.row(_btn("🔙 مرحله قبل", "order_back"), _btn("❌ انصراف", "order_cancel"))
    return builder.as_markup()


def order_confirm_kb() -> InlineKeyboardMarkup:
    """تایید یا لغو نهایی پروژه."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn("✅ تایید و ارسال", "order_confirm"))
    builder.row(_btn("🔙 مرحله قبل", "order_back"), _btn("❌ لغو پروژه", "order_cancel"))
    return builder.as_markup()


# ------------------------------------------------------------------
# پنل مدیریت
# ------------------------------------------------------------------
def admin_panel_kb() -> InlineKeyboardMarkup:
    """گزینه‌های اصلی پنل مدیریت."""
    builder = InlineKeyboardBuilder()
    builder.row(
        _btn("📊 آمار و وضعیت", "a:stats"),
        _btn("📦 پروژه‌ها", "a:orders"),
    )
    builder.row(
        _btn("💬 گفتگوهای کاربران", "a:chats:0"),
        _btn("👥 کاربران", "a:users:0"),
    )
    builder.row(
        _btn("📢 اعلامیه بالای ربات", "a:ann"),
        _btn("🔎 جستجوی پروژه", "a:search"),
    )
    builder.row(_btn("🔎 جستجوی کاربر با آیدی", "a:usearch"))
    builder.row(
        _btn("📨 ارسال همگانی", "a:bcast"),
        _btn("📤 خروجی آیدی‌ها", "a:export"),
    )
    builder.row(_btn("💾 دریافت بکاپ دستی دیتابیس", "a:backup"))
    builder.row(_btn("🛡 امنیت، گزارش و ریست", "a:reset"))
    return builder.as_markup()


def admin_reset_kb() -> InlineKeyboardMarkup:
    """دکمه‌های بخش امنیت، گزارش اقدامات و ریست داده‌ها."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn("🛡 گزارش اقدامات مدیر", "a:audit"))
    builder.row(_btn("🗑 پاک کردن پیام‌های ثبت‌شده", "a:reset_msgs_ask"))
    builder.row(_btn("♻️ ریست کامل داده‌ها", "a:reset_all_ask"))
    builder.row(_btn("🔙 پنل مدیریت", "a:panel"))
    return builder.as_markup()


def admin_reset_confirm_kb(kind: str) -> InlineKeyboardMarkup:
    """تایید نهایی عملیات ریست."""
    builder = InlineKeyboardBuilder()
    builder.row(
        _btn("✅ بله، انجام بده", f"a:reset_{kind}_yes"),
        _btn("❌ لغو", "a:reset"),
    )
    builder.row(_btn("🔙 پنل مدیریت", "a:panel"))
    return builder.as_markup()


def admin_back_kb() -> InlineKeyboardMarkup:
    """بازگشت به پنل مدیریت."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn("🔙 پنل مدیریت", "a:panel"))
    return builder.as_markup()


def admin_reply_kb(user_id: int) -> InlineKeyboardMarkup:
    """دکمه پاسخ به مشتری در پیام‌های ارسالی برای مدیر."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn("💬 پاسخ به این کاربر", f"a:reply:{user_id}"))
    return builder.as_markup()


def order_actions_kb(order) -> InlineKeyboardMarkup:
    """دکمه‌های مدیریت یک پروژه (تماس، تغییر وضعیت و پاسخ)."""
    builder = InlineKeyboardBuilder()
    order_id = int(order["id"])
    user_id = int(order["user_id"])

    builder.row(
        _btn("📞 تماس در تلگرام", url=f"tg://user?id={user_id}"),
        _btn("💬 ارسال پیام", f"a:reply:{user_id}"),
    )
    builder.row(
        _btn("🔍 در حال بررسی", f"a:oset:{order_id}:reviewing"),
        _btn("✅ پذیرفته شد", f"a:oset:{order_id}:accepted"),
    )
    builder.row(_btn("❌ رد شد", f"a:oset:{order_id}:rejected"))
    if order["status"] == "rejected":
        builder.row(_btn("🗑 حذف این پروژه", f"a:odel:{order_id}"))
    builder.row(
        _btn("🔄 بروزرسانی", f"a:order:{order_id}"),
        _btn("🔙 لیست پروژه‌ها", "a:orders"),
    )
    return builder.as_markup()


def admin_orders_kb(orders: list) -> InlineKeyboardMarkup:
    """لیست آخرین پروژه‌ها در پنل مدیریت."""
    builder = InlineKeyboardBuilder()
    for order in orders:
        icon = STATUS_LABELS.get(order["status"], "•")[:2]
        builder.row(
            _btn(f"{icon} {order['code']} — {shorten(order['service'], 24)}", f"a:order:{int(order['id'])}")
        )
    if not orders:
        builder.row(_btn("🔄 بروزرسانی", "a:orders"))
    builder.row(_btn("🗑 حذف پروژه‌های ردشده", "a:odelrej"))
    builder.row(_btn("🔎 جستجو با شماره پیگیری", "a:search"))
    builder.row(_btn("🔙 پنل مدیریت", "a:panel"))
    return builder.as_markup()


def admin_delete_confirm_kb(yes_data: str, no_data: str) -> InlineKeyboardMarkup:
    """تایید حذف یک پروژه یا گروهی از پروژه‌ها."""
    builder = InlineKeyboardBuilder()
    builder.row(
        _btn("✅ بله، پاک کن", yes_data),
        _btn("❌ لغو", no_data),
    )
    return builder.as_markup()


def admin_users_kb(users: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    """لیست کاربران با صفحه‌بندی."""
    builder = InlineKeyboardBuilder()
    for user in users:
        name = shorten(user["full_name"] or "کاربر", 22)
        builder.row(_btn(f"👤 {name} — {int(user['user_id'])}", f"a:user:{int(user['user_id'])}"))

    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(_btn("⬅️ قبلی", f"a:users:{page - 1}"))
    nav.append(_btn(f"صفحه {page + 1} از {max(total_pages, 1)}", "a:noop"))
    if page + 1 < total_pages:
        nav.append(_btn("بعدی ➡️", f"a:users:{page + 1}"))
    builder.row(*nav)
    builder.row(
        _btn("🔄 بروزرسانی", f"a:users:{page}"),
        _btn("🔙 پنل مدیریت", "a:panel"),
    )
    return builder.as_markup()


def admin_user_card_kb(
    user_id: int,
    page: int = 0,
    username: str = "",
    blocked: bool = False,
) -> InlineKeyboardMarkup:
    """دکمه‌های صفحه اطلاعات یک کاربر."""
    builder = InlineKeyboardBuilder()
    builder.row(
        _btn("✍️ ارسال پیام", f"a:reply:{user_id}"),
        _btn("📜 مشاهده گفتگو", f"a:chat:{user_id}"),
    )
    builder.row(_btn("📥 دریافت فایل گفتگو", f"a:chatfile:{user_id}"))
    if blocked:
        builder.row(_btn("✅ رفع محدودیت کاربر", f"a:unblock:{user_id}"))
    else:
        builder.row(_btn("🚫 محدود کردن کاربر", f"a:block:{user_id}"))
    if username:
        builder.row(_btn("💬 باز کردن پروفایل تلگرام", url=f"https://t.me/{username}"))
    builder.row(
        _btn("🔙 لیست کاربران", f"a:users:{page}"),
        _btn("🏠 پنل مدیریت", "a:panel"),
    )
    return builder.as_markup()


def admin_chats_kb(chats: list, page: int, total_pages: int) -> InlineKeyboardMarkup:
    """لیست گفتگوهای کاربران با صفحه‌بندی."""
    builder = InlineKeyboardBuilder()
    for chat in chats:
        name = shorten(chat["full_name"] or "کاربر", 20)
        builder.row(
            _btn(f"💬 {name} — {chat['msg_count']} پیام", f"a:chat:{int(chat['user_id'])}")
        )

    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(_btn("⬅️ قبلی", f"a:chats:{page - 1}"))
    nav.append(_btn(f"صفحه {page + 1} از {max(total_pages, 1)}", "a:noop"))
    if page + 1 < total_pages:
        nav.append(_btn("بعدی ➡️", f"a:chats:{page + 1}"))
    builder.row(*nav)
    builder.row(
        _btn("🔄 بروزرسانی", f"a:chats:{page}"),
        _btn("🔙 پنل مدیریت", "a:panel"),
    )
    return builder.as_markup()


def admin_chat_kb(user_id: int) -> InlineKeyboardMarkup:
    """دکمه‌های صفحه نمایش گفتگوی یک کاربر."""
    builder = InlineKeyboardBuilder()
    builder.row(
        _btn("🔄 بروزرسانی", f"a:chat:{user_id}"),
        _btn("✍️ ارسال پیام", f"a:reply:{user_id}"),
    )
    builder.row(_btn("📥 دریافت فایل کامل گفتگو", f"a:chatfile:{user_id}"))
    builder.row(
        _btn("👤 اطلاعات کاربر", f"a:user:{user_id}"),
        _btn("🔙 لیست گفتگوها", "a:chats:0"),
    )
    return builder.as_markup()


def announcement_kb(has_announcement: bool) -> InlineKeyboardMarkup:
    """دکمه‌های مدیریت اعلامیه بالای ربات."""
    builder = InlineKeyboardBuilder()
    label = "✍️ ویرایش اعلامیه" if has_announcement else "✍️ نوشتن اعلامیه"
    builder.row(_btn(label, "a:ann_set"))
    if has_announcement:
        builder.row(_btn("🗑 حذف اعلامیه", "a:ann_clear"))
    builder.row(_btn("🔙 پنل مدیریت", "a:panel"))
    return builder.as_markup()


def broadcast_confirm_kb() -> InlineKeyboardMarkup:
    """تایید ارسال همگانی."""
    builder = InlineKeyboardBuilder()
    builder.row(
        _btn("✅ ارسال برای همه", "a:bcast_ok"),
        _btn("❌ لغو", "a:bcast_cancel"),
    )
    return builder.as_markup()


def broadcast_cancel_kb() -> InlineKeyboardMarkup:
    """لغو ارسال همگانی."""
    builder = InlineKeyboardBuilder()
    builder.row(_btn("❌ لغو", "a:bcast_cancel"))
    return builder.as_markup()
