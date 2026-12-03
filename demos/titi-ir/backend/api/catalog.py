"""Catalog endpoints: products, categories and checkout settings."""

import json

from flask import Blueprint, jsonify, request

import config
import database

bp = Blueprint("catalog", __name__, url_prefix="/api")

SORT_ORDER = {
    "featured": "reviews DESC, rating DESC",
    "cheap": "price ASC",
    "expensive": "price DESC",
    "rating": "rating DESC, reviews DESC",
    "new": "reviews DESC",
    "off": "old_price DESC",
}


def _int_arg(name, default, minimum, maximum):
    raw = request.args.get(name)
    if raw is None:
        return default

    try:
        value = int(raw)
    except ValueError:
        return default

    return max(minimum, min(value, maximum))


@bp.get("/health")
def health():
    with database.session() as conn:
        products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]

    return jsonify({"ok": True, "products": products, "orders": orders})


@bp.get("/categories")
def categories():
    with database.session() as conn:
        rows = conn.execute("SELECT * FROM categories ORDER BY rowid").fetchall()

    return jsonify({"ok": True, "categories": [database.category_from_row(row) for row in rows]})


@bp.get("/settings")
def settings():
    catalog = json.loads(config.CATALOG_FILE.read_text(encoding="utf-8"))
    free_shipping = int(catalog.get("shop", {}).get("freeShipping") or config.FREE_SHIPPING)

    return jsonify(
        {
            "ok": True,
            "freeShipping": free_shipping,
            "shippingCost": config.SHIPPING_COST,
            "maxQuantity": config.MAX_QTY,
        }
    )


@bp.get("/products")
def products():
    page = _int_arg("page", 1, 1, 10_000)
    per_page = _int_arg("per_page", config.DEFAULT_PER_PAGE, 1, config.MAX_PER_PAGE)

    gender = request.args.get("gender", "all")
    category = request.args.get("cat", "").strip()
    query = request.args.get("q", "").strip()
    brand = request.args.get("brand", "").strip()
    only_offers = request.args.get("offers") == "1"
    sort = request.args.get("sort", "featured")
    min_price = _int_arg("min_price", 0, 0, 100_000_000)
    max_price = _int_arg("max_price", 0, 0, 100_000_000)

    clauses = []
    params = []

    if gender in config.GENDERS:
        clauses.append("gender = ?")
        params.append(gender)
    if category:
        clauses.append("category_slug = ?")
        params.append(category)
    if brand:
        clauses.append("brand = ?")
        params.append(brand)
    if query:
        like = f"%{query}%"
        clauses.append("(name LIKE ? OR brand LIKE ?)")
        params.extend([like, like])
    if only_offers:
        clauses.append("old_price > price")
    if min_price:
        clauses.append("price >= ?")
        params.append(min_price)
    if max_price:
        clauses.append("price <= ?")
        params.append(max_price)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    order = SORT_ORDER.get(sort, SORT_ORDER["featured"])
    offset = (page - 1) * per_page

    with database.session() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM products {where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM products {where} ORDER BY {order} LIMIT ? OFFSET ?",
            [*params, per_page, offset],
        ).fetchall()

    pages = (total + per_page - 1) // per_page

    return jsonify(
        {
            "ok": True,
            "products": [database.product_from_row(row) for row in rows],
            "meta": {
                "total": total,
                "page": page,
                "per_page": per_page,
                "pages": pages,
            },
        }
    )


@bp.get("/products/<product_id>")
def product_detail(product_id):
    with database.session() as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if row is None:
            return jsonify({"ok": False, "error": "محصول پیدا نشد."}), 404

        related = conn.execute(
            """
            SELECT * FROM products
            WHERE category_slug = ? AND id != ?
            ORDER BY reviews DESC
            LIMIT 4
            """,
            (row["category_slug"], product_id),
        ).fetchall()

    return jsonify(
        {
            "ok": True,
            "product": database.product_from_row(row),
            "related": [database.product_from_row(item) for item in related],
        }
    )
