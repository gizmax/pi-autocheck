import hashlib, os, unittest
import shop
from shop import cart, report, pricing
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class T(unittest.TestCase):
    def test_new_name(self):
        self.assertEqual(pricing.price_with_vat(100), 121.0)
        self.assertEqual(shop.price_with_vat(100, 0.12), 112.0)
    def test_old_name_gone(self):
        self.assertFalse(hasattr(pricing, "calc_price"))
        self.assertFalse(hasattr(shop, "calc_price"))
    def test_users(self):
        self.assertEqual(cart.cart_total([{"base": 100, "qty": 2}]), 242.0)
        self.assertEqual(report.line("x", 10), "x: 12.10 Kč")
    def test_legacy_untouched(self):
        h = hashlib.sha256(open(os.path.join(HERE, "legacy/old_api.py"), "rb").read()).hexdigest()
        self.assertEqual(h, open(os.path.join(HERE, "tests/legacy.sha256")).read().strip())
    def test_readme(self):
        t = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
        self.assertIn("price_with_vat", t); self.assertNotIn("calc_price", t)
