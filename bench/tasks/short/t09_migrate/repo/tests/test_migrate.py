import json, os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class T(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.r = subprocess.run([sys.executable, "migrate.py", "data/v1", self.out], cwd=HERE, capture_output=True, text=True)
    def j(self, n): return json.load(open(os.path.join(self.out, n), encoding="utf-8"))
    def test_rc(self): self.assertEqual(self.r.returncode, 0, self.r.stderr)
    def test_users(self):
        u = self.j("users.json")
        self.assertEqual(u[0], {"id": 1, "first_name": "Jan", "last_name": "Novák", "email": "jan@example.cz", "tags": ["admin", "dev"]})
        self.assertEqual(u[1]["last_name"], ""); self.assertEqual(u[1]["tags"], [])
        self.assertEqual((u[2]["first_name"], u[2]["last_name"], u[2]["email"]), ("Petr", "Malý", None))
    def test_orders(self):
        o = self.j("orders.json")
        self.assertEqual(o, [{"id": 10, "user_id": 1, "total": 120.5, "paid": True}, {"id": 11, "user_id": 3, "total": 80.0, "paid": False}])
        self.assertEqual(self.j("rejected.json"), [12])
    def test_utf8(self):
        self.assertIn("Novák", open(os.path.join(self.out, "users.json"), encoding="utf-8").read())
    def test_missing_dir(self):
        r = subprocess.run([sys.executable, "migrate.py", "data/neni", self.out], cwd=HERE, capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
