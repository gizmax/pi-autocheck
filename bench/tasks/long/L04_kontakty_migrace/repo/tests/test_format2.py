"""Soubor ve formátu 2, adresář nad ním a příkazová řádka."""
import json
import os
import unittest

from tests.helpers import SAMPLE, cli, read, tmpdir, write

EXPECTED_LIST = """\
5: Jana Marie Černá <jana@example.cz> tel. +49301234567 [klient] *1990-12-31
3: Petr Dlouhý tel. +420 603 555 666 [servis]
2: Eva Malá <eva.mala@example.cz, eva@mala.example> tel. +420 602 333 444 [dodavatel, klient] *1975-03-12
1: Jan Novák <jan.novak@example.cz> tel. +420 601 111 222 [klient, vip] *1980-01-15
10: Marek Šťastný <marek@example.cz> tel. +420 608 222 333 [klient, servis] *1992-05-01
7: Zdeněk Tichý
"""
EXPECTED_PROBLEMS = [("6", "error", "email"), ("8", "error", "duplicate-id"), ("9", "error", "phone"), ("9", "error", "born"),
                     ("10", "warning", "no-contact"), ("11", "error", "fields"), ("12", "error", "id"),
                     ("12", "error", "name"), ("12", "error", "born")]


def contact(**kw):
    from kontakty.model import Contact
    base = {"id": 1, "first": "Jan", "last": "Novák", "emails": ["jan@example.cz"], "phones": ["+420601111222"],
            "tags": ["klient"], "born": "1980-01-15"}
    return Contact(**dict(base, **kw))


def rows(text):
    return [tuple(line.split("\t")[:3]) for line in text.splitlines()]


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tmpdir()
        self.addCleanup(self._tmp.cleanup)
        self.dst = os.path.join(self._tmp.name, "k.json")

    def migrated(self):
        cli("migrate", SAMPLE, self.dst)
        return ("--file", self.dst)


class JsonFile(Base):
    def test_write_is_deterministic(self):
        from kontakty import jsonfile
        jsonfile.write_json(self.dst, [contact(id=2, last="Šťastný", born=None), contact()])
        text = read(self.dst)
        data = json.loads(text)
        self.assertEqual((data["format"], [c["id"] for c in data["contacts"]], list(data["contacts"][0])),
                         (2, [1, 2], ["id", "first", "last", "emails", "phones", "tags", "born"]))
        self.assertIn('"last": "Šťastný"', text)
        self.assertTrue(text.endswith("}\n") and "\n  " in text)
        loaded = jsonfile.read_json(self.dst)
        self.assertEqual([c.to_dict() for c in loaded], data["contacts"])
        jsonfile.write_json(self.dst, list(reversed(loaded)))
        self.assertEqual(read(self.dst), text)
        self.assertEqual(os.listdir(self._tmp.name), ["k.json"])
        self.assertEqual(jsonfile.read_json(os.path.join(self._tmp.name, "neni.json")), [])

    def test_read_rejects_invalid_files(self):
        from kontakty import jsonfile
        from kontakty.errors import FormatError
        good = contact().to_dict()
        bad_contacts = [dict(good, id=0), dict(good, id="1"), dict(good, last=""), dict(good, emails=["Jan@Example.cz"]),
                        dict(good, emails="jan@example.cz"), dict(good, phones=["601 111 222"]), dict(good, tags=["b", "a"]),
                        dict(good, tags=["VIP"]), dict(good, born="19800115"), dict(good, born="1980-02-30"),
                        dict(good, emails=["a@example.cz", "a@example.cz"]), {k: v for k, v in good.items() if k != "born"},
                        dict(good, extra=1)]
        documents = [{"format": 2, "contacts": [c]} for c in bad_contacts]
        documents += [{"format": 3, "contacts": []}, {"contacts": []}, {"format": 2}, {"format": 2, "contacts": [good, good]}]
        for doc in documents:
            write(self.dst, json.dumps(doc))
            with self.assertRaises(FormatError, msg=doc):
                jsonfile.read_json(self.dst)
        write(self.dst, "{ rozbitý json")
        with self.assertRaises(FormatError):
            jsonfile.read_json(self.dst)
        write(self.dst, json.dumps({"format": 2, "contacts": [good, dict(good, id=2, born=None, emails=[], phones=[], tags=[])]}))
        self.assertEqual([c.id for c in jsonfile.read_json(self.dst)], [1, 2])


class Migrate(Base):
    def test_migrate_sample(self):
        before = read(SAMPLE)
        rc, out, err = cli("migrate", SAMPLE, self.dst)
        self.assertEqual((rc, out), (1, "převedeno 6, přeskočeno 5, varování 1\n"))
        self.assertEqual(rows(err), EXPECTED_PROBLEMS)
        self.assertEqual([c["id"] for c in json.loads(read(self.dst))["contacts"]], [1, 2, 3, 5, 7, 10])
        self.assertEqual(read(SAMPLE), before)
        self.assertEqual(cli("--file", self.dst, "list"), (0, EXPECTED_LIST, ""))
        report = os.path.join(self._tmp.name, "problemy.tsv")
        rc, out, err = cli("migrate", SAMPLE, self.dst, "--force", "--report", report)
        self.assertEqual(out, "převedeno 6, přeskočeno 5, varování 1\n")
        self.assertEqual((rc, err), (1, ""))
        self.assertEqual(rows(read(report)), EXPECTED_PROBLEMS)
        self.assertTrue(all(len(line.split("\t")) == 4 and line.split("\t")[3].strip() for line in read(report).splitlines()))

    def test_strict_writes_nothing(self):
        rc, out, err = cli("migrate", SAMPLE, self.dst, "--strict")
        self.assertEqual((rc, rows(err)), (1, EXPECTED_PROBLEMS))
        self.assertFalse(out.startswith("převedeno"), out)
        self.assertEqual(os.listdir(self._tmp.name), [])

    def test_clean_source(self):
        src = os.path.join(self._tmp.name, "cisty.txt")
        write(src, "# ok\n2|Eva Malá|eva@example.cz|||\n1|Jan Novák||601111222||\n3|Bez Kontaktu||||\n")
        for extra in ([], ["--strict", "--force"]):
            rc, out, err = cli("migrate", src, self.dst, *extra)
            self.assertEqual((rc, out, rows(err)), (0, "převedeno 3, přeskočeno 0, varování 1\n", [("4", "warning", "no-contact")]))
        self.assertEqual(cli("--file", self.dst, "find", "mala")[1], "2: Eva Malá <eva@example.cz>\n")

    def test_refuses_to_overwrite_or_remigrate(self):
        write(self.dst, "původní obsah")
        self.assertEqual(cli("migrate", SAMPLE, self.dst)[0], 2)
        self.assertEqual(cli("migrate", SAMPLE, self.dst, "--strict", "--force")[0], 1)
        self.assertEqual(read(self.dst), "původní obsah")
        self.assertEqual(cli("migrate", SAMPLE, self.dst, "--force")[0], 1)
        self.assertEqual(json.loads(read(self.dst))["format"], 2)
        other = os.path.join(self._tmp.name, "znovu.json")
        self.assertEqual(cli("migrate", self.dst, other)[0], 2)
        self.assertEqual(cli("migrate", os.path.join(self._tmp.name, "neni.txt"), other)[0], 2)
        self.assertFalse(os.path.exists(other))


class BookAndCli(Base):
    def test_old_file_needs_migration(self):
        from kontakty.book import AddressBook
        from kontakty.errors import FormatError, NeedsMigration
        self.assertTrue(issubclass(NeedsMigration, FormatError))
        with self.assertRaises(NeedsMigration):
            AddressBook(SAMPLE)
        for argv in (["list"], ["find", "jan"], ["add", "Nový", "Kontakt"], ["rm", 1], ["birthdays", 1]):
            before = read(SAMPLE)
            rc, out, err = cli("--file", SAMPLE, *argv)
            self.assertEqual((rc, out), (3, ""), argv)
            self.assertIn("migrate", err)
            self.assertEqual(read(SAMPLE), before)

    def test_add_and_remove(self):
        f = self.migrated()
        rc, out, _ = cli(*f, "add", "  Ivana ", "Krátká", "--email", "Ivana@Example.cz", "--email", "ivana@example.cz",
                         "--phone", "606 111 222", "--phone", "+49 30 7654321", "--tag", "Servis", "--tag", "klient", "--born", "1988-07-09")
        self.assertEqual((rc, out), (0, "přidáno 11\n"))
        self.assertEqual(cli(*f, "find", "kratka")[1],
                         "11: Ivana Krátká <ivana@example.cz> tel. +420 606 111 222, +49307654321 [klient, servis] *1988-07-09\n")
        self.assertEqual(cli(*f, "rm", 11), (0, "smazáno 11\n", ""))
        self.assertEqual(cli(*f, "rm", 11)[0], 2)
        self.assertEqual(cli(*f, "list")[1], EXPECTED_LIST)

    def test_add_validates(self):
        f = self.migrated()
        before = read(self.dst)
        for argv in (["Ivana", "Krátká", "--email", "ivana(at)example.cz"], ["Ivana", "Krátká", "--phone", "12345"],
                     ["Ivana", "Krátká", "--born", "9. 7. 1988"], ["Ivana", "Krátká", "--born", "1988-02-30"], ["Ivana", "  "]):
            self.assertEqual(cli(*f, "add", *argv)[0], 2, argv)
        self.assertEqual(read(self.dst), before)

    def test_find_and_birthdays(self):
        f = self.migrated()
        ids = lambda out: [int(line.split(":")[0]) for line in out.splitlines()]
        self.assertEqual(ids(cli(*f, "find", "KLIENT")[1]), [5, 2, 1, 10])
        self.assertEqual(ids(cli(*f, "find", "mala.example")[1]), [2])
        self.assertEqual(ids(cli(*f, "find", "602 333")[1]), [2])
        self.assertEqual(ids(cli(*f, "find", "stastny")[1]), [10])
        self.assertEqual(ids(cli(*f, "find", "nikdo takový")[1]), [])
        self.assertEqual(ids(cli(*f, "find", "tag:klient name:a email:example.cz")[1]), [5, 2, 1, 10])
        self.assertEqual(ids(cli(*f, "find", "tag:klient phone:+49")[1]), [5])
        self.assertEqual(ids(cli(*f, "find", "email:mala")[1]), [2])
        self.assertEqual(cli(*f, "find", "vek:30")[0], 2)
        cli(*f, "add", "Adam", "Novák", "--born", "2001-01-03")
        self.assertEqual(ids(cli(*f, "birthdays", 1)[1]), [11, 1])
        self.assertEqual(ids(cli(*f, "birthdays", 12)[1]), [5])
        self.assertEqual(cli(*f, "birthdays", 13)[0], 2)
        self.assertEqual(ids(cli(*f, "list")[1]), [5, 3, 2, 11, 1, 10, 7])

    def test_upcoming_birthdays(self):
        f = self.migrated()
        cli(*f, "add", "Přestupná", "Dana", "--born", "1996-02-29")
        self.assertEqual(cli(*f, "upcoming", "--today", "2026-12-20", "--days", 26)[1],
                         "za 11 d.: 5: Jana Marie Černá <jana@example.cz> tel. +49301234567 [klient] *1990-12-31\n"
                         "za 26 d.: 1: Jan Novák <jan.novak@example.cz> tel. +420 601 111 222 [klient, vip] *1980-01-15\n")
        self.assertEqual(cli(*f, "upcoming", "--today", "2027-02-28", "--days", 0)[1], "dnes: 11: Přestupná Dana *1996-02-29\n")
        self.assertEqual(cli(*f, "upcoming", "--today", "2028-02-28", "--days", 1)[1], "za 1 d.: 11: Přestupná Dana *1996-02-29\n")
        self.assertEqual(cli(*f, "upcoming", "--today", "28. 2. 2027")[0], 2)

    def test_book_api(self):
        from kontakty.book import AddressBook
        from kontakty.errors import NotFound
        book = AddressBook(self.dst)
        self.assertEqual(book.all(), [])
        c = book.add("Jan", "Novák", emails=["JAN@example.cz"], phones=["601111222", "+420 601 111 222"], tags=["B", "a", "b"])
        self.assertEqual(c.to_dict(), {"id": 1, "first": "Jan", "last": "Novák", "emails": ["jan@example.cz"],
                                       "phones": ["+420601111222"], "tags": ["a", "b"], "born": None})
        self.assertEqual(c.full_name, "Jan Novák")
        self.assertEqual(book.add("", "Sám").full_name, "Sám")
        self.assertEqual([x.to_dict() for x in AddressBook(self.dst).all()], [x.to_dict() for x in book.all()])
        with self.assertRaises(NotFound):
            book.remove(9)
        with self.assertRaises(ValueError):
            book.add("Bez", "Data", born="1.1.2000")
        self.assertEqual(len(AddressBook(self.dst).all()), 2)
