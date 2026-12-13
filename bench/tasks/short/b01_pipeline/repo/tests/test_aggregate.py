import unittest
from pipe.aggregate import aggregate
class T(unittest.TestCase):
    def test_items_sum_qty(self):
        rows = aggregate([{"customer": "A", "qty": 10, "price_czk": 25.0}, {"customer": "A", "qty": 3, "price_czk": 300.0}])
        self.assertEqual(rows, [{"customer": "A", "orders": 2, "items": 13, "total_czk": 325.0}])
    def test_tie_alphabetical(self):
        rows = aggregate([{"customer": "Zed", "qty": 1, "price_czk": 5.0}, {"customer": "Adam", "qty": 1, "price_czk": 5.0}])
        self.assertEqual([r["customer"] for r in rows], ["Adam", "Zed"])
