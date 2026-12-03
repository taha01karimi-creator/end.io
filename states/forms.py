"""
حالت‌های FSM ربات.

هر فرم یا جریان گفتگو حالت‌های خودش را دارد تا پیام‌ها با هم قاطی نشوند.
"""

from aiogram.fsm.state import State, StatesGroup


class OrderForm(StatesGroup):
    """مراحل ثبت پروژه مشتری."""

    service = State()      # انتخاب نوع خدمت
    name = State()         # نام مشتری
    phone = State()        # شماره تماس مشتری
    phone_confirm = State()  # تایید شماره تماس
    description = State()  # توضیح پروژه
    brand = State()        # نام پیج یا برند
    budget = State()       # بودجه تقریبی
    deadline = State()     # زمان مورد نیاز
    confirm = State()      # نمایش خلاصه و تایید


class AdminStates(StatesGroup):
    """حالت‌های پنل مدیریت."""

    reply = State()         # پاسخ به یک مشتری
    search = State()        # جستجوی سفارش با شماره پیگیری
    user_search = State()   # جستجوی کاربر با آیدی عددی
    announcement = State()  # نوشتن اعلامیه بالای ربات
    broadcast = State()     # ارسال پیام همگانی
