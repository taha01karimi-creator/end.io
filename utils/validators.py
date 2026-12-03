"""
اعتبارسنجی ورودی‌های کاربر.

در این فایل نام مشتری و راه ارتباطی او (شماره موبایل یا آیدی تلگرام) بررسی می‌شود.
"""

from __future__ import annotations

import re

# شماره موبایل ایران: فقط ارقام عادی و شروع با 09 مثل 09121234567
_IRAN_MOBILE = re.compile(r"^09\d{9}$")

# نام کاربری تلگرام: @username یا username
_TELEGRAM_USERNAME = re.compile(r"^@?[A-Za-z][A-Za-z0-9_]{4,31}$")

# شماره تلفن عمومی (برای مشتریان خارج از ایران)
_GENERIC_PHONE = re.compile(r"^\+?\d{8,15}$")


def validate_name(name: str) -> tuple[bool, str]:
    """بررسی نام مشتری؛ حداقل ۲ و حداکثر ۶۰ کاراکتر."""
    clean = (name or "").strip()
    if len(clean) < 2:
        return False, "نام باید حداقل ۲ حرف داشته باشد. لطفاً نام خود را کامل بنویسید."
    if len(clean) > 60:
        return False, "نام وارد شده خیلی طولانی است. لطفاً نام کوتاه‌تری بنویسید."
    return True, ""


def validate_brand(brand: str) -> tuple[bool, str]:
    """بررسی نام پیج یا برند؛ ۲ تا ۸۰ کاراکتر و بدون لینک."""
    clean = (brand or "").strip()
    if len(clean) < 2:
        return False, "اسم پیج یا نام برند باید حداقل ۲ حرف باشد. اگر نداری، بنویس «ندارم»."
    if len(clean) > 80:
        return False, "اسم پیج یا نام برند خیلی طولانی است؛ حداکثر ۸۰ حرف بنویس."
    if "http://" in clean.lower() or "https://" in clean.lower():
        return False, "فقط اسم پیج یا نام برند را بنویس؛ لازم نیست لینک بفرستی."
    return True, ""


def validate_contact(contact: str) -> tuple[bool, str]:
    """
    بررسی راه ارتباطی.

    ورودی مجاز: شماره موبایل ایران، شماره بین‌المللی یا آیدی تلگرام.
    """
    clean = (contact or "").strip().replace(" ", "").replace("-", "")
    if not clean:
        return False, "لطفاً شماره تماس یا آیدی تلگرام خود را وارد کنید."

    if clean.startswith("http://") or clean.startswith("https://"):
        clean = clean.split("//", 1)[1].split("/", 1)[0]

    if clean.startswith("t.me/"):
        clean = "@" + clean[5:]

    if _IRAN_MOBILE.fullmatch(clean):
        return True, ""

    if clean.startswith("@") and _TELEGRAM_USERNAME.fullmatch(clean):
        return True, ""

    if _TELEGRAM_USERNAME.fullmatch(clean) and not clean.isdigit():
        return True, ""

    if _GENERIC_PHONE.fullmatch(clean):
        return True, ""

    return (
        False,
        "این مقدار معتبر نیست. ❌\n"
        "یک شماره موبایل (مثل ۰۹۱۲۱۲۳۴۵۶۷) یا آیدی تلگرام (مثل @username) بفرستید.",
    )


def normalize_phone(value: str) -> str:
    """یکسان‌سازی شماره: ارقام فارسی/عربی به رقم عادی، حذف فاصله و تبدیل +98 به 0."""
    digits = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    clean = (value or "").translate(digits)
    clean = (
        clean.replace(" ", "")
        .replace("-", "")
        .replace("(", "")
        .replace(")", "")
        .replace("\u200c", "")
    )
    if clean.startswith("+98"):
        clean = "0" + clean[3:]
    elif clean.startswith("0098"):
        clean = "0" + clean[4:]
    elif clean.startswith("98") and len(clean) == 12:
        clean = "0" + clean[2:]
    return clean


def validate_phone(phone: str) -> tuple[bool, str]:
    """بررسی شماره تماس؛ فقط موبایل ایران با ۱۱ رقم عادی و شروع با 09."""
    clean = normalize_phone(phone)
    if not clean:
        return False, "لطفاً شماره موبایل خودت رو وارد کن."
    if _IRAN_MOBILE.fullmatch(clean):
        return True, ""
    return (
        False,
        "این شماره معتبر نیست. ❌\n"
        "شماره باید با <code>09</code> شروع بشه و ۱۱ رقم عادی باشه (فارسی هم قبوله).\n"
        "مثال: <code>09121234567</code>",
    )


# حداقل تعداد خط توضیحات پروژه
MIN_DESCRIPTION_LINES = 3


def validate_description(text: str, category_id: str | None = None) -> tuple[bool, str]:
    """بررسی توضیحات پروژه؛ حداقل ۳ خط جدا و حداکثر ۱۵۰۰ کاراکتر."""
    clean = (text or "").strip()
    if len(clean) > 1500:
        return False, "توضیحات خیلی طولانی است (بیشتر از ۱۵۰۰ کاراکتر). لطفاً خلاصه‌تر بنویسید."
    lines = [line for line in clean.splitlines() if line.strip()]
    if len(lines) < MIN_DESCRIPTION_LINES:
        examples = (
            "• ربات برای چه کاری می‌خوای و منوش چی باشه\n"
            "• چه امکاناتی لازمه (پنل، ثبت سفارش، پاسخ خودکار و…)\n"
            "• تعداد محصول یا دسته‌هایی که مدیریت می‌شن\n"
            "• نمونه یا هر نکتهٔ مهم دیگه"
            if category_id == "bot"
            else "• سایت نمونه و کاربردهایی که می‌خوای\n"
            "• چه امکانات یا صفحاتی لازمه\n"
            "• تعداد محصول و تعداد دسته محصول رو بنویس\n"
            "• نمونه یا هر نکتهٔ مهم دیگه"
        )
        return (
            False,
            f"توضیحات باید حداقل {MIN_DESCRIPTION_LINES} خط جدا باشد. 📝\n"
            f"هر خط یک موضوع رو بنویس؛ مثلاً:\n{examples}",
        )
    return True, ""
