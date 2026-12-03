"""
هندلرهای صفحه شروع، نمونه‌کارها، خدمات و سوالات متداول.

ورود به ربات و شروع دوباره فقط با دستور /start انجام می‌شود.
"""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

import config
from data import (
    FAQ,
    PORTFOLIO,
    get_category,
    get_portfolio_item,
    get_service,
    promo_discount_percent,
)
from database import db
from keyboards import inline as kb
from utils.helpers import STATUS_LABELS, esc, format_order_detail, show

BRAND_NAME = config.BRAND_NAME

router = Router(name="start")
logger = logging.getLogger(__name__)


async def _announcement_block() -> str:
    """اعلامیهٔ مدیر برای بالای صفحهٔ شروع؛ اگر اعلامیه‌ای نباشد چیزی اضافه نمی‌شود."""
    announcement = (await db.get_setting("announcement") or "").strip()
    if not announcement:
        return ""
    return f"📢 <b>اعلامیه</b>\n{esc(announcement)}\n➖➖➖➖➖➖➖➖➖➖\n\n"


async def welcome_text(first_name: str) -> str:
    """متن کوتاه صفحه شروع همراه با اعلامیه بالای ربات."""
    announcement = await _announcement_block()
    body = (
        "💳 شرایط اقساط فراهم است بدون سود.\n\n"
        f"سلام <b>{esc(first_name)}</b> عزیز 👋\n\n"
        f"به استودیوی <b>{esc(BRAND_NAME)}</b> خوش اومدی.\n"
        "اینجا ربات و سایت رو با کد اختصاصی و با امنیت بدون دردسر می‌سازیم.\n\n"
        "یه گزینه رو انتخاب کن تا شروع کنیم 👇"
    )
    return announcement + body


async def _clear_legacy_keyboard(message: Message) -> None:
    """حذف کیبورد قدیمی پایین صفحه که از نسخه‌های قبلی ربات باقی مانده است."""
    try:
        temp = await message.answer("⏳", reply_markup=ReplyKeyboardRemove())
        await temp.delete()
    except Exception:
        logger.debug("حذف کیبورد قدیمی ممکن نبود.")


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    """دستور /start، پاک‌سازی کیبورد قدیمی و نمایش صفحه شروع."""
    await state.clear()
    user = message.from_user
    if user is None:
        return

    await db.add_or_update_user(user.id, user.full_name, user.username or "")
    await _clear_legacy_keyboard(message)
    await message.answer(await welcome_text(user.first_name), reply_markup=kb.main_menu_kb())


@router.message(StateFilter(None), F.text.contains("منوی اصلی") | F.text.contains("شروع مجدد"))
async def legacy_menu_button(message: Message, state: FSMContext) -> None:
    """اگر کاربر روی کیبورد قدیمی «منوی اصلی / شروع مجدد» زد، مثل /start عمل کن."""
    await state.clear()
    user = message.from_user
    if user is None:
        return
    await db.add_or_update_user(user.id, user.full_name, user.username or "")
    await _clear_legacy_keyboard(message)
    await message.answer(await welcome_text(user.first_name), reply_markup=kb.main_menu_kb())


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    """لغو عملیات جاری با دستور /cancel."""
    await state.clear()
    await message.answer(
        "✅ عملیات جاری لغو شد.\n\n"
        "برای شروع دوباره دستور /start را بفرست."
    )


@router.callback_query(F.data.in_(["start", "menu"]))
async def back_to_start(callback: CallbackQuery, state: FSMContext) -> None:
    """بازگشت به صفحه شروع از هر بخش ربات."""
    await state.clear()
    await show(
        callback,
        await welcome_text(callback.from_user.first_name),
        kb.main_menu_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "noop")
async def noop(callback: CallbackQuery) -> None:
    """دکمه‌های بدون عملیات."""
    await callback.answer()


# ------------------------------------------------------------------
# پروژه‌های ثبت شده (فقط پروژه‌های خود همین کاربر)
# ------------------------------------------------------------------
@router.callback_query(F.data == "my_orders")
async def my_orders(callback: CallbackQuery, state: FSMContext) -> None:
    """نمایش همهٔ پروژه‌های ثبت‌شدهٔ همین کاربر."""
    await state.clear()
    user_id = callback.from_user.id
    orders = await db.get_user_orders(user_id, 20)

    if not orders:
        await show(
            callback,
            "📦 <b>پروژه‌های ثبت شده</b>\n\n"
            "هنوز پروژه‌ای ثبت نکردی.\n"
            "از بخش «💼 خدمات» خدمت مورد نظرت رو انتخاب کن.",
            kb.main_menu_kb(),
        )
        await callback.answer()
        return

    lines = ["📦 <b>پروژه‌های ثبت شده</b>", ""]
    for order in orders:
        status = STATUS_LABELS.get(order["status"], str(order["status"]))
        lines.append(
            f"🔖 <code>{esc(order['code'])}</code>\n"
            f"🧩 {esc(order['service'])}\n"
            f"📌 {status} | 🗓 {esc(order['created_at'])}"
        )
    lines.append("")
    lines.append("برای دیدن جزئیات، روی هر پروژه بزن 👇")
    await show(callback, "\n\n".join(lines), kb.my_orders_kb(orders))
    await callback.answer()


@router.callback_query(F.data.startswith("mo:"))
async def my_order_detail(callback: CallbackQuery) -> None:
    """جزئیات یکی از پروژه‌های خود کاربر؛ پروژهٔ دیگران نمایش داده نمی‌شود."""
    code = callback.data.split(":", 1)[1].strip()
    order = await db.get_order_by_code(code)
    if not order or int(order["user_id"]) != callback.from_user.id:
        await callback.answer("این پروژه پیدا نشد.", show_alert=True)
        return

    await show(callback, format_order_detail(order), kb.order_card_kb())
    await callback.answer()


# ------------------------------------------------------------------
# نمونه‌کارها
# ------------------------------------------------------------------
CAPTION_LIMIT = 1000  # سقف امن کپشن تلگرام (۱۰۲۴ کاراکتر)


async def _send_portfolio_item(callback: CallbackQuery, item: dict) -> None:
    """نمایش جزئیات یک نمونه‌کار؛ پیام قبلی جایگزین می‌شود تا صفحه‌ها روی هم تلنبار نشوند."""
    tags = " | ".join(item.get("tags") or [])
    caption = f"🗂 <b>{esc(item['title'])}</b>\n\n{esc(item['description'])}\n"
    if tags:
        caption += f"\n🛠 تکنولوژی‌ها: {esc(tags)}"

    # لینک‌ها با برچسب کوتاه نمایش داده می‌شوند؛ آدرس خام طولانی، متن را شلوغ و آبی می‌کرد
    links = item.get("links") or {}
    link_labels: list[str] = []
    if links.get("site"):
        link_labels.append(f'🌐 <a href="{links["site"]}">مشاهده سایت</a>')
    if links.get("demo"):
        link_labels.append(f'🚀 <a href="{links["demo"]}">دموی زنده</a>')
    if links.get("telegram"):
        link_labels.append(f'🤖 <a href="{links["telegram"]}">شروع ربات در تلگرام</a>')
    if links.get("github"):
        link_labels.append(f'💻 <a href="{links["github"]}">سورس کد</a>')
    if link_labels:
        caption += "\n\n🔗 " + " · ".join(link_labels)

    markup = kb.portfolio_item_kb(item)
    photo = (item.get("photo") or "").strip()
    message = callback.message

    # فقط اگر عکس داریم و متن در سقف کپشن جا می‌شود، نسخهٔ عکسی می‌فرستیم
    if photo and message and len(caption) <= CAPTION_LIMIT:
        try:
            await message.answer_photo(photo=photo, caption=caption, reply_markup=markup)
            return
        except Exception:
            logger.warning("ارسال عکس نمونه‌کار %s ناموفق بود؛ نسخه متنی ارسال می‌شود.", item["id"])
            await message.answer(caption, reply_markup=markup)
            return

    await show(callback, caption, markup)


@router.callback_query(F.data == "portfolio")
async def portfolio_list(callback: CallbackQuery, state: FSMContext) -> None:
    """نمایش نمونه‌کار؛ اگر فقط یک پروژه باشد، مستقیم صفحهٔ همان پروژه باز می‌شود."""
    await state.clear()

    if not PORTFOLIO:
        text = (
            "🗂 <b>نمونه‌کارها</b>\n\n"
            "به‌زودی از گیت‌هاب اضافه می‌شن.\n"
            "تا اون موقع خدمات و شرایط همکاری رو ببین 👇"
        )
        await show(callback, text, kb.portfolio_list_kb())
        await callback.answer()
        return

    # بدون صفحهٔ واسطه: با یک نمونه‌کار، مستقیم جزئیات همان پروژه نمایش داده می‌شود
    if len(PORTFOLIO) == 1:
        await _send_portfolio_item(callback, PORTFOLIO[0])
        await callback.answer()
        return

    lines = [
        "🗂 <b>نمونه‌کارها</b>",
        "",
        "نمونه‌کارهای منتخب؛ برای دیدن جزئیات، روی عنوان هر پروژه بزنید.",
        "",
    ]
    for index, item in enumerate(PORTFOLIO, 1):
        lines.append(f"{index}. <b>{esc(item['title'])}</b>\n{esc(item['summary'])}")
    lines.extend(["", "برای دیدن جزئیات، روی عنوان هر پروژه بزن."])
    await show(callback, "\n".join(lines), kb.portfolio_list_kb())
    await callback.answer()


@router.callback_query(F.data.startswith("pf:"))
async def portfolio_detail(callback: CallbackQuery) -> None:
    """نمایش جزئیات یک نمونه‌کار انتخاب‌شده."""
    item = get_portfolio_item(callback.data.split(":", 1)[1])
    if not item:
        await callback.answer("این نمونه‌کار پیدا نشد.", show_alert=True)
        return

    await _send_portfolio_item(callback, item)
    await callback.answer()


# ------------------------------------------------------------------
# خدمات
# ------------------------------------------------------------------
@router.callback_query(F.data == "services")
async def services_menu(callback: CallbackQuery, state: FSMContext) -> None:
    """نمایش دسته‌بندی خدمات و شرایط همکاری."""
    await state.clear()
    lines = [
        "💼 <b>خدمات</b>",
        "",
        "ربات یا سایت رو از پایین انتخاب نمایید 👇",
        "",
        "💳 شرایط اقساط بدون سود فراهم است.",
    ]
    await show(callback, "\n".join(lines), kb.services_menu_kb())
    await callback.answer()


@router.callback_query(F.data.startswith("cat:"))
async def category_detail(callback: CallbackQuery) -> None:
    """نمایش خدمات یک دسته‌بندی."""
    category = get_category(callback.data.split(":", 1)[1])
    if not category:
        await callback.answer("این دسته‌بندی پیدا نشد.", show_alert=True)
        return

    lines = [f"{category['title']}", "", esc(category["description"]), ""]
    for index, item in enumerate(category["items"], 1):
        first_line = (item["description"] or "").split("\n")[0]
        lines.append(f"{index}. <b>{esc(item['title'])}</b>\n   {esc(first_line)}\n")
    lines.append("برای دیدن جزئیات کامل و ثبت پروژه، روی هر خدمت بزن 👇")
    await show(callback, "\n".join(lines), kb.category_services_kb(category))
    await callback.answer()


@router.callback_query(F.data.startswith("svc:"))
async def service_detail(callback: CallbackQuery) -> None:
    """نمایش جزئیات کامل یک خدمت و دکمه ثبت پروژه."""
    service = get_service(callback.data.split(":", 1)[1])
    if not service:
        await callback.answer("این خدمت پیدا نشد.", show_alert=True)
        return

    features = "\n".join(f"• {esc(feature)}" for feature in service.get("features", []))
    text = f"<b>{esc(service['title'])}</b>\n"
    text += f"\n{esc(service['description'])}\n"
    if features:
        text += f"\n✨ <b>امکانات:</b>\n{features}\n"
    discount = promo_discount_percent()
    if discount:
        text += f"\n🎁 <b>تخفیف فعال:</b> {discount}٪ روی همین خدمت اعمال می‌شود.\n"
    text += (
        "\n📋 برای برآورد دقیق، امکانات مورد نظر، زمان تحویل و بودجه‌ات رو همراه درخواست بفرست.\n"
        "اگر این خدمت مناسبته، همین حالا درخواستت رو ثبت کن 👇"
    )

    await show(callback, text, kb.service_detail_kb(service))
    await callback.answer()


# ------------------------------------------------------------------
# سوالات متداول
# ------------------------------------------------------------------
@router.callback_query(F.data == "faq")
async def faq_list(callback: CallbackQuery, state: FSMContext) -> None:
    """نمایش لیست سوالات متداول."""
    await state.clear()
    lines = ["❓ <b>سوالات متداول</b>", "", "جواب سوال‌های پرتکرار اینجاست. روی هر سوال بزن 👇", ""]
    for index, item in enumerate(FAQ, 1):
        lines.append(f"{index}. {esc(item['question'])}")
    await show(callback, "\n".join(lines), kb.faq_list_kb())
    await callback.answer()


@router.callback_query(F.data.startswith("faq:"))
async def faq_answer(callback: CallbackQuery) -> None:
    """نمایش پاسخ یک سوال متداول."""
    raw_index = callback.data.split(":", 1)[1]
    if not raw_index.isdigit():
        await callback.answer("سوال پیدا نشد.", show_alert=True)
        return
    index = int(raw_index)
    if index < 0 or index >= len(FAQ):
        await callback.answer("این سوال پیدا نشد.", show_alert=True)
        return

    item = FAQ[index]
    text = f"❓ <b>{esc(item['question'])}</b>\n\n{esc(item['answer'])}"
    await show(callback, text, kb.faq_item_kb())
    await callback.answer()
