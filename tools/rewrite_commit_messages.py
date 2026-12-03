"""Rewrite Persian commit subjects into natural, professional English.

Reads a commit message on stdin (git filter-branch --msg-filter) and prints the
replacement subject, or the original message when there is no mapping.
"""

import json
import sys

MESSAGES = {
    # titi.ir
    "رفع باگ‌های ظاهری و سفارش نمایشی و سبک‌سازی نمونه‌کار عینک": "Fix storefront bugs and demo checkout, trim unused assets",
    "بازنویسی بک‌اند فروشگاه با ساختار ماژولار و تست": "Rewrite the shop backend with a modular layout and tests",
    "جلوگیری از درخواست API روی هاست استاتیک": "Skip API calls when the storefront runs on static hosting",
    "خوانا کردن کدها و افزودن بک‌اند فروشگاه": "Clean up the frontend code and add the shop backend",
    "بروزرسانی مخزن": "Update the repository files",
    "آپلود نمونه‌کار فروشگاه عینک چشمک": "Add the Cheshmak eyewear store showcase",
    # titi-shop
    "پاک‌سازی فایل تنظیمات محلی از اشاره به مدارک خصوصی": "Keep private document references out of the local config example",
    "حذف شکلک‌ها از متن رابط کاربری و پنل مدیریت": "Remove emoji from the storefront and admin panel copy",
    "به‌روزرسانی آدرس‌ها پس از تغییر نام مخزن به titi-shop": "Update links after renaming the repository to titi-shop",
    "برگرداندن نام برند به کدلاین و نگه‌داشتن عکس‌های باکیفیت": "Revert the brand name to Codelaine and keep the higher-quality photos",
    "تغییر نام فروشگاه به TiTi2 و بالا بردن کیفیت عکس‌ها": "Rename the store to TiTi2 and raise photo quality",
    "انتشار پایدار فرانت‌اند از شاخه gh-pages": "Publish the frontend from the gh-pages branch",
    "به‌روزرسانی اکشن‌های انتشار Pages": "Update the Pages deploy workflow",
    "سریع‌تر کردن سایت و جداسازی فرانت‌اند از بک‌اند": "Speed up the site and split the frontend from the backend",
    "حذف نوار تبلیغاتی و مرتب‌سازی دارایی‌های فرانت‌اند": "Drop the promo bar and tidy the frontend assets",
    "هم‌راستا کردن README با نسخهٔ ویرایش‌شدهٔ مخزن": "Bring the README in line with the revised repository",
    "نمایش پیام نمونه‌کار داخل فرم سفارش و سخت‌تر کردن حریم خصوصی": "Show the demo notice in the order form and tighten privacy",
    "افزودن ۶ محصول زنانه و ورود با شمارهٔ موبایل": "Add six women's products and phone-number sign-in",
    "پیام نمونه‌کار قبل از فرم ثبت سفارش": "Warn that this is a demo before the order form",
    "جستجوی فارسی مقاوم و لینک همهٔ نتایج": "Make Persian search forgiving and link to every result",
    "صفحه‌های درباره، راهنما و ۴۰۴، متادیتای اشتراک‌گذاری و جدول سایز هوشمند": "Add About, Help and 404 pages, share metadata and a smart size table",
    "افزودن بخش زنانه و بچگانه با محصولات و صفحهٔ تماس": "Add women's and kids' sections with products and a contact page",
    "حذف عنوان برند پوشاک از تایتل و توضیحات صفحهٔ اصلی": "Take the clothing brand name out of the homepage title and description",
    "حذف هویت برند پوشاک از فوتر و زیرنویس لوگو": "Take the clothing brand identity out of the footer and logo caption",
    "ظاهر نمونه‌کار: گوشه‌های گردتر، تخفیف مشکی و انیمیشن ورود": "Showcase styling: rounder corners, black sale badge and entrance animation",
    "افزودن بک‌اند Flask و پنل مدیریت به نمونه‌کار": "Add a Flask backend and admin panel to the showcase",
    "رفع باگ‌های نمایشی نمونه‌کار فروشگاه": "Fix storefront display bugs in the demo",
    # poshak.1
    "رفع باگ‌های نمونه‌کار: عنوان صفحهٔ همهٔ استایل‌ها، بن‌بست نتیجهٔ خالی، سفارش نمایشی بدون درخواست بی‌فایده و ورود یک‌کلیکی پنل": "Fix demo bugs: all-styles page title, empty-results dead end, demo checkout without a wasted request, and one-click admin sign-in",
    "دسته‌بندی‌ها و پوسترها به صفحهٔ بخش خودشان می‌روند و محصول پوستر در همان بخش دیده می‌شود": "Categories and posters open their own section page, and the poster product shows up there",
    "داده‌های دموی قدیمی هنگام تغییر نام برندها حفظ می‌شود": "Keep existing demo data when brand names change",
    "تب‌های استایل روی همهٔ صفحه‌ها کار می‌کنند و برندها تغییر نام دادند": "Make style tabs work on every page and rename the brands",
    "بارگذاری فوری صفحه: حذف انتظار برای API و اضافه‌شدن اسکلت بارگذاری": "Load the page instantly: stop waiting on the API and add a loading skeleton",
    "نمایش لباس‌های زنانه روی مانکن به‌جای مدل انسانی": "Show women's clothing on mannequins instead of human models",
    "افزودن ۲۰ محصول و حذف دسته‌های کیف و ساعت از کاتالوگ دمو": "Add 20 products and drop the bag and watch categories from the demo catalog",
    "رفع نمایش‌نشدن محصولات و تصاویر در کاتالوگ دمو": "Fix missing products and images in the demo catalog",
    "حذف متن معرفی از README": "Remove the intro text from the README",
    "حذف نوار تبلیغاتی و تصویر بدون‌استفاده": "Remove the promo bar and an unused image",
    "اجرای نمایشی سفارش روی localhost نیز فعال شد": "Enable demo checkout on localhost too",
    "نمایش هشدار نمونه‌کار در مرحلهٔ پرداخت و میزبانی محلی فونت": "Show the demo warning at checkout and self-host the font",
    "افزودن ۸ محصول با عکس تازه و حذف تکرار عکس در صفحهٔ اصلی": "Add eight products with new photos and stop repeating an image on the homepage",
    "نمایش پیام نمونه‌کار پیش از ثبت سفارش": "Show a demo notice before the order is placed",
    "کاتالوگ با عکس اختصاصی، دسته‌بندی کیف و ساعت و جستجوی هوشمند": "Catalog with dedicated photos, bag and watch categories, and smart search",
    "صفحهٔ محصول، درباره و راهنما، صفحهٔ شروع نمونه‌کارها و بهبود سئو": "Add product, About and Help pages, a showcase landing page and SEO improvements",
    "افزودن بخش تماس با آیدی پشتیبانی تلگرام به منوی سایت": "Add a contact entry with the Telegram support handle to the site menu",
    "حذف شماره تلفن پشتیبانی از فوتر و افزودن لینک ربات": "Remove the support phone number from the footer and link the bot instead",
    "آماده‌سازی نسخهٔ نمایشی روی GitHub Pages": "Prepare a demo build for GitHub Pages",
    # TiTi
    "به‌روزرسانی نام و توضیح مخزن": "Update the repository name and description",
    "رفع باگ‌های فرانت‌اند و حذف اطلاعات تماس شخصی": "Fix frontend bugs and remove personal contact details",
}


def main() -> int:
    message = sys.stdin.buffer.read().decode("utf-8")
    subject = message.splitlines()[0].strip() if message.strip() else ""
    english = MESSAGES.get(subject)
    out = (english + "\n") if english else message
    sys.stdout.buffer.write(out.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
