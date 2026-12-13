import json, os, tempfile, unittest
from app import config, defaults
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class T(unittest.TestCase):
    def test_default(self):
        self.assertEqual(defaults.DEFAULTS["timeout_s"], 30)
        self.assertEqual(config.load(env={})["timeout_s"], 30)
    def test_env(self):
        self.assertEqual(config.load(env={"APP_TIMEOUT_S": "5"})["timeout_s"], 5)
    def test_env_invalid(self):
        with self.assertRaises(ValueError):
            config.load(env={"APP_TIMEOUT_S": "0"})
        with self.assertRaises(ValueError):
            config.load(env={"APP_TIMEOUT_S": "abc"})
    def test_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"timeout_s": 12}, f)
        self.assertEqual(config.load(f.name, env={})["timeout_s"], 12)
    def test_docs_and_example(self):
        self.assertIn("| timeout_s | 30 | APP_TIMEOUT_S |", open(os.path.join(HERE, "docs/CONFIG.md"), encoding="utf-8").read())
        self.assertEqual(json.load(open(os.path.join(HERE, "config.example.json")))["timeout_s"], 30)
    def test_old_keys(self):
        self.assertEqual(config.load(env={"APP_PORT": "1"})["port"], 1)
