import os, subprocess, unittest, shutil, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class T(unittest.TestCase):
    def test_exec_bit(self):
        self.assertTrue(os.access(os.path.join(HERE, "report.sh"), os.X_OK))
    def test_output(self):
        r = subprocess.run(["./report.sh", "logs"], cwd=HERE, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip().splitlines(), ["app-2026-12-10.log ERROR=2 WARN=1", "app-2026-12-11.log ERROR=1 WARN=0", "TOTAL ERROR=3 WARN=1", "TOP db timeout (2)"])
    def test_no_dir(self):
        r = subprocess.run(["./report.sh", "neni"], cwd=HERE, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
    def test_clean(self):
        d = tempfile.mkdtemp(); shutil.copytree(os.path.join(HERE, "logs"), os.path.join(d, "logs"))
        if not os.path.exists(os.path.join(d, "logs/old.tmp")): open(os.path.join(d, "logs/old.tmp"), "w").write("x")
        r = subprocess.run([os.path.join(HERE, "report.sh"), "--clean", os.path.join(d, "logs")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(d, "logs/old.tmp")))
        self.assertTrue(os.path.exists(os.path.join(d, "logs/keep.txt")))
        self.assertTrue(os.path.exists(os.path.join(d, "logs/app-2026-12-10.log")))
