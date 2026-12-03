# Cheshmak — eyewear store

Static storefront with a Flask + SQLite backend for the catalog and orders.

## Run

```bash
pip install -r backend/requirements.txt
python backend/app.py
```

The site and the JSON API are served from the same process at http://127.0.0.1:8000.
Use `SHOP_PORT`, `SHOP_HOST` and `SHOP_DB_PATH` to override the defaults.

## Tests

```bash
python -m unittest discover -s backend/tests -t backend
```

## Layout

```
index.html, shop.html, product.html   pages
css/                                  styles
js/                                   front-end scripts
backend/app.py                        app factory and static files
backend/api/                          catalog and order endpoints
backend/database.py, schema.sql       SQLite schema and access
backend/services/                     validation, pricing, tracking codes
backend/tests/                        API tests
```

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | service status |
| GET | `/api/categories` | categories |
| GET | `/api/products` | catalog with filters and pagination |
| GET | `/api/products/<id>` | product with related items |
| GET | `/api/settings` | shipping settings |
| POST | `/api/orders` | create an order |
| GET | `/api/orders/<code>` | track an order |

Prices, shipping and totals are always calculated on the server.

---

Design and development: Codelaine — [Instagram](https://instagram.com/codelaine_dev) ·
[Telegram](https://t.me/TiTi_02460_bot)
