"""Dosavadní rozhraní s cestou k souboru – musí fungovat před úpravou i po ní."""
import os
import unittest
import warnings

from noty import export, notes, search, tags
from noty.errors import NoteNotFound, StoreError
from tests.helpers import cli, tmpdir


class PathApi(unittest.TestCase):
    def setUp(self):
        self._tmp = tmpdir()
        self.addCleanup(self._tmp.cleanup)
        self.path = os.path.join(self._tmp.name, "n.json")
        self._w = warnings.catch_warnings()
        self._w.__enter__()
        self.addCleanup(self._w.__exit__, None, None, None)
        warnings.simplefilter("ignore", DeprecationWarning)

    def fill(self):
        notes.add_note(self.path, "  Koupit   mléko ", "Dvě krabice.", ["Nákup"], today="2026-12-01")
        notes.add_note(self.path, "Zavolat Evě", tags=["práce", "telefon"], today="2026-12-02")
        notes.add_note(self.path, "Úkoly na leden", "revize smlouvy", ["prace"], today="2026-12-03")

    def test_notes(self):
        self.fill()
        notes.pin_note(self.path, 3)
        notes.edit_note(self.path, 1, body="Tři krabice.")
        self.assertEqual(notes.delete_note(self.path, 2).title, "Zavolat Evě")
        self.assertEqual([(n.id, n.title, n.body, n.tags, n.pinned) for n in notes.list_notes(self.path)],
                         [(3, "Úkoly na leden", "revize smlouvy", ["prace"], True),
                          (1, "Koupit mléko", "Tři krabice.", ["nakup"], False)])
        self.assertEqual(notes.add_note(self.path, "další", today="2026-12-04").id, 4)
        with self.assertRaises(NoteNotFound):
            notes.get_note(self.path, 2)
        with self.assertRaises(ValueError):
            notes.add_note(self.path, "   ")

    def test_tags_search_export(self):
        self.fill()
        tags.add_tag(self.path, 1, "Práce")
        tags.remove_tag(self.path, 2, "telefon")
        self.assertEqual(tags.rename_tag(self.path, "prace", "job"), 3)
        self.assertEqual(tags.tag_counts(self.path), {"job": 3, "nakup": 1})
        self.assertEqual([n.id for n in search.search(self.path, "MLEKO krabice")], [1])
        self.assertEqual([n.id for n in search.find_by_tag(self.path, "nakup")], [1])
        self.assertEqual(export.stats(self.path), {"notes": 3, "pinned": 0, "words": 4, "tags": {"job": 3, "nakup": 1}})
        self.assertTrue(export.export_markdown(self.path).startswith("# Poznámky\n\n## 1. Koupit mléko\n_2026-12-01 #job #nakup_\n"))

    def test_broken_file(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{nejsem json")
        with self.assertRaises(StoreError):
            notes.list_notes(self.path)
        self.assertEqual(cli("--file", self.path, "list")[0], 2)

    def test_cli(self):
        f = ("--file", self.path)
        self.assertEqual(cli(*f, "add", "Koupit mléko", "--tag", "nákup", "--date", "2026-12-01"), (0, "přidáno 1\n", ""))
        self.assertEqual(cli(*f, "add", "Zavolat Evě", "--body", "kvůli smlouvě", "--date", "2026-12-02")[0], 0)
        self.assertEqual(cli(*f, "pin", 2)[0], 0)
        self.assertEqual(cli(*f, "tag", 2, "Práce")[0], 0)
        self.assertEqual(cli(*f, "list")[1], "*  2 Zavolat Evě #prace\n   1 Koupit mléko #nakup\n")
        self.assertEqual(cli(*f, "search", "smlouve")[1], "*  2 Zavolat Evě #prace\n")
        self.assertEqual(cli(*f, "stats")[1], "poznámek 2, připnutých 1, slov 2, štítků 2\n")
        self.assertEqual(cli(*f, "show", 2)[1], "Zavolat Evě\n===========\nvytvořeno: 2026-12-02, připnuto\nštítky: prace\n(2 slov) kvůli smlouvě\n")
        self.assertEqual(cli(*f, "rm", 9)[0], 2)
