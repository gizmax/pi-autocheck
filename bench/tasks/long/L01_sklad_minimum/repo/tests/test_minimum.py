"""Minimální zásoba a kategorie napříč vrstvami."""
import json
import os
import unittest

from sklad import parser, report, storage
from sklad.errors import NotFound, ParseError, StorageError, ValidationError
from sklad.model import Item
from sklad.service import Inventory
from tests.helpers import cli, tmpdir

V1 = {"version": 1,
      "items": [{"code": "NA-001", "name": "kladivo", "qty": 4, "price": 199.0},
                {"code": "SP-010", "name": "šroub M6", "qty": 500, "price": 0.8}],
      "movements": [{"code": "NA-001", "delta": 4, "note": "import"}]}


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tmpdir()
        self.addCleanup(self._tmp.cleanup)
        self.db = os.path.join(self._tmp.name, "s.json")

    def write(self, data):
        with open(self.db, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def raw(self):
        with open(self.db, encoding="utf-8") as f:
            return json.load(f)

    def seed(self):
        inv = Inventory(self.db)
        inv.add_item("NA-001", "kladivo", 2, 199.0, min_qty=5, category="naradi")
        inv.add_item("NA-002", "kleště", 9, 250.0, min_qty=3, category="naradi")
        inv.add_item("SP-010", "šroub", 100, 0.8, min_qty=400, category="spojovaci")
        inv.add_item("SP-011", "matice", 0, 0.5, min_qty=3, category="spojovaci")
        inv.add_item("XX-100", "různé", 7, 10.0)
        return inv


class Model(unittest.TestCase):
    def test_defaults_dict_low_deficit(self):
        it = Item("NA-001", "kladivo")
        self.assertEqual((it.min_qty, it.category), (0, "ostatni"))
        self.assertEqual(it.to_dict(), {"code": "NA-001", "name": "kladivo", "qty": 0, "price": 0.0,
                                        "min_qty": 0, "category": "ostatni"})
        self.assertEqual((Item("NA-001", "a", 2, 1.0, 5).is_low, Item("NA-001", "a", 2, 1.0, 5).deficit), (True, 3))
        self.assertEqual((Item("NA-001", "a", 5, 1.0, 5).is_low, Item("NA-001", "a", 5, 1.0, 5).deficit), (False, 0))
        self.assertEqual((Item("NA-001", "a", 0, 1.0).is_low, Item("NA-001", "a", 9, 1.0, 5).deficit), (False, 0))


class Parser(unittest.TestCase):
    def test_optional_fields(self):
        a, b, c, d = parser.parse_lines(["NA-001;kladivo;4;199;5; Naradi ", "NA-002;kleště;1;2;7",
                                         "NA-003;pila;1;2;;rucni_pily", "NA-004;vrták;1;2"])
        self.assertEqual((a.min_qty, a.category), (5, "naradi"))
        self.assertEqual((b.min_qty, b.category), (7, "ostatni"))
        self.assertEqual((c.min_qty, c.category), (0, "rucni_pily"))
        self.assertEqual((d.min_qty, d.category), (0, "ostatni"))

    def test_bad_optional_fields(self):
        for bad in ("NA-001;a;1;2;-3", "NA-001;a;1;2;moc", "NA-001;a;1;2;1,5", "NA-001;a;1;2;3;ná řadí",
                    "NA-001;a;1;2;3;naradi;navíc"):
            with self.assertRaises(ParseError, msg=bad) as c:
                parser.parse_lines(["# hlavička", "NA-009;ok;1;1;2;x", bad])
            self.assertEqual(c.exception.lineno, 3, bad)


class Storage(Base):
    def test_v1_is_readable(self):
        self.write(V1)
        inv = Inventory(self.db)
        self.assertEqual([(i.code, i.qty, i.min_qty, i.category) for i in inv.all()],
                         [("NA-001", 4, 0, "ostatni"), ("SP-010", 500, 0, "ostatni")])
        self.assertEqual(self.raw()["version"], 1, "pouhé čtení nesmí soubor přepsat")

    def test_v1_upgraded_on_write(self):
        self.write(V1)
        Inventory(self.db).set_min("NA-001", 6)
        raw = self.raw()
        self.assertEqual(raw["version"], 2)
        self.assertEqual(storage.SCHEMA_VERSION, 2)
        self.assertEqual({i["code"]: (i["min_qty"], i["category"]) for i in raw["items"]},
                         {"NA-001": (6, "ostatni"), "SP-010": (0, "ostatni")})
        self.assertEqual(raw["movements"], V1["movements"])

    def test_roundtrip(self):
        self.seed()
        inv = Inventory(self.db)
        self.assertEqual((inv.get("SP-010").min_qty, inv.get("SP-010").category), (400, "spojovaci"))
        self.assertEqual(self.raw()["version"], 2)

    def test_future_version_rejected(self):
        self.write(dict(V1, version=3))
        with self.assertRaises(StorageError):
            Inventory(self.db)
        self.assertEqual(cli("--db", self.db, "list")[0], 2)


class Service(Base):
    def test_add_validates(self):
        inv = Inventory(self.db)
        self.assertEqual(inv.add_item("NA-001", "kladivo", 1, 1.0, min_qty=2, category=" Naradi").category, "naradi")
        for kw in ({"min_qty": -1}, {"min_qty": 1.5}, {"category": "dvě slova"}, {"category": "-x"}):
            with self.assertRaises(ValidationError, msg=kw):
                inv.add_item("NA-002", "kleště", **kw)
        self.assertEqual(len(Inventory(self.db).all()), 1)

    def test_low_stock_order_and_filter(self):
        inv = self.seed()
        self.assertEqual([i.code for i in inv.low_stock()], ["SP-010", "NA-001", "SP-011"])
        self.assertEqual([i.code for i in inv.low_stock("spojovaci")], ["SP-010", "SP-011"])
        self.assertEqual(inv.low_stock("ostatni"), [])
        inv.receive("SP-011", 1)
        inv.issue("NA-002", 7)
        self.assertEqual([i.code for i in inv.low_stock()], ["SP-010", "NA-001", "SP-011", "NA-002"])
        self.assertEqual([i.code for i in inv.all("NARADI")], ["NA-001", "NA-002"])

    def test_set_min(self):
        inv = self.seed()
        inv.set_min("xx-100", 8)
        self.assertEqual([i.code for i in Inventory(self.db).low_stock("ostatni")], ["XX-100"])
        with self.assertRaises(NotFound):
            inv.set_min("XX-999", 1)
        with self.assertRaises(ValidationError):
            inv.set_min("XX-100", -1)
        self.assertEqual(Inventory(self.db).get("XX-100").min_qty, 8)

    def test_import_keeps_unspecified(self):
        inv = self.seed()
        inv.import_lines(["NA-001;kladivo 500g;1;210", "NA-002;kleště;0;250;;rucni", "SP-010;šroub;0;0,8;50",
                          "ZZ-001;novinka;1;1;2;nove", "ZZ-002;bez údajů;1;1"])
        inv = Inventory(self.db)
        self.assertEqual([(i.code, i.qty, i.min_qty, i.category) for i in inv.all()], [
            ("NA-001", 3, 5, "naradi"), ("NA-002", 9, 3, "rucni"), ("SP-010", 100, 50, "spojovaci"),
            ("SP-011", 0, 3, "spojovaci"), ("XX-100", 7, 0, "ostatni"),
            ("ZZ-001", 1, 2, "nove"), ("ZZ-002", 1, 0, "ostatni")])

    def test_categories_summary(self):
        self.assertEqual(self.seed().categories(), {
            "naradi": {"items": 2, "qty": 11, "value": 2648.0, "low": 1},
            "spojovaci": {"items": 2, "qty": 100, "value": 80.0, "low": 2},
            "ostatni": {"items": 1, "qty": 7, "value": 70.0, "low": 0}})


class Report(Base):
    def test_table_rows(self):
        rows = report.render_table(self.seed().all("naradi")).splitlines()
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[1].split(), ["!", "NA-001", "kladivo", "2", "5", "199.00", "398.00", "naradi"])
        self.assertEqual(rows[2].split(), [".", "NA-002", "kleště", "9", "3", "250.00", "2250.00", "naradi"])
        self.assertEqual(rows[3], "celkem položek: 2, hodnota: 2648.00")

    def test_low_listing(self):
        inv = self.seed()
        self.assertEqual(report.render_low(inv.low_stock("naradi")), "NA-001 kladivo: 2/5, chybí 3\n")
        self.assertEqual(report.render_low([]), "vše nad minimem\n")


class Cli(Base):
    def test_add_and_list(self):
        self.assertEqual(cli("--db", self.db, "add", "NA-001", "kladivo", "--qty", 2, "--min", 5, "--category", "Naradi")[0], 0)
        self.assertEqual(cli("--db", self.db, "add", "XX-100", "různé", "--qty", 1)[0], 0)
        self.assertEqual(cli("--db", self.db, "add", "NA-002", "kleště", "--min", "-2")[0], 2)
        rows = json.loads(cli("--db", self.db, "list", "--json")[1])
        self.assertEqual([(r["code"], r["min_qty"], r["category"]) for r in rows],
                         [("NA-001", 5, "naradi"), ("XX-100", 0, "ostatni")])
        rc, out, _ = cli("--db", self.db, "list", "--category", "naradi")
        self.assertEqual((rc, len(out.splitlines())), (0, 3))
        self.assertTrue(out.splitlines()[1].startswith("! NA-001"))

    def test_low_exit_codes(self):
        self.seed()
        rc, out, _ = cli("--db", self.db, "low")
        self.assertEqual(rc, 1)
        self.assertEqual(out.splitlines(), ["SP-010 šroub: 100/400, chybí 300", "NA-001 kladivo: 2/5, chybí 3",
                                            "SP-011 matice: 0/3, chybí 3"])
        self.assertEqual(cli("--db", self.db, "low", "--category", "ostatni"), (0, "vše nad minimem\n", ""))
        self.assertEqual(cli("--db", self.db, "low", "--category", "Špatná kategorie")[0], 2)

    def test_low_json(self):
        self.seed()
        rc, out, _ = cli("--db", self.db, "low", "--json", "--category", "spojovaci")
        self.assertEqual(rc, 1)
        self.assertEqual([(r["code"], r["qty"], r["min_qty"], r["deficit"]) for r in json.loads(out)],
                         [("SP-010", 100, 400, 300), ("SP-011", 0, 3, 3)])
        rc, out, _ = cli("--db", self.db, "low", "--json", "--category", "ostatni")
        self.assertEqual((rc, json.loads(out)), (0, []))

    def test_setmin(self):
        self.seed()
        self.assertEqual(cli("--db", self.db, "setmin", "XX-100", 9), (0, "XX-100: minimum 9\n", ""))
        self.assertEqual(Inventory(self.db).get("XX-100").min_qty, 9)
        self.assertEqual(cli("--db", self.db, "setmin", "XX-999", 1)[0], 2)
        self.assertEqual(cli("--db", self.db, "setmin", "XX-100", "-4")[0], 2)

    def test_categories(self):
        self.seed()
        self.assertEqual(cli("--db", self.db, "categories"), (0,
                         "naradi: položek 2, kusů 11, hodnota 2648.00, pod minimem 1\n"
                         "ostatni: položek 1, kusů 7, hodnota 70.00, pod minimem 0\n"
                         "spojovaci: položek 2, kusů 100, hodnota 80.00, pod minimem 2\n", ""))
