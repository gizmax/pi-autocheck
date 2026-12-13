import json, subprocess, sys, unittest, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def run(*args):
    return subprocess.run([sys.executable, "wc_tool.py", *args], cwd=HERE, capture_output=True, text=True)

class T(unittest.TestCase):
    def test_plain(self):
        r = run("sample/a.txt")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "2 3 14 sample/a.txt")
    def test_json(self):
        r = run("--json", "sample/a.txt", "sample/b.txt")
        self.assertEqual(r.returncode, 0)
        d = json.loads(r.stdout)
        self.assertEqual(d["files"][0], {"path": "sample/a.txt", "lines": 2, "words": 3, "chars": 14})
        self.assertEqual(d["total"], {"lines": 3, "words": 4, "chars": 16})
    def test_total_plain(self):
        r = run("--total", "sample/a.txt", "sample/b.txt")
        self.assertEqual(r.stdout.strip().splitlines()[-1], "3 4 16 total")
    def test_missing(self):
        r = run("sample/neni.txt")
        self.assertEqual(r.returncode, 2)
        self.assertIn("neni.txt", r.stderr)
