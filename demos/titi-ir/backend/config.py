"""Store settings, read from the environment with sensible defaults."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SITE_DIR = BASE_DIR.parent
CATALOG_FILE = BASE_DIR / "data" / "catalog.json"

DB_PATH = Path(os.environ.get("SHOP_DB_PATH") or BASE_DIR / "data" / "shop.db")

HOST = os.environ.get("SHOP_HOST", "127.0.0.1")
PORT = int(os.environ.get("SHOP_PORT", "8000"))
DEBUG = os.environ.get("SHOP_DEBUG") == "1"

FREE_SHIPPING = 5_000_000
SHIPPING_COST = 89_000

MAX_QTY = 10
DEFAULT_PER_PAGE = 24
MAX_PER_PAGE = 200

GENDERS = ("women", "men", "kids")
SORTS = ("featured", "cheap", "expensive", "rating", "new", "off")
