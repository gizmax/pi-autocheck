import csv
import io
import unittest
from datetime import date
from decimal import Decimal as D

from fakt import dates, discount, export, money, numbering
from fakt.totals import summarize
from tests.helpers import inv


class Money(unittest.TestCase):
    def test_rounding_and_parsing(self):
        self.assertEqual([str(money.q(x)) for x in ("0.125", "2.675", "-0.125", "1")], ["0.13", "2.68", "-0.13", "1.00"])
        self.assertEqual([str(money.round_cash(x)) for x in ("0.50", "1.49", "-2.50")], ["1.00", "1.00", "-3.00"])
        self.assertEqual(money.parse_amount(" 1 234,50 Kč"), D("1234.50"))
        with self.assertRaises(ValueError):
            money.parse_amount("12,5,0")

    def test_fmt_positive(self):
        self.assertEqual([money.fmt(x) for x in ("0", "999.999", "1234.5", "1234567.891")],
                         ["0,00 Kč", "1 000,00 Kč", "1 234,50 Kč", "1 234 567,89 Kč"])

    def test_fmt_negative(self):
        self.assertEqual([money.fmt(x) for x in ("-5", "-999.99", "-1234.5", "-123456", "-123456789.1")],
                         ["-5,00 Kč", "-999,99 Kč", "-1 234,50 Kč", "-123 456,00 Kč", "-123 456 789,10 Kč"])
        self.assertEqual(money.fmt("-0.001"), "0,00 Kč")


class Dates(unittest.TestCase):
    def test_plain_and_weekend(self):
        self.assertEqual(dates.due_date(date(2026, 3, 2), 14), date(2026, 3, 16))
        self.assertEqual(dates.due_date(date(2026, 3, 2), 12), date(2026, 3, 16))   # sobota → pondělí
        self.assertEqual(dates.due_date(date(2026, 3, 2), 13), date(2026, 3, 16))   # neděle → pondělí
        self.assertEqual(dates.parse_date("10. 12. 2026"), dates.parse_date("2026-12-10"))

    def test_holiday_before_weekend(self):
        self.assertEqual(dates.due_date(date(2026, 4, 17), 14), date(2026, 5, 4))   # pátek 1. 5.
        self.assertEqual(dates.due_date(date(2026, 4, 24), 14), date(2026, 5, 11))  # pátek 8. 5.

    def test_holiday_chain(self):
        self.assertEqual(dates.due_date(date(2026, 12, 10), 14), date(2026, 12, 28))  # 24.–26. 12. + neděle
        self.assertEqual(dates.due_date(date(2027, 6, 26), 7), date(2027, 7, 7))      # so 3. 7., svátky 5. a 6. 7.
        self.assertEqual(dates.due_date(date(2026, 12, 25), 0), date(2026, 12, 28))


class Numbering(unittest.TestCase):
    def test_first_and_sequence(self):
        self.assertEqual(numbering.next_number([], 2026), "2026-0001")
        self.assertEqual(numbering.next_number(["2025-0001", "2025-0002"], 2026), "2026-0001")
        self.assertEqual(numbering.next_number(["2026-0001", "2026-0002"], 2026), "2026-0003")

    def test_gaps_are_not_reused(self):
        self.assertEqual(numbering.next_number(["2026-0001", "2026-0005", "2026-0004"], 2026), "2026-0006")
        self.assertEqual(numbering.next_number(["2026-0041"], 2026), "2026-0042")

    def test_garbage_and_long_numbers(self):
        used = ["2026-0003", "2026-3", "2026-000x", "STORNO", "", "12026-0009", "2026-0002 ", "2025-0900"]
        self.assertEqual(numbering.next_number(used, 2026), "2026-0004")
        self.assertEqual(numbering.next_number(["2026-9999", "2026-0001"], 2026), "2026-10000")
        self.assertEqual(numbering.next_number(["2026-10000", "2026-9999"], 2026), "2026-10001")


class Discount(unittest.TestCase):
    def test_line_and_limits(self):
        line = inv(("a", 3, "33.33", "standard", "12.5")).lines[0]
        self.assertEqual(discount.line_base(line), D("87.49"))
        self.assertEqual(discount.spread(D("30"), {"standard": D("200"), "zero": D("100")}),
                         {"standard": D("20.00"), "zero": D("10.00")})
        with self.assertRaises(ValueError):
            discount.spread(D("300.01"), {"standard": D("200"), "zero": D("100")})

    def test_spread_sums_exactly(self):
        bases = {"standard": D("2660.30"), "reduced": D("897.00"), "zero": D("500.00")}
        for amount in ("50", "70", "199.99", "300", "0.01", "4057.30"):
            shares = discount.spread(D(amount), bases)
            self.assertEqual(sum(shares.values()), D(amount), amount)
            self.assertTrue(all(0 <= shares[r] <= bases[r] for r in bases), amount)
        self.assertEqual(discount.spread(D("50"), bases),
                         {"standard": D("32.79"), "reduced": D("11.05"), "zero": D("6.16")})

    def test_spread_remainder_goes_to_biggest(self):
        self.assertEqual(discount.spread(D("10"), {"zero": D("15"), "reduced": D("20"), "standard": D("70")}),
                         {"standard": D("6.67"), "reduced": D("1.90"), "zero": D("1.43")})
        self.assertEqual(discount.spread(D("100"), {"zero": D("100"), "standard": D("100"), "reduced": D("100")}),
                         {"standard": D("33.33"), "reduced": D("33.34"), "zero": D("33.33")})
        self.assertEqual(discount.spread(D("0.05"), {"standard": D("10"), "reduced": D("10")}),
                         {"standard": D("0.03"), "reduced": D("0.02")})


class Totals(unittest.TestCase):
    def test_groups_and_cash(self):
        s = summarize(inv(("a", 1, "100", "zero"), ("b", 1, "100", "standard"), ("c", 2, "50.25", "reduced"), cash=True))
        self.assertEqual([(g["rate"], g["base"], g["vat"]) for g in s["groups"]],
                         [("standard", D("100.00"), D("21.00")), ("reduced", D("100.50"), D("12.06")),
                          ("zero", D("100.00"), D("0.00"))])
        self.assertEqual((s["total"], s["rounding"], s["to_pay"]), (D("333.56"), D("0.44"), D("334.00")))

    def test_vat_from_group_base(self):
        s = summarize(inv(*[("podložka", 5, "0.10")] * 3))
        self.assertEqual((s["base"], s["vat"], s["total"]), (D("1.50"), D("0.32"), D("1.82")))
        s = summarize(inv(("a", 1, "1.50"), ("b", 1, "1.50"), ("c", 1, "0.10", "reduced"), ("d", 1, "0.10", "reduced")))
        self.assertEqual([g["vat"] for g in s["groups"]], [D("0.63"), D("0.02")])

    def test_invoice_discount(self):
        s = summarize(inv(("a", 1, "2660.30"), ("b", 1, "897", "reduced"), ("c", 1, "500", "zero"), discount=D("50")))
        self.assertEqual([(g["base"], g["vat"]) for g in s["groups"]],
                         [(D("2627.51"), D("551.78")), (D("885.95"), D("106.31")), (D("493.84"), D("0.00"))])
        self.assertEqual((s["base"], s["total"]), (D("4007.30"), D("4665.39")))


class Export(unittest.TestCase):
    def test_plain_fields(self):
        self.assertEqual(export.csv_row(["2026-0001", "Šroub M6", D("0.80"), " okraj", "a;b"]),
                         '2026-0001;Šroub M6;0.80;" okraj";"a;b"')

    def test_quotes_are_doubled(self):
        self.assertEqual(export.csv_field('Trubka 3/4" pozink'), '"Trubka 3/4"" pozink"')
        self.assertEqual(export.csv_field('"'), '""""')

    def test_output_is_readable_by_csv_module(self):
        names = ['Trubka 3/4" pozink; 2 m', 'Cedule "POZOR"', "dva\nřádky", 'a";"b', "obyčejná"]
        text = export.export_lines(inv(*[(n, 1, "10") for n in names]))
        rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=";"))
        self.assertEqual(rows[0], export.HEADER)
        self.assertEqual([r[1] for r in rows[1:]], names)
        self.assertTrue(all(len(r) == len(export.HEADER) for r in rows))
