import os, unittest
from agg import aggregate
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class T(unittest.TestCase):
    def test_all(self):
        r = aggregate(os.path.join(HERE, "data/in.csv"))
        self.assertEqual(r["skipped"], 2)
        self.assertEqual(r["rows"], 4)
        self.assertEqual(r["by_category"]["jidlo"]["CZK"], 20.0)
        self.assertEqual(r["by_category"]["doprava"], {"EUR": 3.0})
        self.assertAlmostEqual(r["by_category"]["jidlo"]["EUR"], 1.0, places=1)
    def test_empty(self):
        p = os.path.join(HERE, "data/empty.csv")
        open(p, "w").write("datum,kategorie,castka,mena\n")
        self.assertEqual(aggregate(p), {"by_category": {}, "skipped": 0, "rows": 0})
