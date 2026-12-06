import os
import tempfile
import unittest

from app import create


class AppCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.app = create(os.path.join(self.tmp, "test.db"))
        self.app.config.update(TESTING=True)
        self.c = self.app.test_client()

class StoreTests(AppCase):
    def test_shop_renders_products(self):
        r = self.c.get("/shop")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Wireless earbuds", r.data)

    def test_add_to_cart_and_checkout(self):
        self.c.post("/cart/add/1", data={"qty": "2"})
        self.assertIn(b"90,000.00", self.c.get("/cart").data)
        r = self.c.post("/checkout", data={"customer": "Aline"})
        self.assertEqual(r.status_code, 302)
        order = self.c.get(r.headers["Location"])
        self.assertIn(b"Aline", order.data)
        self.assertIn(b"Order placed", order.data)

    def test_checkout_decrements_stock(self):
        self.c.post("/cart/add/1", data={"qty": "2"})
        self.c.post("/checkout", data={"customer": "Aline"})
        product = self.c.get("/shop").data
        self.assertIn(b"6 in stock", product)

    def test_cannot_add_more_than_stock(self):
        self.c.post("/cart/add/2", data={"qty": "5"})
        shop = self.c.get("/shop")
        self.assertIn(b"Only 1 left", shop.data)
        self.assertIn(b"Cart (0)", shop.data)

    def test_empty_cart_cannot_checkout(self):
        r = self.c.post("/checkout", data={"customer": "Aline"})
        self.assertEqual(r.status_code, 302)
        self.assertIn(b"cart is empty", self.c.get("/shop").data)
