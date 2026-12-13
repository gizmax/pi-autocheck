"""Nové rozhraní: úložiště jako objekt + zpětná kompatibilita."""
import ast
import os
import pathlib
import unittest
import warnings

from noty import export, notes, search, store, tags
from noty.errors import NoteNotFound, StoreError
from tests.helpers import ROOT, CountingRepo, cli, seed_notes, tmpdir


def R():
    from noty import repo
    return repo


def strict(test):
    """Po dobu testu je každé DeprecationWarning chybou."""
    ctx = warnings.catch_warnings()
    ctx.__enter__()
    test.addCleanup(ctx.__exit__, None, None, None)
    warnings.simplefilter("error", DeprecationWarning)


def read_ops(target):
    return [lambda: notes.list_notes(target), lambda: notes.get_note(target, 2), lambda: tags.tag_counts(target),
            lambda: search.search(target, "prace"), lambda: search.find_by_tag(target, "prace"),
            lambda: export.export_markdown(target), lambda: export.export_json(target), lambda: export.stats(target)]


def write_ops(target):
    return [lambda: notes.add_note(target, "nová", today="2026-12-09"), lambda: notes.edit_note(target, 1, title="jinak"),
            lambda: notes.pin_note(target, 1), lambda: notes.delete_note(target, 3), lambda: tags.add_tag(target, 1, "x"),
            lambda: tags.remove_tag(target, 2, "telefon"), lambda: tags.rename_tag(target, "prace", "job")]


class Repositories(unittest.TestCase):
    def setUp(self):
        strict(self)
        self._tmp = tmpdir()
        self.addCleanup(self._tmp.cleanup)
        self.path = os.path.join(self._tmp.name, "n.json")

    def test_memory_is_isolated(self):
        source = seed_notes()
        mem = R().MemoryRepository(source)
        source[0].title = "změna zvenku"
        source.append(source[1])
        loaded = mem.load()
        loaded[0].tags.append("x")
        loaded.pop()
        self.assertEqual([n.to_dict() for n in mem.load()], [n.to_dict() for n in seed_notes()])
        saved = seed_notes()[:2]
        mem.save(saved)
        saved[0].title = "změna po uložení"
        self.assertEqual([n.title for n in mem.load()], ["Koupit mléko", "Zavolat Evě"])
        self.assertEqual(R().MemoryRepository().load(), [])

    def test_file_repository(self):
        repo = R().FileRepository(pathlib.Path(self.path))
        self.assertEqual(repo.load(), [])
        repo.save(seed_notes())
        self.assertEqual([n.to_dict() for n in R().FileRepository(self.path).load()], [n.to_dict() for n in seed_notes()])
        self.assertEqual(os.listdir(self._tmp.name), ["n.json"])
        with open(self.path, "w", encoding="utf-8") as f:
            f.write('{"notes": 5}')
        with self.assertRaises(StoreError):
            repo.load()

    def test_as_repo(self):
        mem, own = R().MemoryRepository(), CountingRepo()
        self.assertIs(R().as_repo(mem), mem)
        self.assertIs(R().as_repo(own), own)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            for path in (self.path, pathlib.Path(self.path)):
                wrapped = R().as_repo(path)
                self.assertIsInstance(wrapped, R().FileRepository)
                wrapped.save(seed_notes()[:1])
                self.assertEqual(len(R().FileRepository(self.path).load()), 1)
        for bad in (None, 42, ["n.json"], object()):
            with self.assertRaises(TypeError, msg=repr(bad)):
                notes.list_notes(bad)


class NewApi(unittest.TestCase):
    def setUp(self):
        strict(self)
        self.repo = R().MemoryRepository(seed_notes())

    def test_notes(self):
        self.assertEqual(notes.add_note(self.repo, "  Nová   věc ", tags=["Žlutá", "zluta"], today="2026-12-09").id, 6)
        notes.edit_note(self.repo, 1, title="Koupit sýr")
        notes.pin_note(self.repo, 3)
        notes.pin_note(self.repo, 2, False)
        self.assertEqual(notes.delete_note(self.repo, 5).title, "Čtení")
        self.assertEqual([(n.id, n.title, n.tags, n.pinned) for n in notes.list_notes(self.repo)],
                         [(3, "Úkoly na leden", ["prace"], True), (1, "Koupit sýr", ["nakup"], False),
                          (2, "Zavolat Evě", ["prace", "telefon"], False), (6, "Nová věc", ["zluta"], False)])
        self.assertEqual(notes.get_note(self.repo, 6).created, "2026-12-09")

    def test_tags(self):
        self.assertEqual(tags.add_tag(self.repo, 5, " Knihy ").tags, ["knihy"])
        self.assertEqual(tags.remove_tag(self.repo, 2, "telefon").tags, ["prace"])
        tags.add_tag(self.repo, 3, "job")
        self.assertEqual(tags.rename_tag(self.repo, "Práce", "job"), 2)
        self.assertEqual(tags.tag_counts(self.repo), {"job": 2, "knihy": 1, "nakup": 1})
        self.assertEqual(notes.get_note(self.repo, 3).tags, ["job"])

    def test_search(self):
        self.assertEqual([n.id for n in search.search(self.repo, "NAKUP")], [1, 3])
        self.assertEqual([n.id for n in search.search(self.repo, "nakup", tag="Práce")], [3])
        self.assertEqual([n.id for n in search.search(self.repo, "zluty kun dabelske")], [5])
        self.assertEqual([n.id for n in search.find_by_tag(self.repo, "prace")], [2, 3])
        self.assertEqual([n.id for n in search.search(self.repo, "")], [2, 1, 3, 5])

    def test_export_and_stats(self):
        self.assertEqual(export.stats(self.repo), {"notes": 4, "pinned": 1, "words": 14,
                                                   "tags": {"nakup": 1, "prace": 2, "telefon": 1}})
        md = export.export_markdown(self.repo)
        self.assertTrue(md.startswith("# Poznámky\n\n## 2. Zavolat Evě [připnuto]\n_2026-12-02 #prace #telefon_\n\n## 1. Koupit mléko\n"))
        self.assertIn('"title": "Čtení"', export.export_json(self.repo))

    def test_own_repository_class_works(self):
        own = CountingRepo(seed_notes())
        for op in read_ops(own) + write_ops(own):
            op()
        self.assertEqual([n.id for n in notes.list_notes(own)], [1, 2, 5, 6])
        self.assertEqual(tags.tag_counts(own), {"job": 1, "nakup": 1, "x": 1})


class IoDiscipline(unittest.TestCase):
    def setUp(self):
        strict(self)

    def io_of(self, own, ops):
        """(počet čtení, počet zápisů) pro každou operaci zvlášť."""
        out = []
        for op in ops:
            op()
            out.append(own.io())
        return out

    def test_reads_load_once_and_never_save(self):
        own = CountingRepo(seed_notes())
        self.assertEqual(self.io_of(own, read_ops(own)), [(1, 0)] * 8)

    def test_writes_load_once_and_save_once(self):
        own = CountingRepo(seed_notes())
        self.assertEqual(self.io_of(own, write_ops(own)), [(1, 1)] * 7)

    def test_no_change_means_no_save(self):
        own = CountingRepo(seed_notes())
        noops = [lambda: notes.edit_note(own, 1), lambda: notes.edit_note(own, 1, title="Koupit  mléko "),
                 lambda: notes.edit_note(own, 2, body=""), lambda: notes.pin_note(own, 2),
                 lambda: notes.pin_note(own, 1, False), lambda: tags.add_tag(own, 1, "Nákup"),
                 lambda: tags.remove_tag(own, 1, "prace"), lambda: tags.rename_tag(own, "neni", "nic"),
                 lambda: tags.rename_tag(own, "prace", "Práce")]
        results = [op() for op in noops]
        self.assertEqual(own.saves, 0)
        self.assertLessEqual(own.loads, len(noops))
        self.assertEqual((results[0].title, results[3].pinned, results[5].tags, results[7], results[8]),
                         ("Koupit mléko", True, ["nakup"], 0, 0))

    def test_failed_operation_does_not_save(self):
        own = CountingRepo(seed_notes())
        for op in (lambda: notes.edit_note(own, 4, title="x"), lambda: notes.delete_note(own, 4),
                   lambda: notes.pin_note(own, 4), lambda: tags.add_tag(own, 4, "x"), lambda: tags.remove_tag(own, 4, "x")):
            with self.assertRaises(NoteNotFound):
                op()
        for op in (lambda: notes.edit_note(own, 1, title="  "), lambda: notes.add_note(own, ""),
                   lambda: tags.add_tag(own, 1, "!!"), lambda: tags.rename_tag(own, "prace", "a b!")):
            with self.assertRaises(ValueError):
                op()
        self.assertEqual(own.saves, 0)
        self.assertEqual([n.to_dict() for n in own.load()], [n.to_dict() for n in seed_notes()])


class Compatibility(unittest.TestCase):
    def setUp(self):
        self._tmp = tmpdir()
        self.addCleanup(self._tmp.cleanup)
        self.path = os.path.join(self._tmp.name, "n.json")
        R().FileRepository(self.path).save(seed_notes())

    def one_warning(self, op):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            result = op()
        self.assertEqual([w.category for w in caught], [DeprecationWarning])
        self.assertEqual(os.path.abspath(caught[0].filename), os.path.abspath(__file__),
                         "varování má ukazovat na volající kód")
        return result

    def test_paths_still_work_but_warn(self):
        for i, op in enumerate(read_ops(self.path) + write_ops(pathlib.Path(self.path))):
            with self.subTest(i=i):
                self.one_warning(op)
        strict(self)
        self.assertEqual([(n.id, n.title, n.tags, n.pinned) for n in R().FileRepository(self.path).load()],
                         [(1, "jinak", ["nakup", "x"], True), (2, "Zavolat Evě", ["job"], True),
                          (5, "Čtení", [], False), (6, "nová", [], False)])

    def test_store_functions_are_deprecated_wrappers(self):
        loaded = self.one_warning(lambda: store.load_notes(self.path))
        self.assertEqual([n.id for n in loaded], [1, 2, 3, 5])
        self.one_warning(lambda: store.save_notes(self.path, loaded[:2]))
        self.assertEqual(len(R().FileRepository(self.path).load()), 2)

    def test_cli_uses_new_api(self):
        strict(self)
        f = ("--file", self.path)
        for argv in (["add", "Nová", "--tag", "x", "--date", "2026-12-09"], ["list"], ["show", 1], ["edit", 1, "--body", "b"],
                     ["pin", 1], ["unpin", 2], ["tag", 1, "y"], ["untag", 1, "y"], ["tags"], ["rename-tag", "prace", "job"],
                     ["search", "eve"], ["export"], ["export", "--format", "json"], ["stats"], ["rm", 5]):
            rc, _, err = cli(*f, *argv)
            self.assertEqual((rc, err), (0, ""), argv)
        self.assertEqual(cli(*f, "list")[1], "*  1 Koupit mléko #nakup\n   2 Zavolat Evě #job #telefon\n"
                                             "   3 Úkoly na leden #job\n   6 Nová #x\n")


class Architecture(unittest.TestCase):
    def trees(self):
        pkg = os.path.join(ROOT, "noty")
        for name in sorted(os.listdir(pkg)):
            if name.endswith(".py"):
                with open(os.path.join(pkg, name), encoding="utf-8") as f:
                    yield name, ast.parse(f.read())

    def test_files_are_opened_only_in_repo_module(self):
        offenders = [name for name, tree in self.trees() for node in ast.walk(tree)
                     if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open"]
        self.assertEqual(sorted(set(offenders)), ["repo.py"])

    def test_library_does_not_use_deprecated_store(self):
        offenders = set()
        for name, tree in self.trees():
            if name == "store.py":
                continue
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.ImportFrom):
                    names = [node.module or ""] + [a.name for a in node.names]
                elif isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.Name):
                    names = [node.id]
                elif isinstance(node, ast.Attribute):
                    names = [node.attr]
                if any(n.split(".")[-1] in ("store", "load_notes", "save_notes") for n in names):
                    offenders.add(name)
        self.assertEqual(sorted(offenders), [])
        self.assertTrue(callable(store.load_notes) and callable(store.save_notes))
