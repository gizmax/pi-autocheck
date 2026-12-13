"""Stávající chování – musí platit před změnou i po ní."""
import json
import os
import unittest

from sklad.errors import NotFound, ParseError, ValidationError
from sklad.parser import parse_lines
from sklad.service import Inventory
from tests.helpers import cli, tmpdir


class OldBehaviour(unittest.TestCase):
    def setUp(self):
        self._tmp = tmpdir()
        self.addCleanup(self._tmp.cleanup)
        self.db = os.path.join(self._tmp.name, "s.json")

    def test_parse_basic_and_lineno(self):
        items = parse_lines(["# k\n", "\n", "na-001; kladivo ;4;199,50\n"])
        self.assertEqual((items[0].code, items[0].name, items[0].qty, items[0].price), ("NA-001", "kladivo", 4, 199.5))
        with self.assertRaises(ParseError) as c:
            parse_lines(["NA-001;a;1;1\n", "# k\n", "NA-002;b;x;1\n"])
        self.assertEqual(c.exception.lineno, 3)
        with self.assertRaises(ParseError):
            parse_lines(["NA-001;a;1\n"])

    def test_moves_and_value(self):
        inv = Inventory(self.db)
        inv.add_item("NA-001", "kladivo", 4, 199.0)
        inv.receive("na-001", 2)
        inv.issue("NA-001", 5, "zakázka 7")
        self.assertEqual(Inventory(self.db).get("NA-001").qty, 1)
        self.assertEqual(Inventory(self.db).total_value(), 199.0)
        with self.assertRaises(ValidationError):
            inv.issue("NA-001", 2)
        with self.assertRaises(NotFound):
            inv.receive("NA-999", 1)
        with self.assertRaises(ValidationError):
            inv.add_item("NA-001", "znovu")

    def test_import_adds_and_updates(self):
        inv = Inventory(self.db)
        inv.add_item("NA-001", "kladivo", 1, 100.0)
        self.assertEqual(inv.import_lines(["NA-001;kladivo velké;4;199,00", "SP-010;šroub M6;500;0.80"]), (1, 1))
        inv = Inventory(self.db)
        self.assertEqual((inv.get("NA-001").qty, inv.get("NA-001").name, inv.get("NA-001").price), (5, "kladivo velké", 199.0))
        self.assertEqual(inv.total_value(), 1395.0)

    def test_import_is_atomic(self):
        inv = Inventory(self.db)
        with self.assertRaises(ParseError):
            inv.import_lines(["NA-001;kladivo;4;199", "vadný řádek"])
        self.assertEqual(Inventory(self.db).all(), [])

    def test_cli_roundtrip(self):
        self.assertEqual(cli("--db", self.db, "add", "NA-001", "kladivo", "--qty", 4, "--price", 199)[0], 0)
        self.assertEqual(cli("--db", self.db, "import", os.path.join(os.path.dirname(__file__), "..", "data", "import.txt"))[1],
                         "import: přidáno 2, aktualizováno 1\n")
        rc, out, _ = cli("--db", self.db, "list", "--json")
        rows = json.loads(out)
        self.assertEqual([(r["code"], r["qty"], r["value"]) for r in rows],
                         [("NA-001", 8, 1592.0), ("NA-002", 2, 499.0), ("SP-010", 500, 400.0)])
        self.assertEqual(cli("--db", self.db, "value")[1], "2491.00\n")
        rc, out, _ = cli("--db", self.db, "list")
        self.assertEqual(out.splitlines()[-1], "celkem položek: 3, hodnota: 2491.00")

    def test_cli_errors(self):
        rc, out, err = cli("--db", self.db, "out", "NA-001", 1)
        self.assertEqual((rc, out), (2, ""))
        self.assertTrue(err.startswith("chyba: "))
        self.assertEqual(cli("--db", self.db, "add", "spatny kod", "x")[0], 2)
