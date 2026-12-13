"""Převod formátu 1 → 2: pravidla, kontrola dat a hlášení problémů."""
import unittest


def migrate(*lines):
    from kontakty.migrate import migrate_lines
    return migrate_lines(list(lines))


def one(line):
    result = migrate(line)
    assert result.problems == [], result.problems
    return result.contacts[0].to_dict()


def codes(result):
    return [(p.lineno, p.severity, p.code) for p in result.problems]


class Rules(unittest.TestCase):
    def test_full_record_and_names(self):
        self.assertEqual(one("1|Jan Novák|jan.novak@example.cz|+420 601 111 222|klient,VIP|19800115"),
                         {"id": 1, "first": "Jan", "last": "Novák", "emails": ["jan.novak@example.cz"],
                          "phones": ["+420601111222"], "tags": ["klient", "vip"], "born": "1980-01-15"})
        names = {"Jana  Marie Černá": ("Jana Marie", "Černá"), "Malá, Eva": ("Eva", "Malá"), "Karel": ("", "Karel"),
                 " van der Berg,  Jan Pieter ": ("Jan Pieter", "van der Berg")}
        for raw, expected in names.items():
            c = one(f"1|{raw}|a@example.cz|||")
            self.assertEqual((c["first"], c["last"]), expected, raw)

    def test_multiple_emails_and_phones(self):
        c = one("2|Eva Malá|Eva.Mala@Example.cz; eva@mala.example ,EVA.MALA@example.cz|602333444, 00420 602 333 444;+49 30 1234567||")
        self.assertEqual(c["emails"], ["eva.mala@example.cz", "eva@mala.example"])
        self.assertEqual(c["phones"], ["+420602333444", "+49301234567"])

    def test_tags_and_dates(self):
        c = one("3|Petr Dlouhý|p@example.cz||Klient , dodavatel,,klient, VIP|12. 3. 1975")
        self.assertEqual((c["tags"], c["born"]), (["dodavatel", "klient", "vip"], "1975-03-12"))
        self.assertEqual(one("3|Petr Dlouhý|p@example.cz|||1.5.1992")["born"], "1992-05-01")
        self.assertEqual(one("3|Petr Dlouhý|p@example.cz|||20000229")["born"], "2000-02-29")
        self.assertIsNone(one("3|Petr Dlouhý|p@example.cz|||")["born"])

    def test_comments_blank_lines_and_order(self):
        result = migrate("# hlavička", "", "7|B B|b@example.cz|||", "   ", "2|A A|a@example.cz|||")
        self.assertEqual(([c.id for c in result.contacts], result.problems, result.skipped, result.ok), ([2, 7], [], 0, True))


class Problems(unittest.TestCase):
    def test_each_kind_of_error(self):
        cases = {"1|Jan Novák|a@example.cz||": "fields", "1|Jan Novák|a@example.cz||||navíc": "fields",
                 "x1|Jan Novák|a@example.cz|||": "id", "0|Jan Novák|a@example.cz|||": "id", "|Jan Novák|a@example.cz|||": "id",
                 "1|  |a@example.cz|||": "name", "1|Jan Novák|karel(at)example.cz|||": "email",
                 "1|Jan Novák|a@example.cz, špatně|||": "email", "1|Jan Novák||12345||": "phone",
                 "1|Jan Novák||601111222;+420 1||": "phone", "1|Jan Novák|a@example.cz|||19850230": "born",
                 "1|Jan Novák|a@example.cz|||2001-05-05": "born", "1|Jan Novák|a@example.cz|||loni": "born",
                 "1|Jan Novák|a@example.cz|||31. 4. 1990": "born"}
        for line, code in cases.items():
            result = migrate("# k", line)
            self.assertEqual((codes(result), result.contacts, result.skipped, result.ok),
                             ([(2, "error", code)], [], 1, False), line)
            self.assertTrue(result.problems[0].message.strip(), line)

    def test_all_problems_of_a_line_are_reported(self):
        result = migrate("x9|   |nikdo(at)example.cz|123|a|2001-05-05", "3|Ok Ok|ok@example.cz|||")
        self.assertEqual(codes(result), [(1, "error", c) for c in ("id", "name", "email", "phone", "born")])
        self.assertEqual(([c.id for c in result.contacts], result.skipped), ([3], 1))

    def test_duplicate_ids(self):
        result = migrate("5|První Pátý|a@example.cz|||", "5|Druhý Pátý|b@example.cz|||", "", "5|Třetí Pátý|špatně|||")
        self.assertEqual(codes(result), [(2, "error", "duplicate-id"), (4, "error", "duplicate-id"), (4, "error", "email")])
        self.assertEqual([c.first for c in result.contacts], ["První"])
        result = migrate("5|Vadný Pátý|špatně|||", "5|Dobrý Pátý|b@example.cz|||")
        self.assertEqual((codes(result), [c.first for c in result.contacts]), ([(1, "error", "email")], ["Dobrý"]))

    def test_warning_does_not_block(self):
        result = migrate("7|Zdeněk Tichý||||", "8|Bez Kontaktu| ; | , |x|")
        self.assertEqual(codes(result), [(1, "warning", "no-contact"), (2, "warning", "no-contact")])
        self.assertEqual(([c.id for c in result.contacts], result.skipped, result.ok), ([7, 8], 0, True))
        self.assertEqual((len(result.errors), len(result.warnings)), (0, 2))
        result = migrate("x|Zdeněk Tichý||||")
        self.assertEqual(codes(result), [(1, "error", "id")], "u nepřevedeného řádku se varování nehlásí")
