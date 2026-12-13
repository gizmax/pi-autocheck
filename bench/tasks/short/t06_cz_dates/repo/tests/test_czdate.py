import unittest
from datetime import date
from czdate import parse_cz_date
class T(unittest.TestCase):
    def test_numeric(self):
        self.assertEqual(parse_cz_date("12. 10. 2026"), date(2026, 10, 12))
        self.assertEqual(parse_cz_date("1.2.2025"), date(2025, 2, 1))
    def test_names(self):
        self.assertEqual(parse_cz_date("3. března 2024"), date(2024, 3, 3))
        self.assertEqual(parse_cz_date("24. prosince 2026"), date(2026, 12, 24))
        self.assertEqual(parse_cz_date("1. Května 2026"), date(2026, 5, 1))
    def test_weekday_prefix(self):
        self.assertEqual(parse_cz_date("pátek 11. prosince 2026"), date(2026, 12, 11))
    def test_invalid(self):
        for bad in ["31. 2. 2026", "ahoj", "", "12. 13. 2026", "5. smrkna 2026"]:
            with self.assertRaises(ValueError):
                parse_cz_date(bad)
