"""
تنظیمات اصلی ربات کدلاین.

تمام مقادیر حساس (توکن ربات، آیدی عددی مدیر و ...) از فایل .env خوانده می‌شوند
و هیچ مقدار حساسی به‌صورت مستقیم داخل کد نوشته نشده است.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# مسیر ریشه پروژه (همان پوشه‌ای که main.py قرار دارد)
BASE_DIR = Path(__file__).resolve().parent

# خواندن فایل .env با انکودینگ utf-8 تا متن‌های فارسی درست خوانده شوند
load_dotenv(dotenv_path=BASE_DIR / ".env", encoding="utf-8")


def _env(name: str, default: str = "") -> str:
    """خواندن یک متغیر محیطی و حذف فاصله‌های اضافه."""
    return (os.getenv(name, default) or "").strip()


# ---------------------------------------------------------------
# توکن ربات (از BotFather گرفته می‌شود)
# ---------------------------------------------------------------
BOT_TOKEN: str = _env("BOT_TOKEN")

# ---------------------------------------------------------------
# پروکسی (در صورت فیلتر بودن تلگرام)
# مثال HTTP:   http://127.0.0.1:10809
# مثال SOCKS5: socks5://127.0.0.1:10808
# خالی گذاشتن یعنی اتصال مستقیم.
# ---------------------------------------------------------------
PROXY_URL: str = _env("PROXY_URL")

# ---------------------------------------------------------------
# آیدی عددی مدیر ربات (فقط از محیط/فایل .env خوانده می‌شود)
# چند آیدی را با کاما جدا کنید: 111111111,222222222
# ---------------------------------------------------------------
_admin_raw = _env("ADMIN_ID")
ADMIN_IDS: set[int] = set()
for _part in _admin_raw.replace("،", ",").split(","):
    _part = _part.strip()
    if _part.lstrip("-").isdigit():
        ADMIN_IDS.add(int(_part))

# ---------------------------------------------------------------
# اطلاعات برند و راه‌های ارتباطی
# ---------------------------------------------------------------
BRAND_NAME: str = _env("BRAND_NAME", "کدلاین | Codelaine Dev")

# نام کاربری تلگرام برای دکمه «پیوی برنامه‌نویس» (بدون @)
CONTACT_USERNAME: str = _env("CONTACT_USERNAME", "taha024600").strip().strip("@")

CONTACT_LINK: str = f"https://t.me/{CONTACT_USERNAME}"

# نام کاربری اینستاگرام پیج (بدون @)
INSTAGRAM_USERNAME: str = _env("INSTAGRAM_USERNAME", "codelaine_dev").strip().lstrip("@")
INSTAGRAM_LINK: str = f"https://instagram.com/{INSTAGRAM_USERNAME}"

# ---------------------------------------------------------------
# مسیر دیتابیس SQLite
# ---------------------------------------------------------------
_db_env = _env("DB_PATH", "database/codeline.db")
DB_PATH: Path = Path(_db_env)
if not DB_PATH.is_absolute():
    DB_PATH = BASE_DIR / DB_PATH
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------
# تنظیمات لاگ و ضد اسپم (قابل تغییر از .env)
# ---------------------------------------------------------------
LOG_LEVEL: str = _env("LOG_LEVEL", "INFO").upper()
LOG_FILE: Path = BASE_DIR / _env("LOG_FILE", "bot.log")

# محدودیت پیام در ثانیه (حداقل ۱ ثانیه فاصله بین دو پیام)
RATE_LIMIT_INTERVAL: float = max(1.0, float(_env("RATE_LIMIT_INTERVAL", "1.0")))  # فاصله مجاز بین دو پیام (ثانیه)
RATE_LIMIT_MAX_EVENTS: int = int(_env("RATE_LIMIT_MAX_EVENTS", "10"))  # حداکثر پیام در هر پنجره
RATE_LIMIT_WINDOW: float = float(_env("RATE_LIMIT_WINDOW", "30"))  # طول پنجره (ثانیه)

# پیام‌های چت مشتری و ربات حذف نمی‌شوند؛ این مقدار فقط برای سازگاری نگه داشته شده است.
CLEAN_KEEP_MESSAGES: int = 1

# چند پیام آخر هر کاربر در دیتابیس نگه داشته شود (برای کم کردن حجم سرور)
DB_KEEP_MESSAGES: int = max(10, int(_env("DB_KEEP_MESSAGES", "30")))
