"""API tests for the store backend (run with: python -m unittest discover -s backend/tests -t backend)."""

import json
import tempfile
import unittest
from pathlib import Path

import config

TMP = tempfile.TemporaryDirectory()
config.DB_PATH = Path(TMP.name) / "test-shop.db"

from app import create_app  # noqa: E402  (needs the test database path first)


class CatalogApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

    def test_health_reports_seeded_catalog(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["products"], 55)

    def test_categories_are_returned(self):
        payload = self.client.get("/api/categories").get_json()
        self.assertEqual(len(payload["categories"]), 11)
        self.assertIn("tint", payload["categories"][0])

    def test_products_filter_by_gender(self):
        payload = self.client.get("/api/products?gender=women&per_page=60").get_json()
        self.assertTrue(payload["products"])
        self.assertTrue(all(item["gender"] == "women" for item in payload["products"]))

    def test_products_paginate(self):
        payload = self.client.get("/api/products?per_page=10").get_json()
        self.assertEqual(len(payload["products"]), 10)
        self.assertEqual(payload["meta"]["total"], 55)
        self.assertEqual(payload["meta"]["pages"], 6)

    def test_product_detail_and_related(self):
        payload = self.client.get("/api/products/p36").get_json()
        self.assertEqual(payload["product"]["id"], "p36")
        self.assertTrue(payload["related"])

    def test_unknown_product_is_404(self):
        self.assertEqual(self.client.get("/api/products/nope").status_code, 404)

    def test_settings(self):
        payload = self.client.get("/api/settings").get_json()
        self.assertEqual(payload["freeShipping"], 5_000_000)


class OrderApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

    def order_body(self, **overrides):
        body = {
            "customer": {
                "name": "نیلوفر احمدی",
                "phone": "09121234567",
                "city": "تهران",
                "address": "خیابان ولیعصر، پلاک ۱۲، واحد ۳",
                "postal": "1234567890",
            },
            "items": [{"id": "p03", "qty": 1}],
            "note": "بسته‌بندی هدیه",
        }
        body.update(overrides)
        return body

    def post(self, body):
        return self.client.post("/api/orders", json=body)

    def test_create_and_track_order(self):
        response = self.post(self.order_body())
        self.assertEqual(response.status_code, 201)

        order = response.get_json()["order"]
        self.assertTrue(order["code"].startswith("CH-"))
        self.assertEqual(order["subtotal"], 1_190_000)
        self.assertEqual(order["shipping"], 89_000)
        self.assertEqual(order["total"], 1_279_000)

        tracked = self.client.get(f"/api/orders/{order['code']}").get_json()["order"]
        self.assertEqual(tracked["customer"]["name"], "نیلوفر احمدی")
        self.assertEqual(tracked["items"][0]["id"], "p03")

    def test_tracking_is_case_insensitive(self):
        code = self.post(self.order_body()).get_json()["order"]["code"]
        response = self.client.get(f"/api/orders/{code.lower()}")
        self.assertEqual(response.status_code, 200)

    def test_free_shipping_above_threshold(self):
        order = self.post(self.order_body(items=[{"id": "p36", "qty": 2}])).get_json()["order"]
        self.assertEqual(order["shipping"], 0)
        self.assertGreaterEqual(order["subtotal"], 5_000_000)

    def test_duplicate_lines_are_merged(self):
        body = self.order_body(items=[{"id": "p03", "qty": 1}, {"id": "p03", "qty": 2}])
        order = self.post(body).get_json()["order"]
        self.assertEqual(order["items"][0]["qty"], 3)

    def test_invalid_phone_is_rejected(self):
        body = self.order_body()
        body["customer"]["phone"] = "12345"
        response = self.post(body)
        self.assertEqual(response.status_code, 400)
        self.assertIn("موبایل", response.get_json()["error"])

    def test_empty_cart_is_rejected(self):
        response = self.post(self.order_body(items=[]))
        self.assertEqual(response.status_code, 400)

    def test_unknown_product_is_rejected(self):
        response = self.post(self.order_body(items=[{"id": "p999", "qty": 1}]))
        self.assertEqual(response.status_code, 409)

    def test_quantity_limit(self):
        response = self.post(self.order_body(items=[{"id": "p03", "qty": 11}]))
        self.assertEqual(response.status_code, 400)

    def test_missing_order_is_404(self):
        self.assertEqual(self.client.get("/api/orders/CH-XXXXXX").status_code, 404)


class StaticSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = create_app().test_client()

    def test_index_is_served(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("چشمک", response.get_data(as_text=True))

    def test_stylesheet_is_served(self):
        self.assertEqual(self.client.get("/css/base.css").status_code, 200)

    def test_unknown_api_route_returns_json(self):
        response = self.client.get("/api/does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.get_json()["ok"])


if __name__ == "__main__":
    unittest.main()
