"""Validation of the checkout payload."""

import re

PHONE_RE = re.compile(r"^09\d{9}$")
POSTAL_RE = re.compile(r"^\d{10}$")


class ValidationError(ValueError):
    pass


def parse_customer(payload):
    customer = payload.get("customer") or {}
    name = str(customer.get("name") or "").strip()
    phone = str(customer.get("phone") or "").strip()
    city = str(customer.get("city") or "").strip()
    address = str(customer.get("address") or "").strip()
    postal = str(customer.get("postal") or "").strip()

    if len(name) < 3:
        raise ValidationError("نام و نام خانوادگی را کامل بنویس.")
    if not PHONE_RE.match(phone):
        raise ValidationError("شمارهٔ موبایل باید ۱۱ رقم و با ۰۹ شروع شود.")
    if len(city) < 2:
        raise ValidationError("نام شهر را بنویس.")
    if len(address) < 10:
        raise ValidationError("نشانی را کامل‌تر بنویس (حداقل ۱۰ کاراکتر).")
    if postal and not POSTAL_RE.match(postal):
        raise ValidationError("کد پستی باید ۱۰ رقم باشد.")

    return {
        "name": name,
        "phone": phone,
        "city": city,
        "address": address,
        "postal": postal,
    }


def parse_items(payload, max_quantity):
    raw_items = payload.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise ValidationError("سبد خرید خالی است.")

    merged = {}
    for entry in raw_items:
        if not isinstance(entry, dict):
            raise ValidationError("یکی از اقلام سبد خرید معتبر نیست.")

        product_id = str(entry.get("id") or "").strip()
        if not product_id:
            raise ValidationError("یکی از اقلام سبد خرید معتبر نیست.")

        try:
            quantity = int(entry.get("qty", 1))
        except (TypeError, ValueError):
            raise ValidationError("تعداد محصول باید عدد باشد.") from None

        if quantity < 1:
            raise ValidationError("تعداد محصول باید حداقل ۱ باشد.")

        merged[product_id] = merged.get(product_id, 0) + quantity
        if merged[product_id] > max_quantity:
            raise ValidationError(f"حداکثر تعداد هر محصول {max_quantity} عدد است.")

    return merged


def parse_note(payload):
    return str(payload.get("note") or "").strip()[:500]
