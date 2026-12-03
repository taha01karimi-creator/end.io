"""SQLite access layer: connection handling, schema setup and catalog seeding."""

import json
import sqlite3
from contextlib import contextmanager

import config


def connect(path=None):
    conn = sqlite3.connect(str(path or config.DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def session(path=None):
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(path=None):
    path = path or config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    with session(path) as conn:
        conn.executescript((config.BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
        empty = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0
        if empty:
            seed_catalog(conn)


def seed_catalog(conn):
    catalog = json.loads(config.CATALOG_FILE.read_text(encoding="utf-8"))

    conn.executemany(
        """
        INSERT INTO categories (slug, name, subtitle, tint_start, tint_end)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (item["slug"], item["name"], item["sub"], item["tint"][0], item["tint"][1])
            for item in catalog["categories"]
        ],
    )

    conn.executemany(
        """
        INSERT INTO products (
            id, name, category_slug, gender, brand, price, old_price,
            rating, reviews, badge, color_start, color_end
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                item["id"],
                item["name"],
                item["cat"],
                item["gender"],
                item["brand"],
                int(item["price"]),
                int(item.get("oldPrice") or 0),
                float(item.get("rating") or 0),
                int(item.get("reviews") or 0),
                item.get("badge") or "",
                (item.get("colors") or ["#1b2235", "#38405c"])[0],
                (item.get("colors") or ["#1b2235", "#38405c"])[-1],
            )
            for item in catalog["products"]
        ],
    )


def product_from_row(row):
    return {
        "id": row["id"],
        "name": row["name"],
        "cat": row["category_slug"],
        "gender": row["gender"],
        "brand": row["brand"],
        "price": row["price"],
        "oldPrice": row["old_price"],
        "rating": row["rating"],
        "reviews": row["reviews"],
        "badge": row["badge"],
        "colors": [row["color_start"], row["color_end"]],
    }


def category_from_row(row):
    return {
        "slug": row["slug"],
        "name": row["name"],
        "sub": row["subtitle"],
        "tint": [row["tint_start"], row["tint_end"]],
    }
