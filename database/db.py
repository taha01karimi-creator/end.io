"""
لایه دسترسی به دیتابیس SQLite.

تمام کوئری‌ها پارامتری نوشته شده‌اند تا از تزریق SQL جلوگیری شود.
هر تابع اتصال خودش را باز و می‌بندد؛ سبک و امن برای یک ربات تلگرام.
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

import aiosqlite

import config
from utils.helpers import generate_tracking_code, now_str, today_prefix

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    full_name   TEXT    NOT NULL DEFAULT '',
    username    TEXT    NOT NULL DEFAULT '',
    first_seen  TEXT    NOT NULL DEFAULT '',
    last_seen   TEXT    NOT NULL DEFAULT '',
    is_blocked  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    direction  TEXT    NOT NULL,              -- in = از کاربر، out = از ربات
    kind       TEXT    NOT NULL DEFAULT 'text',
    text       TEXT    NOT NULL DEFAULT '',
    created_at TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS orders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT    NOT NULL UNIQUE,
    user_id     INTEGER NOT NULL,
    service     TEXT    NOT NULL,
    name        TEXT    NOT NULL,
    contact     TEXT    NOT NULL,
    phone       TEXT    NOT NULL DEFAULT '',
    brand       TEXT    NOT NULL DEFAULT '',
    description TEXT    NOT NULL,
    budget      TEXT    NOT NULL,
    deadline    TEXT    NOT NULL,
    discount_percent INTEGER NOT NULL DEFAULT 0,
    status      TEXT    NOT NULL DEFAULT 'pending',
    created_at  TEXT    NOT NULL DEFAULT '',
    updated_at  TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS admin_actions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id   INTEGER NOT NULL,
    action     TEXT    NOT NULL,
    detail     TEXT    NOT NULL DEFAULT '',
    created_at TEXT    NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_messages_user ON messages(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_user ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at);
CREATE INDEX IF NOT EXISTS idx_admin_actions_created ON admin_actions(created_at);
"""


@asynccontextmanager
async def get_db() -> AsyncIterator[aiosqlite.Connection]:
    """باز کردن یک اتصال به دیتابیس و بستن مطمئن آن پس از استفاده."""
    connection = await aiosqlite.connect(config.DB_PATH, timeout=15)
    connection.row_factory = aiosqlite.Row
    try:
        # در صورت هم‌زمانی چند نوشتن، به‌جای خطای فوری کمی صبر می‌کند
        await connection.execute("PRAGMA busy_timeout = 5000")
        await connection.execute("PRAGMA foreign_keys = ON")
        # محتوای رکوردهای حذف‌شده روی دیسک بازنویسی شود (اطلاعات مشتری باقی نماند)
        await connection.execute("PRAGMA secure_delete = ON")
        yield connection
    finally:
        await connection.close()


async def create_backup(destination: Path) -> Path:
    """ساخت یک نسخهٔ سالم و یکپارچه از دیتابیس در مسیر داده‌شده.

    از backup داخلی SQLite استفاده می‌کند تا حتی وقتی ربات در حال نوشتن است،
    فایل خروجی شامل تراکنش‌های نیمه‌کاره یا WAL جدا نشده نباشد.
    """
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    async with get_db() as source:
        target = await aiosqlite.connect(destination)
        try:
            await source.backup(target)
            await target.commit()
        finally:
            await target.close()

    return destination


def _restrict_db_files() -> None:
    """دسترسی فایل دیتابیس را فقط به همان کاربر سرور محدود می‌کند."""
    if os.name == "nt":
        return
    for suffix in ("", "-wal", "-shm", "-journal"):
        path = Path(f"{config.DB_PATH}{suffix}")
        try:
            if path.exists():
                path.chmod(0o600)
        except OSError:
            logger.debug("تعیین دسترسی فایل %s ممکن نبود.", path)


async def init_db() -> None:
    """ساخت جدول‌ها در اولین اجرا."""
    async with get_db() as db:
        # حالت WAL برای خواندن و نوشتن هم‌زمان بهتر است
        await db.execute("PRAGMA journal_mode = WAL")
        await db.executescript(SCHEMA)
        # مهاجرت سبک برای دیتابیس‌های قدیمی که ستون شماره تماس ندارند
        try:
            await db.execute("ALTER TABLE orders ADD COLUMN phone TEXT NOT NULL DEFAULT ''")
        except aiosqlite.OperationalError as error:
            if "duplicate column" not in str(error).lower():
                logger.warning("افزودن ستون phone به جدول سفارش‌ها ناموفق بود: %s", error)
        try:
            await db.execute("ALTER TABLE orders ADD COLUMN discount_percent INTEGER NOT NULL DEFAULT 0")
        except aiosqlite.OperationalError as error:
            if "duplicate column" not in str(error).lower():
                logger.warning("افزودن ستون discount_percent به جدول سفارش‌ها ناموفق بود: %s", error)
        try:
            await db.execute("ALTER TABLE orders ADD COLUMN brand TEXT NOT NULL DEFAULT ''")
        except aiosqlite.OperationalError as error:
            if "duplicate column" not in str(error).lower():
                logger.warning("افزودن ستون brand به جدول سفارش‌ها ناموفق بود: %s", error)
        await db.commit()
    _restrict_db_files()
    logger.info("دیتابیس آماده شد: %s", config.DB_PATH)


# ------------------------------------------------------------------
# کاربران
# ------------------------------------------------------------------
async def add_or_update_user(user_id: int, full_name: str, username: str) -> None:
    """افزودن کاربر جدید یا به‌روزرسانی اطلاعات او."""
    timestamp = now_str()
    async with get_db() as db:
        await db.execute(
            """
            INSERT INTO users (user_id, full_name, username, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                full_name = excluded.full_name,
                username  = excluded.username,
                last_seen = excluded.last_seen
            """,
            (user_id, full_name or "", username or "", timestamp, timestamp),
        )
        await db.commit()


async def mark_blocked(user_id: int, blocked: bool = True) -> None:
    """علامت‌زدن کاربری که ربات را بلاک کرده است."""
    async with get_db() as db:
        await db.execute(
            "UPDATE users SET is_blocked = ? WHERE user_id = ?",
            (1 if blocked else 0, user_id),
        )
        await db.commit()


async def get_user(user_id: int) -> aiosqlite.Row | None:
    """دریافت اطلاعات یک کاربر."""
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        return await cursor.fetchone()


async def count_blocked_users() -> int:
    """تعداد کاربرانی که بلاک شده‌اند."""
    async with get_db() as db:
        cursor = await db.execute("SELECT COUNT(*) AS c FROM users WHERE is_blocked = 1")
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


async def get_users(limit: int, offset: int = 0) -> list[aiosqlite.Row]:
    """لیست کاربران به ترتیب آخرین فعالیت."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM users ORDER BY last_seen DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return list(await cursor.fetchall())


async def count_users() -> int:
    """تعداد کل کاربران ربات."""
    async with get_db() as db:
        cursor = await db.execute("SELECT COUNT(*) AS c FROM users")
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


async def get_all_user_ids(include_blocked: bool = False) -> list[int]:
    """آیدی کاربران برای ارسال همگانی (به‌صورت پیش‌فرض کاربران محدودشده حذف می‌شوند)."""
    query = "SELECT user_id FROM users"
    if not include_blocked:
        query += " WHERE is_blocked = 0"
    async with get_db() as db:
        cursor = await db.execute(query + " ORDER BY user_id")
        return [int(row["user_id"]) for row in await cursor.fetchall()]


async def export_users() -> list[aiosqlite.Row]:
    """خروجی کامل کاربران همراه با تعداد سفارش هرکدام."""
    async with get_db() as db:
        cursor = await db.execute(
            """
            SELECT u.user_id, u.full_name, u.username, u.first_seen, u.last_seen,
                   u.is_blocked,
                   (SELECT COUNT(*) FROM orders o WHERE o.user_id = u.user_id) AS orders_count
            FROM users u
            ORDER BY u.first_seen ASC
            """
        )
        return list(await cursor.fetchall())


# ------------------------------------------------------------------
# پیام‌ها (برای مشاهده همه چت‌ها در پنل مدیریت)
# ------------------------------------------------------------------
async def log_message(user_id: int, direction: str, kind: str, text: str) -> None:
    """ثبت پیام برای نمایش در پنل گفتگوها و نگه داشتن فقط پیام‌های آخر."""
    async with get_db() as db:
        await db.execute(
            "INSERT INTO messages (user_id, direction, kind, text, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, direction, kind, text or "", now_str()),
        )
        # پاک کردن پیام‌های قدیمی هر کاربر تا حجم دیتابیس روی سرور کوچک بماند.
        # پیام‌های دارای کد رهگیری یا تایید ثبت پروژه هیچ‌وقت پاک نمی‌شوند.
        await db.execute(
            """
            DELETE FROM messages
            WHERE user_id = ? AND id NOT IN (
                SELECT id FROM messages WHERE user_id = ? ORDER BY id DESC LIMIT ?
            )
              AND text NOT LIKE '%CL-%'
              AND text NOT LIKE '%کد رهگیری%'
              AND text NOT LIKE '%شماره پیگیری%'
              AND text NOT LIKE '%پروژه ثبت شد%'
            """,
            (user_id, user_id, config.DB_KEEP_MESSAGES),
        )
        await db.commit()


async def get_user_messages(user_id: int, limit: int = 30) -> list[aiosqlite.Row]:
    """دریافت آخرین پیام‌های یک کاربر به ترتیب قدیمی به جدید."""
    async with get_db() as db:
        cursor = await db.execute(
            """
            SELECT * FROM (
                SELECT * FROM messages WHERE user_id = ? ORDER BY id DESC LIMIT ?
            ) ORDER BY id ASC
            """,
            (user_id, limit),
        )
        return list(await cursor.fetchall())


async def count_user_messages(user_id: int) -> int:
    """تعداد کل پیام‌های یک کاربر."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT COUNT(*) AS c FROM messages WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


async def count_messages() -> int:
    """تعداد کل پیام‌های ثبت‌شده در ربات."""
    async with get_db() as db:
        cursor = await db.execute("SELECT COUNT(*) AS c FROM messages")
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


def _exclude_clause(exclude_ids: list[int] | set[int]) -> tuple[str, list[Any]]:
    """ساخت شرط NOT IN برای حذف آیدی مدیرها از لیست گفتگوها."""
    ids = [int(i) for i in exclude_ids]
    if not ids:
        return "", []
    placeholders = ",".join("?" for _ in ids)
    return f" AND u.user_id NOT IN ({placeholders})", ids


async def get_chat_users(
    limit: int,
    offset: int = 0,
    exclude_ids: list[int] | set[int] | None = None,
) -> list[aiosqlite.Row]:
    """کاربرانی که حداقل یک پیام دارند، به ترتیب آخرین پیام."""
    clause, params = _exclude_clause(exclude_ids or [])
    query = f"""
        SELECT u.user_id, u.full_name, u.username, u.is_blocked,
               COUNT(m.id) AS msg_count,
               MAX(m.created_at) AS last_at
        FROM users u
        JOIN messages m ON m.user_id = u.user_id
        WHERE 1 = 1 {clause}
        GROUP BY u.user_id
        ORDER BY last_at DESC
        LIMIT ? OFFSET ?
    """
    async with get_db() as db:
        cursor = await db.execute(query, (*params, limit, offset))
        return list(await cursor.fetchall())


async def count_chat_users(exclude_ids: list[int] | set[int] | None = None) -> int:
    """تعداد کاربرانی که در ربات پیام دارند."""
    clause, params = _exclude_clause(exclude_ids or [])
    query = f"""
        SELECT COUNT(*) AS c FROM (
            SELECT u.user_id
            FROM users u
            JOIN messages m ON m.user_id = u.user_id
            WHERE 1 = 1 {clause}
            GROUP BY u.user_id
        )
    """
    async with get_db() as db:
        cursor = await db.execute(query, params)
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


# ------------------------------------------------------------------
# سفارش‌ها
# ------------------------------------------------------------------
async def create_order(
    user_id: int,
    service: str,
    name: str,
    contact: str,
    phone: str,
    description: str,
    budget: str,
    deadline: str,
    discount_percent: int = 0,
    brand: str = "",
) -> tuple[str, int]:
    """ثبت سفارش جدید همراه شماره تماس؛ خروجی: (کد، شناسه سفارش)."""
    timestamp = now_str()
    async with get_db() as db:
        for _ in range(25):
            code = generate_tracking_code()
            try:
                cursor = await db.execute(
                    """
                    INSERT INTO orders
                        (code, user_id, service, name, contact, phone, brand, description,
                         budget, deadline, discount_percent, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
                    """,
                    (
                        code, user_id, service, name, contact, phone, brand or "", description,
                        budget, deadline, int(discount_percent), timestamp, timestamp,
                    ),
                )
                await db.commit()
                return code, int(cursor.lastrowid)
            except aiosqlite.IntegrityError:
                # شماره پیگیری تکراری شد؛ دوباره تلاش می‌کنیم
                continue
    raise RuntimeError("ساخت شماره پیگیری یکتا ناموفق بود.")


async def get_order(order_id: int) -> aiosqlite.Row | None:
    """دریافت سفارش با شناسه دیتابیس."""
    async with get_db() as db:
        cursor = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        return await cursor.fetchone()


async def get_order_by_code(code: str) -> aiosqlite.Row | None:
    """جستجوی سفارش با شماره پیگیری (بدون حساسیت به حروف بزرگ و کوچک)."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM orders WHERE UPPER(code) = UPPER(?) ORDER BY id DESC LIMIT 1",
            ((code or "").strip(),),
        )
        return await cursor.fetchone()


async def get_last_orders(limit: int = 10) -> list[aiosqlite.Row]:
    """دریافت آخرین سفارش‌ها."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,)
        )
        return list(await cursor.fetchall())


async def get_user_orders(user_id: int, limit: int = 10) -> list[aiosqlite.Row]:
    """سفارش‌های یک کاربر مشخص."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        )
        return list(await cursor.fetchall())


async def update_order_status(order_id: int, status: str) -> None:
    """تغییر وضعیت سفارش و به‌روزرسانی زمان تغییر."""
    async with get_db() as db:
        await db.execute(
            "UPDATE orders SET status = ?, updated_at = ? WHERE id = ?",
            (status, now_str(), order_id),
        )
        await db.commit()


async def count_orders() -> int:
    """تعداد کل سفارش‌ها."""
    async with get_db() as db:
        cursor = await db.execute("SELECT COUNT(*) AS c FROM orders")
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


async def count_today_orders() -> int:
    """تعداد سفارش‌های امروز."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT COUNT(*) AS c FROM orders WHERE created_at LIKE ?",
            (today_prefix(),),
        )
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


async def count_orders_by_status(status: str) -> int:
    """تعداد سفارش‌ها با یک وضعیت مشخص."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT COUNT(*) AS c FROM orders WHERE status = ?", (status,)
        )
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


async def count_user_orders(user_id: int) -> int:
    """تعداد سفارش‌های یک کاربر."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT COUNT(*) AS c FROM orders WHERE user_id = ?", (user_id,)
        )
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


async def count_user_active_orders(user_id: int) -> int:
    """تعداد پروژه‌های در جریانِ یک کاربر (در انتظار بررسی یا در حال بررسی)."""
    async with get_db() as db:
        cursor = await db.execute(
            """
            SELECT COUNT(*) AS c FROM orders
            WHERE user_id = ? AND status IN ('pending', 'reviewing')
            """,
            (user_id,),
        )
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


async def delete_order(order_id: int) -> bool:
    """حذف یک پروژه از دیتابیس؛ فقط مدیر از پنل این کار را می‌کند."""
    async with get_db() as db:
        cursor = await db.execute("DELETE FROM orders WHERE id = ?", (int(order_id),))
        await db.commit()
        return bool(cursor.rowcount)


async def delete_orders_by_status(status: str) -> int:
    """حذف همهٔ پروژه‌های یک وضعیت مشخص (مثل پروژه‌های ردشده)."""
    async with get_db() as db:
        cursor = await db.execute("DELETE FROM orders WHERE status = ?", (status,))
        await db.commit()
        return int(cursor.rowcount or 0)


# ------------------------------------------------------------------
# تنظیمات (مثل اعلامیه بالای ربات)
# ------------------------------------------------------------------
async def get_setting(key: str, default: str = "") -> str:
    """خواندن یک تنظیم از دیتابیس."""
    async with get_db() as db:
        cursor = await db.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = await cursor.fetchone()
        return str(row["value"]) if row else default


async def set_setting(key: str, value: str) -> None:
    """ذخیره یا به‌روزرسانی یک تنظیم."""
    async with get_db() as db:
        await db.execute(
            """
            INSERT INTO settings (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, value),
        )
        await db.commit()


async def delete_setting(key: str) -> None:
    """حذف یک تنظیم (مثلاً پاک کردن اعلامیه)."""
    async with get_db() as db:
        await db.execute("DELETE FROM settings WHERE key = ?", (key,))
        await db.commit()


# ------------------------------------------------------------------
# گزارش اقدامات مدیر (برای امنیت و بررسی بعدی)
# ------------------------------------------------------------------
async def log_admin_action(admin_id: int, action: str, detail: str = "") -> None:
    """ثبت هر اقدام مهم مدیر در پنل."""
    async with get_db() as db:
        await db.execute(
            "INSERT INTO admin_actions (admin_id, action, detail, created_at) VALUES (?, ?, ?, ?)",
            (int(admin_id), (action or "")[:200], (detail or "")[:500], now_str()),
        )
        await db.commit()


async def get_admin_actions(limit: int = 30) -> list[aiosqlite.Row]:
    """آخرین اقدامات ثبت‌شدهٔ مدیرها."""
    async with get_db() as db:
        cursor = await db.execute(
            "SELECT * FROM admin_actions ORDER BY id DESC LIMIT ?", (limit,)
        )
        return list(await cursor.fetchall())


async def count_admin_actions() -> int:
    """تعداد کل اقدامات ثبت‌شدهٔ مدیرها."""
    async with get_db() as db:
        cursor = await db.execute("SELECT COUNT(*) AS c FROM admin_actions")
        row = await cursor.fetchone()
        return int(row["c"]) if row else 0


async def clear_messages() -> int:
    """پاک کردن همهٔ پیام‌های ثبت‌شده در پنل گفتگوها."""
    async with get_db() as db:
        cursor = await db.execute("DELETE FROM messages")
        await db.commit()
        return int(cursor.rowcount or 0)


async def clear_admin_actions() -> int:
    """پاک کردن گزارش اقدامات مدیر."""
    async with get_db() as db:
        cursor = await db.execute("DELETE FROM admin_actions")
        await db.commit()
        return int(cursor.rowcount or 0)


async def reset_all_data() -> dict[str, int]:
    """ریست کامل داده‌ها: پیام‌ها، پروژه‌ها، کاربران و تنظیمات.

    گزارش اقدامات مدیر عمداً باقی می‌ماند تا سابقهٔ امنیتی حفظ شود.
    """
    removed: dict[str, int] = {}
    async with get_db() as db:
        for table, label in (
            ("messages", "پیام"),
            ("orders", "پروژه"),
            ("users", "کاربر"),
            ("settings", "تنظیم"),
        ):
            cursor = await db.execute(f"DELETE FROM {table}")
            removed[label] = int(cursor.rowcount or 0)
        await db.commit()
    return removed
