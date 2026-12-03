"""
هندلرهای فرم چندمرحله‌ای ثبت پروژه.

جریان کار: انتخاب خدمت → نام → شماره تماس → توضیحات → نام پیج/برند → بودجه → زمان → تایید
در همه مراحل دکمه انصراف و دستور /cancel در دسترس است.
"""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from data import get_service, promo_discount_percent
from database import db
from keyboards import inline as kb
from states.forms import OrderForm
from utils import autoclean
from utils.helpers import STATUS_LABELS, display_name, esc, format_order_card, notify_admins, show
from utils.validators import normalize_phone, validate_brand, validate_description, validate_name, validate_phone

router = Router(name="order")
logger = logging.getLogger(__name__)

# حداکثر پروژهٔ در جریان هر مشتری؛ سومی فقط بعد از تعیین تکلیف پروژه‌های قبلی
MAX_ACTIVE_ORDERS = 2


def _value(data: dict, key: str) -> str:
    """خواندن امن یک مقدار از داده‌های فرم؛ مقدار خالی به خط تیره تبدیل می‌شود."""
    value = str(data.get(key) or "").strip()
    return value or "—"


async def _active_limit_message(user_id: int) -> str | None:
    """اگر مشتری دو پروژهٔ در جریان داشته باشد، متن هشدار برمی‌گردد."""
    if await db.count_user_active_orders(user_id) < MAX_ACTIVE_ORDERS:
        return None
    orders = [
        order for order in await db.get_user_orders(user_id, 20)
        if order["status"] in ("pending", "reviewing")
    ]
    lines = [f"• <code>{esc(order['code'])}</code> — {STATUS_LABELS.get(order['status'], '')}" for order in orders]
    return (
        "⛔ <b>دو پروژهٔ فعال داری</b>\n\n"
        "هر مشتری همزمان می‌تونه دو پروژه در جریان داشته باشه؛ وضعیت پروژه‌هات:\n"
        + "\n".join(lines)
        + "\n\nبعد از این‌که پروژه‌های فعلی قبول بشن، می‌تونی پروژهٔ بعدی رو ثبت کنی.\n"
        "اگر عجله داری، از دکمهٔ «پشتیبانی» مستقیم پیام بده."
    )


async def _send_pinned(callback: CallbackQuery, text: str) -> None:
    """ارسال یک‌بارهٔ پیام مهم (کارت کد رهگیری) بدون حذف یا ویرایش پیام‌های قبلی."""
    sent = await callback.bot.send_message(
        callback.from_user.id,
        text,
        reply_markup=kb.order_card_kb(),
    )
    autoclean.promote(sent.chat.id, sent.message_id)


async def _build_summary(data: dict) -> str:
    """ساخت خلاصهٔ واقعی پروژه از همان داده‌هایی که در دیتابیس ثبت می‌شود."""
    discount = promo_discount_percent()
    lines = [
        "🧾 <b>خلاصه پروژه</b>",
        "",
        f"🧩 خدمت: {esc(_value(data, 'service_title'))}",
        f"👤 نام: {esc(_value(data, 'name'))}",
        f"🏷 نام پیج / برند: {esc(_value(data, 'brand'))}",
        f"📞 شماره تماس: <code>{esc(_value(data, 'phone'))}</code>",
        f"💰 بودجه: {esc(_value(data, 'budget'))}",
        f"⏳ زمان مورد نیاز: {esc(_value(data, 'deadline'))}",
    ]
    if discount:
        lines.append(f"🎁 تخفیف فعال: {discount}٪")
    lines.extend(
        [
            "",
            "📝 <b>توضیحات مشتری برای پشتیبانی:</b>",
            esc(_value(data, "description")),
            "",
            "با تایید، همین اطلاعات ثبت می‌شه و شماره پیگیری می‌گیری.",
        ]
    )
    return "\n".join(lines)


# ------------------------------------------------------------------
# متن و دکمه‌های هر مرحله
# این توابع هم برای رفتن به مرحلهٔ بعد و هم برای برگشت به مرحلهٔ قبل استفاده می‌شوند.
# ------------------------------------------------------------------
def _prompt_service() -> tuple[str, object]:
    """مرحلهٔ ۱: انتخاب نوع خدمت."""
    return (
        "📝 <b>ثبت پروژه</b>\n\n"
        "مرحله ۱ از ۸ — <b>نوع خدمت</b>\n\n"
        "چه نوع خدمتی نیاز داری؟ یکی از گزینه‌های زیر رو انتخاب کن:",
        kb.order_services_kb(),
    )


def _prompt_name(service_title: str | None = None) -> tuple[str, object]:
    """مرحلهٔ ۲: نام و نام خانوادگی."""
    head = f"✅ خدمت انتخابی: <b>{esc(service_title)}</b>\n\n" if service_title else ""
    return (
        head
        + "مرحله ۲ از ۸ — <b>نام و نام خانوادگی</b>\n\n"
        "لطفاً نام خودت رو بنویس:",
        kb.step_kb(),
    )


def _prompt_phone() -> tuple[str, object]:
    """مرحلهٔ ۳: شمارهٔ موبایل."""
    return (
        "مرحله ۳ از ۸ — <b>شماره موبایل</b>\n\n"
        "شماره موبایلت رو با رقم عادی بفرست تا برای هماهنگی پروژه باهات تماس بگیریم.\n"
        "شماره باید با <code>09</code> شروع بشه.\n"
        "مثال: <code>09121234567</code>",
        kb.step_kb(),
    )


def _prompt_phone_confirm(phone: str) -> tuple[str, object]:
    """مرحلهٔ ۴: تایید شمارهٔ واردشده."""
    return (
        "مرحله ۴ از ۸ — <b>تایید شماره</b>\n\n"
        f"شماره‌ای که فرستادی: <code>{esc(phone)}</code>\n\n"
        "این شماره درسته؟ اگر اشتباهه اصلاحش کن.",
        kb.phone_confirm_kb(),
    )


def _description_points(category_id: str | None) -> list[str]:
    """راهنمای نوشتن توضیحات، متناسب با خدمت انتخابی (سایت یا ربات)."""
    if category_id == "bot":
        return [
            "ربات برای چه کاری می‌خوای (فروش، پشتیبانی، ثبت سفارش، اطلاع‌رسانی و…)",
            "منو و امکاناتی که لازم داری رو بنویس",
            "تعداد محصول یا دسته‌هایی که داخل ربات مدیریت می‌شن",
            "نکته یا سوال خاصی که داری",
        ]
    return [
        "سایت نمونه و کاربردهایی که می‌خوای",
        "امکانات و صفحاتی که لازم داری",
        "تعداد محصول و تعداد دسته محصول رو بنویس",
        "نکته یا سوال خاصی که داری",
    ]


def _prompt_description(category_id: str | None = None) -> tuple[str, object]:
    """مرحلهٔ ۵: توضیحات پروژه؛ راهنما مطابق خدمت انتخاب‌شده."""
    points = "\n".join(f"• {point}" for point in _description_points(category_id))
    kind = "ربات" if category_id == "bot" else "پروژه"
    return (
        "مرحله ۵ از ۸ — <b>توضیحات پروژه برای پشتیبانی</b>\n\n"
        f"توضیحات {kind} باید <b>حداقل ۳ خط</b> باشد؛ هر خط یک موضوع:\n\n"
        f"{points}\n\n"
        "لطفاً توضیحات را بنویس.",
        kb.step_kb(),
    )


def _prompt_brand() -> tuple[str, object]:
    """مرحلهٔ ۶: نام پیج یا برند."""
    return (
        "مرحله ۶ از ۸ — <b>نام پیج یا نام برند</b>\n\n"
        "اسم پیج یا اسم برندت رو بنویس.",
        kb.step_kb(),
    )


def _prompt_budget(options: list[str]) -> tuple[str, object]:
    """مرحلهٔ ۷: بودجهٔ تقریبی."""
    return (
        "مرحله ۷ از ۸ — <b>بودجه تقریبی</b>\n\n"
        "بودجه‌ای که در نظر داری چقدره؟\n"
        "اگر مطمئن نیستی، گزینه «نمی‌دانم» رو انتخاب کن تا مشاوره بگیری.",
        kb.budget_kb(options),
    )


def _prompt_deadline(category_id: str | None, options: list[str]) -> tuple[str, object]:
    """مرحلهٔ ۸: زمان مورد نیاز."""
    return (
        "مرحله ۸ از ۸ — <b>زمان مورد نیاز</b>\n\n"
        "تا چه زمانی باید پروژه آماده بشه؟",
        kb.deadline_kb(category_id, options),
    )


async def _reply(message: Message, prompt: tuple) -> None:
    """ارسال متن و دکمه‌های یک مرحله در پاسخ به پیام متنی مشتری."""
    text, markup = prompt
    await message.answer(text, reply_markup=markup)


@router.callback_query(F.data == "order_start")
async def order_start(callback: CallbackQuery, state: FSMContext) -> None:
    """شروع فرم پروژه از صفحه شروع."""
    await state.clear()
    limit_message = await _active_limit_message(callback.from_user.id)
    if limit_message:
        await show(callback, limit_message, kb.main_menu_kb())
        await callback.answer()
        return
    await state.set_state(OrderForm.service)
    await show(callback, *_prompt_service())
    await callback.answer()


@router.callback_query(F.data.startswith("order_service:"))
async def choose_service(callback: CallbackQuery, state: FSMContext) -> None:
    """انتخاب خدمت (هم از صفحه خدمات و هم از ابتدای فرم پروژه)."""
    service = get_service(callback.data.split(":", 1)[1])
    if not service:
        await callback.answer("این خدمت پیدا نشد.", show_alert=True)
        return

    await state.clear()
    limit_message = await _active_limit_message(callback.from_user.id)
    if limit_message:
        await show(callback, limit_message, kb.main_menu_kb())
        await callback.answer()
        return

    category_id = str(service.get("category_id") or "")
    await state.update_data(
        service_id=service["id"],
        service_title=service["title"],
        category_id=category_id,
        budget_options=kb.budget_options(category_id),
        deadline_options=kb.deadline_options(category_id),
    )
    await state.set_state(OrderForm.name)

    await show(callback, *_prompt_name(service["title"]))
    await callback.answer()


@router.message(OrderForm.name)
async def step_name(message: Message, state: FSMContext) -> None:
    """دریافت نام مشتری."""
    name = (message.text or "").strip()
    ok, error = validate_name(name)
    if not ok:
        await message.answer(f"⚠️ {error}", reply_markup=kb.step_kb())
        return

    await state.update_data(name=name)
    await state.set_state(OrderForm.phone)
    await _reply(message, _prompt_phone())


@router.message(OrderForm.phone)
async def step_phone(message: Message, state: FSMContext) -> None:
    """دریافت و اعتبارسنجی شماره موبایل، سپس گرفتن تایید از کاربر."""
    phone = normalize_phone((message.text or "").strip())
    ok, error = validate_phone(phone)
    if not ok:
        await message.answer(f"⚠️ {error}", reply_markup=kb.step_kb())
        return

    await state.update_data(phone=phone)
    await state.set_state(OrderForm.phone_confirm)
    await _reply(message, _prompt_phone_confirm(phone))


@router.callback_query(F.data == "phone_ok", OrderForm.phone_confirm)
async def confirm_phone(callback: CallbackQuery, state: FSMContext) -> None:
    """تایید شماره و رفتن به مرحلهٔ توضیحات."""
    data = await state.get_data()
    if not data.get("phone"):
        await state.set_state(OrderForm.phone)
        await show(callback, "لطفاً شماره موبایلت رو دوباره بفرست.", kb.step_kb())
        await callback.answer()
        return

    await state.set_state(OrderForm.description)
    await show(callback, *_prompt_description(data.get("category_id")))
    await callback.answer("شماره تایید شد.")


@router.callback_query(F.data == "phone_edit", OrderForm.phone_confirm)
async def edit_phone(callback: CallbackQuery, state: FSMContext) -> None:
    """اصلاح شماره؛ برگشت به مرحلهٔ دریافت شماره."""
    await state.update_data(phone="")
    await state.set_state(OrderForm.phone)
    await show(
        callback,
        "✏️ شماره جدیدت رو با رقم عادی و شروع با <code>09</code> بفرست:",
        kb.step_kb(),
    )
    await callback.answer()


@router.message(OrderForm.description)
async def step_description(message: Message, state: FSMContext) -> None:
    """دریافت توضیحات پروژه."""
    description = (message.text or "").strip()
    stored = await state.get_data()
    ok, error = validate_description(description, stored.get("category_id"))
    if not ok:
        await message.answer(f"⚠️ {error}", reply_markup=kb.step_kb())
        return

    await state.update_data(description=description)
    await state.set_state(OrderForm.brand)
    await _reply(message, _prompt_brand())


@router.message(OrderForm.brand)
async def step_brand(message: Message, state: FSMContext) -> None:
    """دریافت نام پیج یا برند و رفتن به مرحلهٔ بودجه."""
    brand = (message.text or "").strip()
    ok, error = validate_brand(brand)
    if not ok:
        await message.answer(f"⚠️ {error}", reply_markup=kb.step_kb())
        return

    await state.update_data(brand=brand)
    await state.set_state(OrderForm.budget)
    stored = await state.get_data()
    options = stored.get("budget_options") or kb.budget_options(stored.get("category_id"))
    await _reply(message, _prompt_budget(options))


@router.callback_query(F.data.startswith("budget:"), OrderForm.budget)
async def step_budget(callback: CallbackQuery, state: FSMContext) -> None:
    """انتخاب بودجه تقریبی."""
    try:
        index = int(callback.data.split(":", 1)[1])
    except (IndexError, ValueError):
        await callback.answer("گزینه نامعتبر است.", show_alert=True)
        return

    data = await state.get_data()
    options = data.get("budget_options") or kb.budget_options(data.get("category_id"))
    if index < 0 or index >= len(options):
        await callback.answer("گزینه نامعتبر است.", show_alert=True)
        return

    await state.update_data(budget=options[index])
    await state.set_state(OrderForm.deadline)
    deadline_options = data.get("deadline_options") or kb.deadline_options(
        data.get("category_id")
    )
    await show(callback, *_prompt_deadline(data.get("category_id"), deadline_options))
    await callback.answer()


@router.callback_query(F.data.startswith("deadline:"), OrderForm.deadline)
async def step_deadline(callback: CallbackQuery, state: FSMContext) -> None:
    """انتخاب زمان تحویل و نمایش خلاصه پروژه."""
    try:
        index = int(callback.data.split(":", 1)[1])
    except (IndexError, ValueError):
        await callback.answer("گزینه نامعتبر است.", show_alert=True)
        return

    data = await state.get_data()
    options = data.get("deadline_options") or kb.deadline_options(data.get("category_id"))
    if index < 0 or index >= len(options):
        await callback.answer("گزینه نامعتبر است.", show_alert=True)
        return

    await state.update_data(deadline=options[index])
    data = await state.get_data()
    await state.set_state(OrderForm.confirm)

    await show(callback, await _build_summary(data), kb.order_confirm_kb())
    await callback.answer()


@router.callback_query(F.data == "order_confirm", OrderForm.confirm)
async def confirm_order(callback: CallbackQuery, state: FSMContext) -> None:
    """ثبت نهایی پروژه، ارسال پیام به مدیر و ارسال شماره پیگیری به مشتری."""
    data = await state.get_data()
    required = ["service_title", "name", "phone", "description", "brand", "budget", "deadline"]
    if any(not data.get(key) for key in required):
        await state.clear()
        await callback.answer("اطلاعات پروژه کامل نیست. لطفاً از اول شروع کن.", show_alert=True)
        await show(
            callback,
            "⚠️ اطلاعات پروژه ناقص بود. لطفاً دوباره ثبت کن.\n\n"
            "برای شروع دوباره دستور /start را بفرست.",
        )
        return

    user = callback.from_user
    limit_message = await _active_limit_message(user.id)
    if limit_message:
        await state.clear()
        await show(callback, limit_message, kb.main_menu_kb())
        await callback.answer()
        return

    await callback.answer("در حال ثبت پروژه... ⏳")
    discount = promo_discount_percent()

    try:
        code, order_id = await db.create_order(
            user_id=user.id,
            service=str(data["service_title"]),
            name=str(data["name"]),
            contact=str(data["phone"]),
            phone=str(data["phone"]),
            description=str(data["description"]),
            budget=str(data["budget"]),
            deadline=str(data["deadline"]),
            discount_percent=discount,
            brand=str(data["brand"]),
        )
    except Exception:
        logger.exception("خطا در ثبت پروژه کاربر %s", user.id)
        await state.clear()
        await show(
            callback,
            "⚠️ متأسفانه در ثبت پروژه مشکلی پیش اومد.\n"
            "لطفاً چند لحظه بعد دوباره تلاش کن یا از دکمهٔ «پشتیبانی» پیام بده.\n\n"
            "برای شروع دوباره دستور /start را بفرست.",
        )
        return

    order = await db.get_order(order_id)
    await state.clear()

    # پیام تشکر و شماره پیگیری برای مشتری
    discount_line = f"🎁 تخفیف فعال: {discount}٪\n" if discount else ""
    customer_text = (
        "✅ <b>پروژه شما با موفقیت ثبت شد!</b>\n\n"
        f"🔖 شماره پیگیری: <code>{esc(code)}</code>\n"
        f"🧩 خدمت: {esc(data['service_title'])}\n"
        f"🏷 پیج / برند: {esc(data['brand'])}\n"
        f"📞 شماره تماس: <code>{esc(data['phone'])}</code>\n"
        f"{discount_line}\n"
        "پروژه شما برای بررسی ارسال شد. در اولین فرصت با شماره تماسی که وارد کردی با شما هماهنگ می‌کنیم.\n\n"
        "این پیام رو نگه دار؛ کد رهگیری‌ات همیشه داخل «📦 پروژه‌های ثبت شده» هم در دسترسه. 🙏"
    )
    await _send_pinned(callback, customer_text)
    try:
        await db.log_message(user.id, "out", "text", f"پروژه {code} با موفقیت ثبت شد.")
    except Exception:
        logger.exception("خطا در ثبت پیام خروجی پروژه")

    if order:
        admin_text = (
            "🔔 <b>پروژه جدید ثبت شد</b>\n\n"
            f"{format_order_card(order)}\n\n"
            f"👤 تلگرام مشتری: {esc(display_name(user.full_name, user.username, user.id))}"
        )
        await notify_admins(callback.bot, admin_text, kb.order_actions_kb(order))
    else:
        logger.warning("پروژه %s پس از ثبت در دیتابیس پیدا نشد.", code)


# ------------------------------------------------------------------
# راهنما وقتی کاربر در مراحل دکمه‌ای، متن می‌فرستد
# ------------------------------------------------------------------
@router.message(OrderForm.service)
async def remind_service(message: Message) -> None:
    """یادآوری انتخاب خدمت از دکمه‌ها."""
    await message.answer(
        "لطفاً نوع خدمت رو از دکمه‌های بالا انتخاب کن. 👆\n"
        "اگر منصرف شدی، روی «❌ انصراف» بزن.",
        reply_markup=kb.order_services_kb(),
    )


@router.message(OrderForm.budget)
async def remind_budget(message: Message, state: FSMContext) -> None:
    """یادآوری انتخاب بودجه از دکمه‌ها."""
    data = await state.get_data()
    options = data.get("budget_options") or kb.budget_options(data.get("category_id"))
    await message.answer(
        "لطفاً بودجه تقریبی رو از دکمه‌های بالا انتخاب کن. 👆",
        reply_markup=kb.budget_kb(options),
    )


@router.message(OrderForm.phone_confirm)
async def remind_phone_confirm(message: Message) -> None:
    """یادآوری تایید یا اصلاح شماره با دکمه‌ها."""
    await message.answer(
        "برای ادامه، شماره‌ات رو با یکی از دکمه‌های بالا تایید کن یا اصلاحش کن. 👆",
        reply_markup=kb.phone_confirm_kb(),
    )


@router.message(OrderForm.deadline)
async def remind_deadline(message: Message, state: FSMContext) -> None:
    """یادآوری انتخاب زمان تحویل از دکمه‌ها."""
    data = await state.get_data()
    options = data.get("deadline_options") or kb.deadline_options(data.get("category_id"))
    await message.answer(
        "لطفاً زمان مورد نیاز رو از دکمه‌های بالا انتخاب کن. 👆",
        reply_markup=kb.deadline_kb(data.get("category_id"), options),
    )


@router.message(OrderForm.confirm)
async def remind_confirm(message: Message) -> None:
    """یادآوری تایید نهایی پروژه."""
    await message.answer(
        "برای ثبت نهایی پروژه، روی «✅ تایید و ارسال» بزن یا با «❌ لغو پروژه» منصرف شو.",
        reply_markup=kb.order_confirm_kb(),
    )


@router.callback_query(F.data == "order_back")
async def step_back(callback: CallbackQuery, state: FSMContext) -> None:
    """برگشت به مرحلهٔ قبلِ فرم؛ اطلاعاتی که تا حالا وارد شده حفظ می‌شود."""
    current = await state.get_state()
    data = await state.get_data()

    if current == OrderForm.name.state:
        await state.set_state(OrderForm.service)
        await show(callback, *_prompt_service())
    elif current == OrderForm.phone.state:
        await state.set_state(OrderForm.name)
        await show(callback, *_prompt_name())
    elif current == OrderForm.phone_confirm.state:
        await state.update_data(phone="")
        await state.set_state(OrderForm.phone)
        await show(callback, *_prompt_phone())
    elif current == OrderForm.description.state:
        phone = str(data.get("phone") or "")
        if not phone:
            await state.set_state(OrderForm.phone)
            await show(callback, *_prompt_phone())
        else:
            await state.set_state(OrderForm.phone_confirm)
            await show(callback, *_prompt_phone_confirm(phone))
    elif current == OrderForm.brand.state:
        await state.set_state(OrderForm.description)
        await show(callback, *_prompt_description(data.get("category_id")))
    elif current == OrderForm.budget.state:
        await state.set_state(OrderForm.brand)
        await show(callback, *_prompt_brand())
    elif current == OrderForm.deadline.state:
        options = data.get("budget_options") or kb.budget_options(data.get("category_id"))
        await state.set_state(OrderForm.budget)
        await show(callback, *_prompt_budget(options))
    elif current == OrderForm.confirm.state:
        options = data.get("deadline_options") or kb.deadline_options(
            data.get("category_id")
        )
        await state.set_state(OrderForm.deadline)
        await show(callback, *_prompt_deadline(data.get("category_id"), options))
    else:
        await state.clear()
        await show(callback, "از منوی زیر ادامه بده 👇", kb.main_menu_kb())
        await callback.answer("برگشتیم به منوی اصلی.")
        return

    await callback.answer("برگشتیم به مرحلهٔ قبل.")


@router.callback_query(F.data == "order_cancel")
async def cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
    """لغو پروژه در هر مرحله‌ای."""
    await state.clear()
    await show(
        callback,
        "❌ پروژه لغو شد.\n\nاز منوی زیر ادامه بده 👇",
        kb.main_menu_kb(),
    )
    await callback.answer("پروژه لغو شد.")
