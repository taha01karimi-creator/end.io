"""
پنل مدیریت ربات.

امکانات:
• آمار کاربران، پروژه‌ها و پروژه‌های امروز
• مشاهده آخرین پروژه‌ها، جستجو با شماره پیگیری و تغییر وضعیت
• مشاهده تمام گفتگوهای ربات و ارسال پیام به هر کاربر
• تنظیم یا حذف اعلامیه بالای ربات
• ارسال پیام همگانی با تایید و مدیریت کاربران بلاک‌کننده
• دریافت خروجی CSV از آیدی عددی مشتری‌ها

تمام این بخش فقط برای آیدی‌های عددی تنظیم‌شده در فایل .env در دسترس است.
"""

from __future__ import annotations

import asyncio
import csv
import io
import logging
import math

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, FSInputFile, Message, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

import config
from database import db
from keyboards import inline as kb
from middlewares.access import invalidate as invalidate_block_cache
from states.forms import AdminStates
from utils.helpers import (
    MESSAGE_KIND_LABELS,
    STATUS_LABELS,
    display_name,
    esc,
    format_order_card,
    format_user_card,
    now_str,
    show,
)

router = Router(name="admin")
logger = logging.getLogger(__name__)

# محدود کردن همه هندلرهای این فایل به مدیرها
router.message.filter(F.from_user.id.in_(list(config.ADMIN_IDS)))
router.callback_query.filter(F.from_user.id.in_(list(config.ADMIN_IDS)))

PAGE_SIZE = 8
ANNOUNCEMENT_KEY = "announcement"
CHAT_PREVIEW_LIMIT = 12

# دستورهایی که نباید توسط هندلرهای حالت مصرف شوند
COMMANDS_GUARD = ~Command("start", "cancel", "admin", "broadcast")


async def _panel_text() -> str:
    """متن پنل اصلی همراه با خلاصه آمار."""
    users = await db.count_users()
    orders = await db.count_orders()
    today = await db.count_today_orders()
    pending = await db.count_orders_by_status("pending")
    blocked = await db.count_blocked_users()
    return (
        "🛠 <b>پنل مدیریت</b>\n\n"
        "از این بخش می‌تونی همه‌چیز ربات رو مدیریت کنی:\n"
        "پروژه‌ها، کاربران، گفتگوها، اعلامیه و ارسال همگانی.\n\n"
        f"👥 کاربران: <b>{users}</b>\n"
        f"📦 کل پروژه‌ها: <b>{orders}</b>\n"
        f"🗓 پروژه‌های امروز: <b>{today}</b>\n"
        f"🕓 در انتظار بررسی: <b>{pending}</b>\n"
        f"🚫 محدودشده: <b>{blocked}</b>\n\n"
        "یکی از گزینه‌های زیر رو انتخاب کن 👇"
    )


async def _order_full_text(order) -> str:
    """متن کامل پروژه همراه با اطلاعات تلگرام مشتری."""
    text = format_order_card(order)
    user = await db.get_user(int(order["user_id"]))
    if user:
        text += (
            "\n\n👤 تلگرام مشتری: "
            f"{esc(display_name(user['full_name'], user['username'], user['user_id']))}"
        )
    return text


def _status_message(code: str, status: str) -> str:
    """ساخت پیام اطلاع‌رسانی تغییر وضعیت برای مشتری."""
    if status == "reviewing":
        return (
            f"🔍 پروژه <code>{esc(code)}</code> در حال بررسی است.\n"
            "جزئیات رو بررسی می‌کنیم و به‌زودی نتیجه رو بهت اطلاع می‌دیم. 🙏"
        )
    if status == "accepted":
        return (
            f"✅ خبر خوب! پروژه <code>{esc(code)}</code> پذیرفته شد.\n"
            "برای هماهنگی مراحل بعدی از طریق راه ارتباطی ثبت‌شده با تو تماس می‌گیریم. 🚀"
        )
    if status == "rejected":
        return (
            f"❌ متأسفانه پروژه <code>{esc(code)}</code> رد شد.\n"
            "اگر دوست داری دلیلش رو بدونی یا پروژه رو با شرایط دیگه‌ای بررسی کنیم، "
            "از دکمهٔ «پشتیبانی» مستقیم در تلگرام پیام بده."
        )
    return f"وضعیت پروژه <code>{esc(code)}</code> به‌روزرسانی شد."


def _message_status_kb():
    """دکمه ارتباط با پشتیبانی در پیام‌های اطلاع‌رسانی وضعیت."""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="💬 پشتیبانی", url=config.CONTACT_LINK))
    return builder.as_markup()


# ------------------------------------------------------------------
# ورود به پنل
# ------------------------------------------------------------------
@router.message(Command("admin"))
async def admin_panel(message: Message, state: FSMContext) -> None:
    """باز کردن پنل مدیریت."""
    await state.clear()
    if message.from_user:
        await db.log_admin_action(message.from_user.id, "ورود به پنل مدیریت")
    await message.answer(await _panel_text(), reply_markup=kb.admin_panel_kb())


@router.message(Command("cancel"))
async def admin_cancel(message: Message, state: FSMContext) -> None:
    """لغو هر عملیات مدیریتی جاری."""
    await state.clear()
    await message.answer("✅ عملیات جاری لغو شد.", reply_markup=kb.admin_panel_kb())


@router.callback_query(F.data == "a:panel")
async def admin_panel_callback(callback: CallbackQuery, state: FSMContext) -> None:
    """بازگشت به پنل مدیریت از طریق دکمه."""
    await state.clear()
    await show(callback, await _panel_text(), kb.admin_panel_kb())
    await callback.answer()


@router.callback_query(F.data == "a:noop")
async def admin_noop(callback: CallbackQuery) -> None:
    """دکمه‌های بدون عملیات در پنل."""
    await callback.answer()


@router.callback_query(F.data == "a:stats")
async def admin_stats(callback: CallbackQuery) -> None:
    """نمایش آمار کامل ربات."""
    users = await db.count_users()
    orders = await db.count_orders()
    today = await db.count_today_orders()
    pending = await db.count_orders_by_status("pending")
    reviewing = await db.count_orders_by_status("reviewing")
    accepted = await db.count_orders_by_status("accepted")
    rejected = await db.count_orders_by_status("rejected")
    blocked = await db.count_blocked_users()
    actions = await db.count_admin_actions()
    messages = await db.count_messages()

    text = (
        "📊 <b>آمار ربات</b>\n\n"
        f"🗓 زمان: {esc(now_str())}\n\n"
        "👥 <b>کاربران</b>\n"
        f"کل کاربران: <b>{users}</b>\n"
        f"🚫 محدودشده: <b>{blocked}</b>\n\n"
        "📦 <b>پروژه‌ها</b>\n"
        f"کل پروژه‌ها: <b>{orders}</b>\n"
        f"امروز: <b>{today}</b>\n"
        f"🕓 در انتظار: <b>{pending}</b>\n"
        f"🔍 در حال بررسی: <b>{reviewing}</b>\n"
        f"✅ پذیرفته‌شده: <b>{accepted}</b>\n"
        f"❌ ردشده: <b>{rejected}</b>\n\n"
        f"💬 پیام‌های ثبت‌شده: <b>{messages}</b>\n"
        f"🛡 اقدامات ثبت‌شدهٔ مدیر: <b>{actions}</b>"
    )
    await show(callback, text, kb.admin_back_kb())
    await callback.answer()


# ------------------------------------------------------------------
# پروژه‌ها
# ------------------------------------------------------------------
@router.callback_query(F.data == "a:orders")
async def admin_orders(callback: CallbackQuery) -> None:
    """نمایش آخرین پروژه‌ها."""
    orders = await db.get_last_orders(10)
    lines = ["📦 <b>آخرین پروژه‌ها</b>", ""]
    if not orders:
        lines.append("هنوز هیچ پروژهی ثبت نشده است.")
    else:
        for order in orders:
            status = STATUS_LABELS.get(order["status"], str(order["status"]))
            lines.append(
                f"• <code>{esc(order['code'])}</code> — {esc(order['name'])}\n"
                f"  {esc(order['service'])}\n"
                f"  {status} | {esc(order['created_at'])}\n"
            )
        lines.append("برای مشاهده جزئیات و تغییر وضعیت، روی هر پروژه بزن.")
    await show(callback, "\n".join(lines), kb.admin_orders_kb(orders))
    await callback.answer()


@router.callback_query(F.data.startswith("a:order:"))
async def admin_order_detail(callback: CallbackQuery) -> None:
    """نمایش جزئیات یک پروژه خاص."""
    raw_id = callback.data.split(":")
    if len(raw_id) < 3 or not raw_id[2].isdigit():
        await callback.answer("پروژه نامعتبر است.", show_alert=True)
        return

    order = await db.get_order(int(raw_id[2]))
    if not order:
        await callback.answer("این پروژه پیدا نشد.", show_alert=True)
        return

    await show(callback, await _order_full_text(order), kb.order_actions_kb(order))
    await callback.answer()


@router.callback_query(F.data.startswith("a:oset:"))
async def admin_order_status(callback: CallbackQuery, state: FSMContext) -> None:
    """تغییر وضعیت پروژه و اطلاع‌رسانی به مشتری."""
    parts = callback.data.split(":")
    if len(parts) < 4 or not parts[2].isdigit():
        await callback.answer("درخواست نامعتبر است.", show_alert=True)
        return

    order_id = int(parts[2])
    status = parts[3]
    if status not in STATUS_LABELS:
        await callback.answer("وضعیت نامعتبر است.", show_alert=True)
        return

    order = await db.get_order(order_id)
    if not order:
        await callback.answer("این پروژه پیدا نشد.", show_alert=True)
        return

    await state.clear()
    await db.update_order_status(order_id, status)
    logger.info("مدیر %s وضعیت پروژه %s را به %s تغییر داد.", callback.from_user.id, order["code"], status)
    await db.log_admin_action(
        callback.from_user.id,
        "تغییر وضعیت پروژه",
        f"{order['code']} → {STATUS_LABELS[status]}",
    )
    updated = await db.get_order(order_id)
    if not updated:
        await callback.answer("خطا در به‌روزرسانی پروژه.", show_alert=True)
        return

    await callback.answer(f"وضعیت به «{STATUS_LABELS[status]}» تغییر کرد.")

    # به‌روزرسانی پیام پنل
    try:
        if callback.message:
            await callback.message.edit_text(
                await _order_full_text(updated),
                reply_markup=kb.order_actions_kb(updated),
            )
    except TelegramBadRequest:
        logger.debug("ویرایش پیام پروژه %s ممکن نبود.", order_id)

    # اطلاع‌رسانی به مشتری
    customer_text = _status_message(updated["code"], status)
    try:
        await callback.bot.send_message(
            int(updated["user_id"]),
            customer_text,
            reply_markup=_message_status_kb(),
        )
        await db.log_message(int(updated["user_id"]), "out", "text", customer_text)
    except TelegramForbiddenError:
        await db.mark_blocked(int(updated["user_id"]), True)
        logger.info("کاربر %s ربات را بلاک کرده است؛ پیام وضعیت ارسال نشد.", updated["user_id"])
    except Exception:
        logger.exception("ارسال پیام تغییر وضعیت به کاربر %s ناموفق بود.", updated["user_id"])


# ------------------------------------------------------------------
# حذف پروژه (فقط پروژه‌های ردشده)
# ------------------------------------------------------------------
@router.callback_query(F.data.startswith("a:odel:"))
async def admin_order_delete_ask(callback: CallbackQuery) -> None:
    """درخواست تایید حذف یک پروژهٔ ردشده."""
    parts = callback.data.split(":")
    if len(parts) < 3 or not parts[2].isdigit():
        await callback.answer("پروژه نامعتبر است.", show_alert=True)
        return

    order_id = int(parts[2])
    order = await db.get_order(order_id)
    if not order:
        await callback.answer("این پروژه پیدا نشد.", show_alert=True)
        return
    if order["status"] != "rejected":
        await callback.answer("فقط پروژه‌های ردشده پاک می‌شوند.", show_alert=True)
        return

    await show(
        callback,
        "🗑 <b>حذف پروژه</b>\n\n"
        f"پروژه <code>{esc(order['code'])}</code> از دیتابیس پاک می‌شود.\n"
        "شماره پیگیری آن دیگر کار نمی‌کند و از «پروژه‌های ثبت شده» مشتری هم حذف می‌شود.\n\n"
        "مطمئنی؟",
        kb.admin_delete_confirm_kb(f"a:odel_yes:{order_id}", f"a:order:{order_id}"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("a:odel_yes:"))
async def admin_order_delete(callback: CallbackQuery, state: FSMContext) -> None:
    """حذف نهایی یک پروژهٔ ردشده."""
    parts = callback.data.split(":")
    if len(parts) < 3 or not parts[2].isdigit():
        await callback.answer("پروژه نامعتبر است.", show_alert=True)
        return

    order_id = int(parts[2])
    order = await db.get_order(order_id)
    if not order:
        await callback.answer("این پروژه از قبل پاک شده است.", show_alert=True)
        return
    if order["status"] != "rejected":
        await callback.answer("فقط پروژه‌های ردشده پاک می‌شوند.", show_alert=True)
        return

    await state.clear()
    removed = await db.delete_order(order_id)
    if removed:
        await db.log_admin_action(
            callback.from_user.id, "حذف پروژه", f"{order['code']} (ردشده)"
        )
        logger.info("مدیر %s پروژهٔ ردشده %s را حذف کرد.", callback.from_user.id, order["code"])

    orders = await db.get_last_orders(10)
    lines = ["📦 <b>آخرین پروژه‌ها</b>", ""]
    if not orders:
        lines.append("هنوز هیچ پروژه‌ای ثبت نشده است.")
    else:
        for item in orders:
            status = STATUS_LABELS.get(item["status"], str(item["status"]))
            lines.append(
                f"• <code>{esc(item['code'])}</code> — {esc(item['name'])}\n"
                f"  {esc(item['service'])}\n"
                f"  {status} | {esc(item['created_at'])}"
            )
        lines.append("برای مشاهده جزئیات و تغییر وضعیت، روی هر پروژه بزن.")

    await show(
        callback,
        f"✅ پروژه <code>{esc(order['code'])}</code> پاک شد.\n\n" + "\n".join(lines),
        kb.admin_orders_kb(orders),
    )
    await callback.answer("پروژه حذف شد.")


@router.callback_query(F.data == "a:odelrej")
async def admin_delete_rejected_ask(callback: CallbackQuery) -> None:
    """درخواست تایید حذف همهٔ پروژه‌های ردشده."""
    total = await db.count_orders_by_status("rejected")
    if not total:
        await callback.answer("پروژهٔ ردشده‌ای وجود ندارد.", show_alert=True)
        return
    await show(
        callback,
        "🗑 <b>حذف پروژه‌های ردشده</b>\n\n"
        f"{total} پروژهٔ ردشده برای همیشه پاک می‌شود.\n"
        "پروژه‌های در انتظار و پذیرفته‌شده دست‌نخورده می‌مانند.\n\n"
        "مطمئنی؟",
        kb.admin_delete_confirm_kb("a:odelrej_yes", "a:orders"),
    )
    await callback.answer()


@router.callback_query(F.data == "a:odelrej_yes")
async def admin_delete_rejected(callback: CallbackQuery, state: FSMContext) -> None:
    """حذف همهٔ پروژه‌های ردشده."""
    await state.clear()
    removed = await db.delete_orders_by_status("rejected")
    await db.log_admin_action(
        callback.from_user.id, "حذف پروژه‌های ردشده", f"{removed} پروژه"
    )
    logger.info("مدیر %s تعداد %s پروژهٔ ردشده را حذف کرد.", callback.from_user.id, removed)

    orders = await db.get_last_orders(10)
    lines = ["📦 <b>آخرین پروژه‌ها</b>", ""]
    if not orders:
        lines.append("هنوز هیچ پروژه‌ای ثبت نشده است.")
    else:
        for item in orders:
            status = STATUS_LABELS.get(item["status"], str(item["status"]))
            lines.append(
                f"• <code>{esc(item['code'])}</code> — {esc(item['name'])}\n"
                f"  {esc(item['service'])}\n"
                f"  {status} | {esc(item['created_at'])}"
            )
        lines.append("برای مشاهده جزئیات و تغییر وضعیت، روی هر پروژه بزن.")

    await show(
        callback,
        f"✅ {removed} پروژهٔ ردشده پاک شد.\n\n" + "\n".join(lines),
        kb.admin_orders_kb(orders),
    )
    await callback.answer("پروژه‌های ردشده پاک شدند.")


# ------------------------------------------------------------------
# جستجوی پروژه
# ------------------------------------------------------------------
@router.callback_query(F.data == "a:search")
async def admin_search_start(callback: CallbackQuery, state: FSMContext) -> None:
    """شروع جستجوی پروژه با شماره پیگیری."""
    await state.set_state(AdminStates.search)
    await show(
        callback,
        "🔎 <b>جستجوی پروژه</b>\n\n"
        "شماره پیگیری پروژه رو بفرست.\n"
        "مثال: <code>CL-AB12CD</code>\n\n"
        "برای انصراف دستور /cancel رو بفرست.",
        kb.admin_back_kb(),
    )
    await callback.answer()


@router.message(AdminStates.search, COMMANDS_GUARD)
async def admin_search_result(message: Message, state: FSMContext) -> None:
    """جستجوی پروژه با شماره پیگیری واردشده."""
    code = (message.text or "").strip()
    await state.clear()

    order = await db.get_order_by_code(code)
    if not order:
        await message.answer(
            f"❌ پروژهی با شماره پیگیری <code>{esc(code)}</code> پیدا نشد.\n"
            "شماره رو بررسی کن و دوباره از پنل جستجو کن.",
            reply_markup=kb.admin_panel_kb(),
        )
        return

    await message.answer(await _order_full_text(order), reply_markup=kb.order_actions_kb(order))


# ------------------------------------------------------------------
# کاربران
# ------------------------------------------------------------------
@router.callback_query(F.data.startswith("a:users:"))
async def admin_users(callback: CallbackQuery) -> None:
    """نمایش لیست کاربران با صفحه‌بندی."""
    try:
        page = int(callback.data.split(":")[2])
    except (IndexError, ValueError):
        page = 0

    total = await db.count_users()
    total_pages = max(1, math.ceil(total / PAGE_SIZE))
    page = max(0, min(page, total_pages - 1))
    users = await db.get_users(PAGE_SIZE, page * PAGE_SIZE)

    text = (
        "👥 <b>کاربران ربات</b>\n\n"
        f"تعداد کل: <b>{total}</b>\n"
        f"صفحه {page + 1} از {total_pages}\n\n"
        "برای دیدن اطلاعات و گفتگو، روی هر کاربر بزن 👇"
    )
    await show(callback, text, kb.admin_users_kb(users, page, total_pages))
    await callback.answer()


async def _user_card_text(user) -> str:
    """متن کامل کارت یک کاربر همراه با پروژه‌های اخیرش."""
    user_id = int(user["user_id"])
    orders_count = await db.count_user_orders(user_id)
    messages_count = await db.count_user_messages(user_id)
    orders = await db.get_user_orders(user_id, 5)

    text = format_user_card(user, orders_count, messages_count)
    if orders:
        text += "\n\n📦 <b>آخرین پروژه‌ها:</b>\n"
        for order in orders:
            status = STATUS_LABELS.get(order["status"], str(order["status"]))
            text += f"• <code>{esc(order['code'])}</code> — {status}\n"
    return text


@router.callback_query(F.data.startswith("a:user:"))
async def admin_user_card(callback: CallbackQuery) -> None:
    """نمایش اطلاعات یک کاربر."""
    parts = callback.data.split(":")
    if len(parts) < 3 or not parts[2].isdigit():
        await callback.answer("کاربر نامعتبر است.", show_alert=True)
        return

    user_id = int(parts[2])
    user = await db.get_user(user_id)
    if not user:
        await callback.answer("این کاربر پیدا نشد.", show_alert=True)
        return

    text = await _user_card_text(user)

    await show(
        callback,
        text,
        kb.admin_user_card_kb(
            user_id,
            username=user["username"] or "",
            blocked=bool(user["is_blocked"]),
        ),
    )
    await callback.answer()


# ------------------------------------------------------------------
# محدود کردن کاربر و جستجوی کاربر
# ------------------------------------------------------------------
@router.callback_query(F.data.startswith("a:block:"))
async def admin_block_user(callback: CallbackQuery, state: FSMContext) -> None:
    """محدود کردن یک کاربر تا ربات به او پاسخ ندهد."""
    parts = callback.data.split(":")
    if len(parts) < 3 or not parts[2].isdigit():
        await callback.answer("کاربر نامعتبر است.", show_alert=True)
        return

    user_id = int(parts[2])
    if user_id in config.ADMIN_IDS:
        await callback.answer("مدیر ربات قابل محدود کردن نیست.", show_alert=True)
        return

    user = await db.get_user(user_id)
    if not user:
        await callback.answer("این کاربر پیدا نشد.", show_alert=True)
        return

    await state.clear()
    await db.mark_blocked(user_id, True)
    invalidate_block_cache(user_id)
    await db.log_admin_action(callback.from_user.id, "محدود کردن کاربر", str(user_id))
    logger.info("مدیر %s کاربر %s را محدود کرد.", callback.from_user.id, user_id)

    # اطلاع دادن به خود کاربر که دسترسی‌اش محدود شده و راه ارتباط با پشتیبانی باز است
    try:
        await callback.bot.send_message(user_id, kb.BLOCKED_TEXT, reply_markup=kb.blocked_kb())
        await db.log_message(user_id, "out", "text", "دسترسی شما به ربات محدود شد.")
    except TelegramForbiddenError:
        logger.info("کاربر %s ربات را بلاک کرده و پیام محدودیت ارسال نشد.", user_id)
    except Exception:
        logger.exception("ارسال پیام محدودیت به کاربر %s ناموفق بود.", user_id)

    await show(
        callback,
        f"🚫 کاربر <code>{user_id}</code> محدود شد و از این به بعد ربات به او پاسخ نمی‌دهد.\n\n"
        + await _user_card_text(user),
        kb.admin_user_card_kb(user_id, username=user["username"] or "", blocked=True),
    )
    await callback.answer("کاربر محدود شد.")


@router.callback_query(F.data.startswith("a:unblock:"))
async def admin_unblock_user(callback: CallbackQuery, state: FSMContext) -> None:
    """رفع محدودیت یک کاربر."""
    parts = callback.data.split(":")
    if len(parts) < 3 or not parts[2].isdigit():
        await callback.answer("کاربر نامعتبر است.", show_alert=True)
        return

    user_id = int(parts[2])
    user = await db.get_user(user_id)
    if not user:
        await callback.answer("این کاربر پیدا نشد.", show_alert=True)
        return

    await state.clear()
    await db.mark_blocked(user_id, False)
    invalidate_block_cache(user_id)
    await db.log_admin_action(callback.from_user.id, "رفع محدودیت کاربر", str(user_id))
    logger.info("مدیر %s محدودیت کاربر %s را برداشت.", callback.from_user.id, user_id)
    await show(
        callback,
        f"✅ محدودیت کاربر <code>{user_id}</code> برداشته شد.\n\n" + await _user_card_text(user),
        kb.admin_user_card_kb(user_id, username=user["username"] or "", blocked=False),
    )
    await callback.answer("محدودیت برداشته شد.")


@router.callback_query(F.data == "a:usearch")
async def admin_user_search_start(callback: CallbackQuery, state: FSMContext) -> None:
    """شروع جستجوی کاربر با آیدی عددی."""
    await state.set_state(AdminStates.user_search)
    await show(
        callback,
        "🔎 <b>جستجوی کاربر</b>\n\n"
        "آیدی عددی کاربر رو بفرست تا اطلاعاتش رو ببینی.\n"
        "مثال: <code>123456789</code>\n\n"
        "برای انصراف دستور /cancel رو بفرست.",
        kb.admin_back_kb(),
    )
    await callback.answer()


@router.message(AdminStates.user_search, COMMANDS_GUARD)
async def admin_user_search_result(message: Message, state: FSMContext) -> None:
    """نمایش کارت کاربری که آیدی‌اش جستجو شده است."""
    raw = (message.text or "").strip().lstrip("@")
    await state.clear()

    if not raw.isdigit():
        await message.answer(
            "⚠️ آیدی عددی معتبر نیست. فقط عدد بفرست.",
            reply_markup=kb.admin_panel_kb(),
        )
        return

    user = await db.get_user(int(raw))
    if not user:
        await message.answer(
            f"❌ کاربری با آیدی <code>{esc(raw)}</code> پیدا نشد.",
            reply_markup=kb.admin_panel_kb(),
        )
        return

    await message.answer(
        await _user_card_text(user),
        reply_markup=kb.admin_user_card_kb(
            int(user["user_id"]),
            username=user["username"] or "",
            blocked=bool(user["is_blocked"]),
        ),
    )


# ------------------------------------------------------------------
# گفتگوها (مشاهده تمام چت‌های ربات)
# ------------------------------------------------------------------
@router.callback_query(F.data.startswith("a:chats:"))
async def admin_chats(callback: CallbackQuery) -> None:
    """نمایش کاربرانی که در ربات گفتگو دارند."""
    try:
        page = int(callback.data.split(":")[2])
    except (IndexError, ValueError):
        page = 0

    exclude = list(config.ADMIN_IDS)
    total = await db.count_chat_users(exclude)
    total_pages = max(1, math.ceil(total / PAGE_SIZE))
    page = max(0, min(page, total_pages - 1))
    chats = await db.get_chat_users(PAGE_SIZE, page * PAGE_SIZE, exclude)

    text = (
        "💬 <b>گفتگوهای کاربران</b>\n\n"
        "همه پیام‌ها و کلیک‌های هر کاربر اینجا ذخیره می‌شود.\n"
        f"تعداد کاربران دارای پیام: <b>{total}</b>\n"
        f"صفحه {page + 1} از {total_pages}\n\n"
        "برای مشاهده گفتگو، روی هر کاربر بزن 👇"
    )
    await show(callback, text, kb.admin_chats_kb(chats, page, total_pages))
    await callback.answer()


@router.callback_query(F.data.startswith("a:chat:"))
async def admin_chat_view(callback: CallbackQuery) -> None:
    """نمایش آخرین پیام‌های یک کاربر."""
    parts = callback.data.split(":")
    if len(parts) < 3 or not parts[2].isdigit():
        await callback.answer("کاربر نامعتبر است.", show_alert=True)
        return

    user_id = int(parts[2])
    user = await db.get_user(user_id)
    if not user:
        await callback.answer("این کاربر پیدا نشد.", show_alert=True)
        return

    messages = await db.get_user_messages(user_id, CHAT_PREVIEW_LIMIT)
    lines = [
        f"💬 <b>گفتگوی {esc(user['full_name'] or 'کاربر')}</b>",
        f"🆔 <code>{user_id}</code>",
        "",
    ]
    if not messages:
        lines.append("هنوز پیامی از این کاربر ثبت نشده است.")
    for item in messages:
        who = "👤 کاربر" if item["direction"] == "in" else "🛠 ربات / پشتیبان"
        kind = MESSAGE_KIND_LABELS.get(item["kind"], "پیام")
        body = esc((item["text"] or "")[:180]) or "[بدون متن]"
        lines.append(f"{who} · {esc(item['created_at'])} · {kind}\n{body}\n➖➖➖➖➖➖")

    text = "\n".join(lines)
    if len(text) > 3900:
        # بریدن از انتهای خط، تا هیچ تگ HTML نیمه‌کاره نماند و تلگرام خطای پارس ندهد
        cut = text.rfind("\n", 0, 3900)
        if cut <= 0:
            cut = 3900
        text = text[:cut] + "\n\n… (برای دیدن همه پیام‌ها فایل گفتگو را دریافت کن)"

    await show(callback, text, kb.admin_chat_kb(user_id))
    await callback.answer()


@router.callback_query(F.data.startswith("a:chatfile:"))
async def admin_chat_file(callback: CallbackQuery) -> None:
    """ارسال فایل کامل گفتگوی یک کاربر."""
    parts = callback.data.split(":")
    if len(parts) < 3 or not parts[2].isdigit():
        await callback.answer("کاربر نامعتبر است.", show_alert=True)
        return

    user_id = int(parts[2])
    user = await db.get_user(user_id)
    if not user:
        await callback.answer("این کاربر پیدا نشد.", show_alert=True)
        return

    messages = await db.get_user_messages(user_id, 500)
    lines = [
        "گزارش گفتگوی کاربر با ربات",
        f"نام: {user['full_name']}",
        f"نام کاربری: @{user['username']}" if user["username"] else "نام کاربری: ندارد",
        f"آیدی عددی: {user_id}",
        f"تاریخ تهیه گزارش: {now_str()}",
        "=" * 45,
        "",
    ]
    if not messages:
        lines.append("هیچ پیامی ثبت نشده است.")
    for item in messages:
        who = "کاربر" if item["direction"] == "in" else "ربات/پشتیبان"
        lines.append(f"[{item['created_at']}] {who} ({MESSAGE_KIND_LABELS.get(item['kind'], 'پیام')}): {item['text']}")

    content = "\n".join(lines).encode("utf-8-sig")
    document = BufferedInputFile(content, filename=f"chat-{user_id}.txt")
    await callback.bot.send_document(
        callback.from_user.id,
        document,
        caption=f"📥 گفتگوی کاربر <code>{user_id}</code>",
    )
    await callback.answer("فایل گفتگو ارسال شد.")


# ------------------------------------------------------------------
# پاسخ به کاربر
# ------------------------------------------------------------------
@router.callback_query(F.data.startswith("a:reply:"))
async def admin_reply_start(callback: CallbackQuery, state: FSMContext) -> None:
    """شروع پاسخ به یک کاربر مشخص."""
    parts = callback.data.split(":")
    if len(parts) < 3 or not parts[2].isdigit():
        await callback.answer("کاربر نامعتبر است.", show_alert=True)
        return

    user_id = int(parts[2])
    user = await db.get_user(user_id)
    if not user:
        await callback.answer("این کاربر پیدا نشد.", show_alert=True)
        return

    await state.set_state(AdminStates.reply)
    await state.update_data(target=user_id)
    await show(
        callback,
        "✍️ <b>ارسال پیام به کاربر</b>\n\n"
        f"👤 {esc(display_name(user['full_name'], user['username'], user['user_id']))}\n\n"
        "پیام خودت رو بنویس و بفرست. می‌تونی متن، عکس یا فایل بفرستی.\n"
        "پیام مستقیم برای همین کاربر ارسال می‌شه.\n\n"
        "برای انصراف دستور /cancel رو بفرست.",
        kb.admin_back_kb(),
    )
    await callback.answer()


@router.message(AdminStates.reply, COMMANDS_GUARD)
async def admin_reply_send(message: Message, state: FSMContext) -> None:
    """ارسال پیام مدیر به کاربر هدف."""
    data = await state.get_data()
    target = data.get("target")
    if not target:
        await state.clear()
        await message.answer("کاربر هدف پیدا نشد. لطفاً از پنل دوباره اقدام کن.", reply_markup=kb.admin_panel_kb())
        return

    target_id = int(target)
    text = (message.text or "").strip()
    if not text and not message.content_type:
        await message.answer("پیام معتبر نیست. دوباره تلاش کن.", reply_markup=kb.admin_back_kb())
        return

    try:
        if message.text:
            await message.bot.send_message(
                target_id,
                f"💬 <b>پیام از تیم {esc(config.BRAND_NAME)}:</b>\n\n{esc(message.text)}",
                reply_markup=_message_status_kb(),
            )
        else:
            await message.bot.send_message(
                target_id,
                f"💬 <b>پیام از تیم {esc(config.BRAND_NAME)}:</b>",
            )
            await message.copy_to(target_id)

        await db.log_message(target_id, "out", "text", text or "[پیوست]")
        await db.log_admin_action(callback.from_user.id, "ارسال پیام به کاربر", str(target_id))
        await state.clear()
        await message.answer("✅ پیام برای کاربر ارسال شد.", reply_markup=kb.admin_panel_kb())
    except TelegramForbiddenError:
        await db.mark_blocked(target_id, True)
        await state.clear()
        await message.answer(
            "⚠️ این کاربر ربات را بلاک کرده و پیام ارسال نشد.\n"
            "می‌توانی از طریق پروفایل تلگرام یا شماره ثبت‌شده با او تماس بگیری.",
            reply_markup=kb.admin_panel_kb(),
        )
    except Exception:
        logger.exception("ارسال پیام مدیر به کاربر %s ناموفق بود.", target_id)
        await state.clear()
        await message.answer(
            "⚠️ خطایی در ارسال پیام رخ داد. لطفاً دوباره تلاش کن.",
            reply_markup=kb.admin_panel_kb(),
        )


# ------------------------------------------------------------------
# اعلامیه بالای ربات
# ------------------------------------------------------------------
@router.callback_query(F.data == "a:ann")
async def admin_announcement(callback: CallbackQuery, state: FSMContext) -> None:
    """نمایش وضعیت اعلامیه بالای ربات."""
    await state.clear()
    current = await db.get_setting(ANNOUNCEMENT_KEY)
    if current:
        text = (
            "📢 <b>اعلامیه بالای ربات</b>\n\n"
            "متن فعلی:\n"
            "➖➖➖➖➖➖➖➖➖➖\n"
            f"{esc(current)}\n"
            "➖➖➖➖➖➖➖➖➖➖\n\n"
            "این متن بالای صفحه شروع همه کاربران نمایش داده می‌شود."
        )
    else:
        text = (
            "📢 <b>اعلامیه بالای ربات</b>\n\n"
            "در حال حاضر اعلامیه‌ای تنظیم نشده است.\n\n"
            "با نوشتن اعلامیه، متن شما بالای صفحه شروع ربات نمایش داده می‌شود؛ "
            "مناسب اطلاع‌رسانی تخفیف، تعطیلی یا خبرهای مهم."
        )
    await show(callback, text, kb.announcement_kb(bool(current)))
    await callback.answer()


@router.callback_query(F.data == "a:ann_set")
async def admin_announcement_set(callback: CallbackQuery, state: FSMContext) -> None:
    """شروع نوشتن اعلامیه."""
    await state.set_state(AdminStates.announcement)
    await show(
        callback,
        "✍️ <b>نوشتن اعلامیه</b>\n\n"
        "متن اعلامیه رو بفرست (حداکثر ۷۰۰ کاراکتر).\n"
        "این متن بالای صفحه شروع ربات نمایش داده می‌شه.\n\n"
        "برای انصراف دستور /cancel رو بفرست.",
        kb.admin_back_kb(),
    )
    await callback.answer()


@router.message(AdminStates.announcement, COMMANDS_GUARD)
async def admin_announcement_save(message: Message, state: FSMContext) -> None:
    """ذخیره اعلامیه جدید."""
    text = (message.text or "").strip()
    if not text:
        await message.answer("لطفاً متن اعلامیه را بفرست.", reply_markup=kb.admin_back_kb())
        return
    if len(text) > 700:
        await message.answer(
            "⚠️ متن اعلامیه خیلی طولانی است. حداکثر ۷۰۰ کاراکتر مجاز است.",
            reply_markup=kb.admin_back_kb(),
        )
        return

    await db.set_setting(ANNOUNCEMENT_KEY, text)
    await state.clear()
    await db.log_admin_action(message.from_user.id, "ثبت اعلامیه", text[:120])
    await message.answer(
        "✅ اعلامیه ذخیره شد و از این به بعد بالای پیام‌های ربات نمایش داده می‌شود.",
        reply_markup=kb.admin_panel_kb(),
    )


@router.callback_query(F.data == "a:ann_clear")
async def admin_announcement_clear(callback: CallbackQuery, state: FSMContext) -> None:
    """حذف اعلامیه فعلی."""
    await state.clear()
    await db.delete_setting(ANNOUNCEMENT_KEY)
    await db.log_admin_action(callback.from_user.id, "حذف اعلامیه")
    await show(
        callback,
        "🗑 اعلامیه حذف شد. از این به بعد پیام‌های ربات بدون اعلامیه نمایش داده می‌شوند.",
        kb.admin_panel_kb(),
    )
    await callback.answer("اعلامیه حذف شد.")


# ------------------------------------------------------------------
# خروجی آیدی مشتری‌ها
# ------------------------------------------------------------------
def _csv_safe(value) -> str:
    """خنثی کردن فرمول‌های مخرب اکسل (CSV injection) در ستون‌های متنی."""
    text = "" if value is None else str(value)
    if text[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


@router.callback_query(F.data == "a:backup")
async def admin_backup(callback: CallbackQuery, state: FSMContext) -> None:
    """ساخت و ارسال بکاپ دستی دیتابیس فقط با درخواست مدیر."""
    await state.clear()
    await callback.answer("در حال ساخت بکاپ...")

    stamp = now_str().replace("/", "-").replace(":", "-").replace(" ", "_")
    filename = f"codeline-backup-{stamp}.db"
    backup_path = config.BASE_DIR / "backups" / filename

    try:
        await db.create_backup(backup_path)
        size_kb = max(1, round(backup_path.stat().st_size / 1024))
        await callback.bot.send_document(
            callback.from_user.id,
            FSInputFile(backup_path, filename=filename),
            caption=(
                "💾 <b>بکاپ دستی دیتابیس</b>\n\n"
                f"🗓 زمان: <code>{esc(now_str())}</code>\n"
                f"📦 حجم: <b>{size_kb} KB</b>\n\n"
                "این فایل شامل کاربران، پروژه‌ها، پیام‌ها و تنظیمات است؛ آن را جای امن نگه دار."
            ),
        )
    except Exception:
        logger.exception("ساخت یا ارسال بکاپ دیتابیس ناموفق بود.")
        await callback.bot.send_message(
            callback.from_user.id,
            "❌ ساخت بکاپ ناموفق بود. هیچ تغییری در دیتابیس اصلی ایجاد نشد؛ دوباره تلاش کن.",
        )
    else:
        await db.log_admin_action(callback.from_user.id, "بکاپ دستی دیتابیس", filename)
    finally:
        try:
            backup_path.unlink(missing_ok=True)
        except OSError:
            logger.warning("حذف فایل بکاپ موقت ناموفق بود: %s", backup_path)


@router.callback_query(F.data == "a:export")
async def admin_export(callback: CallbackQuery) -> None:
    """ارسال فایل CSV از آیدی عددی همه کاربران."""
    users = await db.export_users()
    if not users:
        await callback.answer("هنوز کاربری در ربات ثبت نشده است.", show_alert=True)
        return

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["user_id", "full_name", "username", "first_seen", "last_seen", "is_blocked", "orders_count"])
    for user in users:
        writer.writerow([
            int(user["user_id"]),
            _csv_safe(user["full_name"]),
            _csv_safe(user["username"]),
            user["first_seen"],
            user["last_seen"],
            "yes" if user["is_blocked"] else "no",
            int(user["orders_count"]),
        ])

    content = buffer.getvalue().encode("utf-8-sig")
    document = BufferedInputFile(content, filename=f"codeline-users-{now_str().replace('/', '-').replace(':', '-')}.csv")
    await callback.bot.send_document(
        callback.from_user.id,
        document,
        caption=(
            f"📤 <b>خروجی کاربران</b>\n\n"
            f"تعداد: <b>{len(users)}</b>\n"
            "ستون <code>user_id</code> همان آیدی عددی مشتری‌هاست."
        ),
    )
    await callback.answer("فایل خروجی آماده شد.")


# ------------------------------------------------------------------
# امنیت، گزارش اقدامات و ریست کامل
# ------------------------------------------------------------------
@router.callback_query(F.data == "a:reset")
async def admin_security_panel(callback: CallbackQuery, state: FSMContext) -> None:
    """نمایش بخش امنیت: گزارش اقدامات و ریست داده‌ها."""
    await state.clear()
    messages = await db.count_messages()
    users = await db.count_users()
    orders = await db.count_orders()
    actions = await db.count_admin_actions()
    text = (
        "🛡 <b>امنیت، گزارش و ریست</b>\n\n"
        "این بخش برای امنیت و کنترل کامل ربات است؛ هر کاری که مدیر انجام بدهد "
        "همین‌جا ثبت می‌شود.\n\n"
        f"💬 پیام‌های ثبت‌شده: <b>{messages}</b>\n"
        f"👥 کاربران: <b>{users}</b>\n"
        f"📦 پروژه‌ها: <b>{orders}</b>\n"
        f"🗂 اقدامات ثبت‌شده: <b>{actions}</b>\n\n"
        "⚠️ پاک کردن پیام‌ها فقط حافظهٔ پنل را خالی می‌کند؛ ریست کامل همهٔ "
        "کاربران، پروژه‌ها و تنظیمات را حذف می‌کند."
    )
    await show(callback, text, kb.admin_reset_kb())
    await callback.answer()


@router.callback_query(F.data == "a:audit")
async def admin_audit_log(callback: CallbackQuery) -> None:
    """نمایش گزارش اقدامات اخیر مدیرها."""
    actions = await db.get_admin_actions(30)
    lines = ["🛡 <b>گزارش اقدامات مدیر</b>", ""]
    if not actions:
        lines.append("هنوز اقدامی ثبت نشده است.")
    else:
        for item in actions:
            detail = f" — {esc(item['detail'])}" if item["detail"] else ""
            lines.append(
                f"• {esc(item['created_at'])} | <code>{int(item['admin_id'])}</code>\n"
                f"  {esc(item['action'])}{detail}"
            )
    await show(callback, "\n".join(lines), kb.admin_reset_kb())
    await callback.answer()


@router.callback_query(F.data == "a:reset_msgs_ask")
async def admin_reset_messages_ask(callback: CallbackQuery) -> None:
    """تایید پاک کردن پیام‌های ثبت‌شده."""
    total = await db.count_messages()
    await show(
        callback,
        "🗑 <b>پاک کردن پیام‌های ثبت‌شده</b>\n\n"
        f"{total} پیام از حافظهٔ پنل گفتگوها پاک می‌شود.\n"
        "کاربران و پروژه‌ها باقی می‌مانند.\n\n"
        "مطمئنی؟",
        kb.admin_reset_confirm_kb("msgs"),
    )
    await callback.answer()


@router.callback_query(F.data == "a:reset_msgs_yes")
async def admin_reset_messages(callback: CallbackQuery, state: FSMContext) -> None:
    """پاک کردن همهٔ پیام‌های ثبت‌شده."""
    await state.clear()
    removed = await db.clear_messages()
    await db.log_admin_action(callback.from_user.id, "پاک کردن پیام‌های پنل", f"{removed} پیام")
    await show(
        callback,
        f"✅ {removed} پیام از پنل گفتگوها پاک شد.\n\n"
        "کاربران و پروژه‌ها دست‌نخورده ماندند.",
        kb.admin_panel_kb(),
    )
    await callback.answer("پیام‌ها پاک شد.")


@router.callback_query(F.data == "a:reset_all_ask")
async def admin_reset_all_ask(callback: CallbackQuery) -> None:
    """تایید ریست کامل داده‌ها."""
    users = await db.count_users()
    orders = await db.count_orders()
    messages = await db.count_messages()
    await show(
        callback,
        "♻️ <b>ریست کامل داده‌ها</b>\n\n"
        f"حذف می‌شود:\n"
        f"• {messages} پیام ثبت‌شده\n"
        f"• {orders} پروژه\n"
        f"• {users} کاربر\n"
        "• اعلامیه و تنظیمات\n\n"
        "گزارش اقدامات مدیر باقی می‌ماند.\n"
        "⚠️ این کار برگشت‌پذیر نیست. مطمئنی؟",
        kb.admin_reset_confirm_kb("all"),
    )
    await callback.answer()


@router.callback_query(F.data == "a:reset_all_yes")
async def admin_reset_all(callback: CallbackQuery, state: FSMContext) -> None:
    """ریست کامل داده‌های ربات."""
    await state.clear()
    removed = await db.reset_all_data()
    await db.log_admin_action(
        callback.from_user.id,
        "ریست کامل داده‌ها",
        ", ".join(f"{label}: {count}" for label, count in removed.items()),
    )
    await show(
        callback,
        "✅ <b>ریست کامل انجام شد</b>\n\n"
        f"💬 پیام: {removed.get('پیام', 0)}\n"
        f"📦 پروژه: {removed.get('پروژه', 0)}\n"
        f"👥 کاربر: {removed.get('کاربر', 0)}\n\n"
        "ربات از صفر شروع می‌کند. گزارش اقدامات برای امنیت باقی مانده است.",
        kb.admin_panel_kb(),
    )
    await callback.answer("ریست شد.")


# ------------------------------------------------------------------
# ارسال همگانی
# ------------------------------------------------------------------
@router.message(Command("broadcast"))
async def broadcast_command(message: Message, state: FSMContext) -> None:
    """شروع ارسال پیام همگانی با دستور /broadcast."""
    await state.set_state(AdminStates.broadcast)
    total = await db.count_users()
    await message.answer(
        "📨 <b>ارسال همگانی</b>\n\n"
        "پیام خودت رو بفرست (متن، عکس یا فایل).\n"
        "بعد از ارسال، پیش‌نمایش و دکمه تایید نمایش داده می‌شه.\n\n"
        f"👥 این پیام برای <b>{total}</b> کاربر ارسال خواهد شد.\n\n"
        "برای انصراف دستور /cancel رو بفرست.",
        reply_markup=kb.broadcast_cancel_kb(),
    )


@router.callback_query(F.data == "a:bcast")
async def broadcast_start(callback: CallbackQuery, state: FSMContext) -> None:
    """شروع ارسال همگانی از پنل مدیریت."""
    await state.set_state(AdminStates.broadcast)
    total = await db.count_users()
    await show(
        callback,
        "📨 <b>ارسال همگانی</b>\n\n"
        "پیام خودت رو بفرست (متن، عکس یا فایل).\n"
        "بعد از ارسال، پیش‌نمایش و دکمه تایید نمایش داده می‌شه.\n\n"
        f"👥 این پیام برای <b>{total}</b> کاربر ارسال خواهد شد.\n\n"
        "برای انصراف دستور /cancel رو بفرست.",
        kb.broadcast_cancel_kb(),
    )
    await callback.answer()


@router.message(AdminStates.broadcast, COMMANDS_GUARD)
async def broadcast_preview(message: Message, state: FSMContext) -> None:
    """دریافت پیام همگانی و نمایش درخواست تایید."""
    await state.update_data(bc_chat=message.chat.id, bc_msg=message.message_id)
    total = await db.count_users()
    await message.answer(
        "👁 <b>پیش‌نمایش پیام همگانی</b>\n\n"
        "پیامی که فرستادی بالا دیده می‌شه.\n"
        f"این پیام برای <b>{total}</b> کاربر ارسال می‌شه.\n\n"
        "آیا از ارسال مطمئنی؟",
        reply_markup=kb.broadcast_confirm_kb(),
    )


@router.callback_query(F.data == "a:bcast_cancel")
async def broadcast_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    """لغو ارسال همگانی."""
    await state.clear()
    await show(callback, "❌ ارسال همگانی لغو شد.", kb.admin_panel_kb())
    await callback.answer("لغو شد.")


@router.callback_query(F.data == "a:bcast_ok")
async def broadcast_send(callback: CallbackQuery, state: FSMContext) -> None:
    """ارسال پیام همگانی برای همه کاربران با مدیریت خطاها."""
    data = await state.get_data()
    chat_id = data.get("bc_chat")
    message_id = data.get("bc_msg")
    if not chat_id or not message_id:
        await callback.answer("پیامی برای ارسال پیدا نشد. دوباره تلاش کن.", show_alert=True)
        return

    await state.clear()
    await callback.answer("ارسال شروع شد.")

    users = await db.get_all_user_ids()
    total = len(users)
    success = 0
    failed = 0

    status_message = None
    try:
        status_message = await callback.bot.send_message(
            callback.from_user.id,
            f"⏳ در حال ارسال پیام همگانی به {total} کاربر...",
        )
    except Exception:
        logger.exception("ارسال پیام وضعیت ارسال همگانی ناموفق بود.")

    for index, user_id in enumerate(users, 1):
        try:
            await callback.bot.copy_message(
                chat_id=user_id,
                from_chat_id=int(chat_id),
                message_id=int(message_id),
            )
            success += 1
        except TelegramRetryAfter as error:
            # محدودیت سرعت تلگرام؛ کمی صبر می‌کنیم و یک بار دیگر تلاش می‌کنیم
            await asyncio.sleep(error.retry_after + 1)
            try:
                await callback.bot.copy_message(
                    chat_id=user_id,
                    from_chat_id=int(chat_id),
                    message_id=int(message_id),
                )
                success += 1
            except Exception:
                failed += 1
        except TelegramForbiddenError:
            failed += 1
            await db.mark_blocked(user_id, True)
        except Exception:
            failed += 1
            logger.exception("ارسال همگانی به کاربر %s ناموفق بود.", user_id)

        # به‌روزرسانی پیشرفت هر ۲۵ کاربر
        if status_message and index % 25 == 0:
            try:
                await status_message.edit_text(
                    f"⏳ در حال ارسال...\n\n"
                    f"✅ موفق: {success}\n"
                    f"❌ ناموفق: {failed}\n"
                    f"📊 {index} از {total}"
                )
            except Exception:
                pass

        await asyncio.sleep(0.05)

    report = (
        "📨 <b>گزارش ارسال همگانی</b>\n\n"
        f"👥 کل کاربران: <b>{total}</b>\n"
        f"✅ ارسال موفق: <b>{success}</b>\n"
        f"🚫 ناموفق / بلاک‌کرده: <b>{failed}</b>\n\n"
        "کاربرانی که ربات را بلاک کرده‌اند در خروجی کاربران با وضعیت بلاک مشخص می‌شوند."
    )
    try:
        await callback.bot.send_message(callback.from_user.id, report, reply_markup=kb.admin_panel_kb())
    except Exception:
        logger.exception("ارسال گزارش همگانی ناموفق بود.")

    await db.log_admin_action(
        callback.from_user.id,
        "ارسال همگانی",
        f"{success} از {total} موفق",
    )

    if status_message:
        try:
            await status_message.delete()
        except Exception:
            pass
