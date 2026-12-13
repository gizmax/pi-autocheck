"""Pomůcky testů."""
import io
import os
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tmpdir():
    return tempfile.TemporaryDirectory(prefix=".tmp_test_", dir=ROOT)


def cli(*argv):
    from noty.cli import main
    out, err = io.StringIO(), io.StringIO()
    rc = main([str(a) for a in argv], out=out, err=err)
    return rc, out.getvalue(), err.getvalue()


def seed_notes():
    from noty.model import Note
    return [Note(1, "Koupit mléko", "Dvě krabice polotučného.\nA máslo.", ["nakup"], "2026-12-01"),
            Note(2, "Zavolat Evě", "", ["prace", "telefon"], "2026-12-02", True),
            Note(3, "Úkoly na leden", "revize smlouvy, nákup židlí", ["prace"], "2026-12-03"),
            Note(5, "Čtení", "Žlutý kůň úpěl ďábelské ódy", [], "2026-12-05")]


class CountingRepo:
    """Vlastní úložiště testů – záměrně nedědí z ničeho v balíku noty. Počítá čtení a zápisy."""

    def __init__(self, notes=()):
        self._data = [n.to_dict() for n in notes]
        self.loads = 0
        self.saves = 0

    def load(self):
        from noty.model import Note
        self.loads += 1
        return [Note.from_dict(d) for d in self._data]

    def save(self, notes):
        self.saves += 1
        self._data = [n.to_dict() for n in notes]

    def io(self):
        counts = (self.loads, self.saves)
        self.loads = self.saves = 0
        return counts
