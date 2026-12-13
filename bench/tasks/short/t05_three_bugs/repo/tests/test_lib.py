import unittest
from datetime import date
from lib import paging, dates, money
class T(unittest.TestCase):
    def test_page(self):
        xs = list(range(10))
        self.assertEqual(paging.page(xs, 1, 3), [0, 1, 2])
        self.assertEqual(paging.page(xs, 4, 3), [9])
    def test_page_count(self):
        self.assertEqual(paging.page_count(10, 3), 4)
        self.assertEqual(paging.page_count(9, 3), 3)
        self.assertEqual(paging.page_count(0, 3), 0)
    def test_workdays(self):
        self.assertEqual(dates.workdays_between(date(2026, 12, 7), date(2026, 12, 11)), 5)
        self.assertEqual(dates.workdays_between(date(2026, 12, 11), date(2026, 12, 14)), 2)
        self.assertEqual(dates.workdays_between(date(2026, 12, 12), date(2026, 12, 13)), 0)
    def test_split(self):
        self.assertEqual(money.split_evenly(100, 3), [34, 33, 33])
        self.assertEqual(money.split_evenly(5, 5), [1, 1, 1, 1, 1])
        self.assertEqual(sum(money.split_evenly(1001, 7)), 1001)
