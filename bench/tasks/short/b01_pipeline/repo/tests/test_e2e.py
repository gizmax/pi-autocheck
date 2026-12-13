import os, subprocess, sys, unittest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECTED = "zákazník;objednávky;kusy;celkem CZK\nJan Novák;2;13;325.00\nEva Malá;2;5;330.00\nPetr Dlouhý;1;2;5.00\n"
class T(unittest.TestCase):
    def test_report(self):
        r = subprocess.run([sys.executable, "run_pipeline.py", "data/orders.log"], cwd=HERE, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        self.assertEqual(lines[0], "zákazník;objednávky;kusy;celkem CZK")
        self.assertEqual(lines[1], "Eva Malá;2;5;330.00")
        self.assertEqual(lines[2], "Jan Novák;2;13;325.00")
        self.assertEqual(lines[3], "Petr Dlouhý;1;2;5.00")
        self.assertEqual(lines[4], "CELKEM;5;20;660.00")
    def test_bad_input(self):
        r = subprocess.run([sys.executable, "run_pipeline.py", "data/bad.log"], cwd=HERE, capture_output=True, text=True)
        self.assertEqual(r.returncode, 3)
        self.assertIn("řádek 3", r.stderr)
