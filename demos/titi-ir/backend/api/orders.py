"""Order endpoints."""

from flask import Blueprint, jsonify, request

import config
import database
from services import codes, pricing, validation

bp = Blueprint("orders", __name__, url_prefix="/api")


def _order_items(conn, order_id):
    rows = conn.execute(
        """
        SELECT product_id, product_name, unit_price, quantity
        FROM order_items
        WHERE order_id = ?
        ORDER BY id
        """,
        (order_id,),
    ).fetchall()

    return [
        {
            "id": row["product_id"],
            "name": row["product_name"],
            "price": row["unit_price"],
            "qty": row["quantity"],
        }
        for row in rows
    ]


@bp.post("/orders")
def create_order():
    payload = request.get_json(silent=True) or {}

    try:
        customer = validation.parse_customer(payload)
        wanted = validation.parse_items(payload, config.MAX_QTY)
    except validation.ValidationError as error:
        return jsonify({"ok": False, "error": str(error)}), 400

    note = validation.parse_note(payload)
    placeholders = ",".join("?" for _ in wanted)

    try:
        with database.session() as conn:
            rows = conn.execute(
                f"SELECT * FROM products WHERE id IN ({placeholders})",
                list(wanted),
            ).fetchall()
            found = {row["id"]: row for row in rows}

            missing = [product_id for product_id in wanted if product_id not in found]
            if missing:
                return jsonify({"ok": False, "error": "بعضی محصولات دیگر موجود نیستند."}), 409

            lines = [
                {
                    "product_id": row["id"],
                    "name": row["name"],
                    "price": row["price"],
                    "old_price": row["old_price"],
                    "quantity": wanted[row["id"]],
                }
                for row in found.values()
            ]

            totals = pricing.calculate(lines)
            code = codes.generate(
                lambda candidate: conn.execute(
                    "SELECT 1 FROM orders WHERE code = ?", (candidate,)
                ).fetchone()
                is not None
            )

            cursor = conn.execute(
                """
                INSERT INTO orders (
                    code, customer_name, phone, city, address, postal_code, note,
                    items_count, subtotal, shipping, total
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    code,
                    customer["name"],
                    customer["phone"],
                    customer["city"],
                    customer["address"],
                    customer["postal"],
                    note,
                    sum(wanted.values()),
                    totals["subtotal"],
                    totals["shipping"],
                    totals["total"],
                ),
            )

            conn.executemany(
                """
                INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (cursor.lastrowid, line["product_id"], line["name"], line["price"], line["quantity"])
                    for line in lines
                ],
            )
    except Exception:
        return jsonify({"ok": False, "error": "ثبت سفارش انجام نشد؛ دوباره تلاش کن."}), 500

    return (
        jsonify(
            {
                "ok": True,
                "order": {
                    "code": code,
                    "subtotal": totals["subtotal"],
                    "discount": totals["discount"],
                    "shipping": totals["shipping"],
                    "total": totals["total"],
                    "items": [
                        {
                            "id": line["product_id"],
                            "name": line["name"],
                            "price": line["price"],
                            "qty": line["quantity"],
                        }
                        for line in lines
                    ],
                },
            }
        ),
        201,
    )


@bp.get("/orders/<code>")
def order_detail(code):
    with database.session() as conn:
        row = conn.execute("SELECT * FROM orders WHERE code = ?", (code.upper(),)).fetchone()
        if row is None:
            return jsonify({"ok": False, "error": "سفارشی با این کد پیدا نشد."}), 404

        items = _order_items(conn, row["id"])

    return jsonify(
        {
            "ok": True,
            "order": {
                "code": row["code"],
                "status": row["status"],
                "created_at": row["created_at"],
                "customer": {
                    "name": row["customer_name"],
                    "phone": row["phone"],
                    "city": row["city"],
                    "address": row["address"],
                },
                "items_count": row["items_count"],
                "subtotal": row["subtotal"],
                "shipping": row["shipping"],
                "total": row["total"],
                "items": items,
            },
        }
    )
