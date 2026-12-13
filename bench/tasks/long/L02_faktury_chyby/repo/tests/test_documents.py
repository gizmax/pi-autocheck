"""Celé doklady přes CLI – projeví se tu souhra modulů."""
import csv
import io
import unittest

from tests.helpers import cli, data

FAKTURA = """\
FAKTURA 2026-0007
Odběratel: Železářství U Kovadliny s.r.o.
Vystaveno: 10. 12. 2026
Splatnost: 28. 12. 2026

Položka                       Množství         Cena  Sleva        Základ
Šroub M6 nerez                     500         0,80    5 %        380,00
Trubka 3/4" pozink; 2 m             12       189,90             2 278,80
Odborná příručka                     3       249,00               747,00
Doprava                              1       150,00               150,00
Vratná paleta                        2       250,00               500,00
Podložka 6,4                         5         0,10                 0,50
Podložka 8,4                         5         0,10                 0,50
Podložka 10,5                        5         0,10                 0,50

Sleva na dokladu: -200,00 Kč
Sazba 21 %: základ 2 529,17 Kč, DPH 531,13 Kč
Sazba 12 %: základ 852,78 Kč, DPH 102,33 Kč
Sazba 0 %: základ 475,35 Kč, DPH 0,00 Kč
Celkem: 4 490,76 Kč
Zaokrouhlení: 0,24 Kč
K úhradě: 4 491,00 Kč
"""

DOBROPIS = """\
DOBROPIS 2026-0011
Odběratel: Stavby Dlouhý a syn
Vystaveno: 17. 4. 2026
Splatnost: 4. 5. 2026

Položka                       Množství         Cena  Sleva        Základ
Míchačka 190 l (vráceno)           -12     8 990,00          -107 880,00
Lešenářská trubka                  -40       412,50  2,5 %    -16 087,50

Sazba 21 %: základ -123 967,50 Kč, DPH -26 033,18 Kč
Celkem: -150 000,68 Kč
K úhradě: -150 000,68 Kč
"""


class Documents(unittest.TestCase):
    maxDiff = None

    def test_render_invoice(self):
        rc, out, err = cli("render", data("faktura.json"))
        self.assertEqual((rc, err), (0, ""))
        self.assertEqual(out, FAKTURA)

    def test_render_credit_note(self):
        rc, out, err = cli("render", data("dobropis.json"))
        self.assertEqual((rc, err), (0, ""))
        self.assertEqual(out, DOBROPIS)

    def test_csv_export(self):
        rc, out, _ = cli("csv", data("faktura.json"))
        rows = list(csv.reader(io.StringIO(out, newline=""), delimiter=";"))
        self.assertEqual(rc, 0)
        self.assertEqual(len(rows), 9)
        self.assertEqual(rows[2], ["2026-0007", 'Trubka 3/4" pozink; 2 m', "12", "189.90", "0", "2278.80", "21", "478.55"])

    def test_next_number(self):
        self.assertEqual(cli("next-number", 2026, data("cisla.txt")), (0, "2026-0006\n", ""))
        self.assertEqual(cli("next-number", 2025, data("cisla.txt")), (0, "2025-0108\n", ""))
        self.assertEqual(cli("next-number", 2027, data("cisla.txt")), (0, "2027-0001\n", ""))

    def test_bad_input(self):
        self.assertEqual(cli("render", data("neexistuje.json"))[0], 2)
        self.assertEqual(cli("render")[0], 2)
        self.assertEqual(cli("next-number", "letos", data("cisla.txt"))[0], 2)
