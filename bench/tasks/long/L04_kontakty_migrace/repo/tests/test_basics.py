"""Pomocné moduly – platí před úpravou i po ní."""
import unittest

from kontakty.emails import normalize_email
from datetime import date

from kontakty import query
from kontakty.dates import age_on, days_until_birthday, parse_compact, parse_iso
from kontakty.phones import format_phone, normalize_phone
from kontakty.textfile import iter_records


class Basics(unittest.TestCase):
    def test_phones(self):
        self.assertEqual([normalize_phone(p) for p in ("601 111 222", "+420 601-111-222", "00420601111222", "+49 (30) 1234567")],
                         ["+420601111222", "+420601111222", "+420601111222", "+49301234567"])
        for bad in ("12345", "+420 601 111", "601 111 22a", "", "+0123456789"):
            with self.assertRaises(ValueError, msg=bad):
                normalize_phone(bad)

        self.assertEqual([format_phone(p) for p in ("+420601111222", "+49301234567")], ["+420 601 111 222", "+49301234567"])

    def test_dates(self):
        self.assertEqual(parse_compact("19800115"), parse_iso("1980-01-15"))
        for bad in ("1980-1-15", "19800115", "1980-02-30", ""):
            with self.assertRaises(ValueError, msg=bad):
                parse_iso(bad)
        self.assertEqual(days_until_birthday(date(1996, 2, 29), date(2027, 2, 20)), 8)
        self.assertEqual(days_until_birthday(date(1980, 1, 15), date(2026, 12, 20)), 26)
        self.assertEqual(age_on(date(1980, 1, 15), date(2026, 1, 14)), 45)

    def test_query(self):
        record = {"name": ["Eva Malá"], "email": ["eva@example.cz"], "phone": ["+420602333444"], "tag": ["klient"]}
        self.assertEqual(query.parse("TAG:Klient Malá"), [("tag", "klient"), (None, "mala")])
        self.assertTrue(query.matches(query.parse("mala 602 333 tag:kli phone:+420-602"), record))
        self.assertFalse(query.matches(query.parse("mala tag:servis"), record))
        self.assertFalse(query.matches(query.parse("42"), record))
        with self.assertRaises(ValueError):
            query.parse("vek:30")

    def test_emails(self):
        self.assertEqual(normalize_email("  Eva.Mala@Example.CZ "), "eva.mala@example.cz")
        for bad in ("karel(at)example.cz", "a@b", "a b@example.cz", "", "a@example..cz"):
            with self.assertRaises(ValueError, msg=bad):
                normalize_email(bad)

    def test_text_records(self):
        self.assertEqual(list(iter_records(["# k\n", "\n", " 1 | Jan Novák |a@b.cz||x, y|\n", "2|jen dvě\n"])),
                         [(3, ["1", "Jan Novák", "a@b.cz", "", "x, y", ""]), (4, ["2", "jen dvě"])])
