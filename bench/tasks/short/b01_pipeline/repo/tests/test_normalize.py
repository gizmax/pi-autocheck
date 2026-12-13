import unittest
from pipe.normalize import normalize
R = lambda **k: dict({"date": "d", "customer": "x", "item": "i", "qty": 1, "price": 1.0, "currency": "CZK"}, **k)
class T(unittest.TestCase):
    def test_qty_zero_dropped(self):
        self.assertEqual(normalize([R(qty=0), R(qty=-1)]), [])
    def test_total_is_qty_times_price(self):
        self.assertEqual(normalize([R(qty=4, price=1.0, currency="eur")])[0]["price_czk"], 100.0)
    def test_unknown_currency(self):
        with self.assertRaises(ValueError):
            normalize([R(currency="GBP")])
    def test_customer(self):
        self.assertEqual(normalize([R(customer="  jan novák ")])[0]["customer"], "Jan Novák")
    def test_empty_currency(self):
        self.assertEqual(normalize([R(currency="", price=2.5, qty=2)])[0]["price_czk"], 5.0)
