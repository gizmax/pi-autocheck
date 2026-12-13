import io, json, os, sqlite3, tempfile, unittest, contextlib
from todo import storage, cli
from todo.model import Task
from todo.service import TodoService
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def run(db, *argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try: rc = cli.main(["--db", db, *argv])
        except SystemExit as e: rc = e.code
    return rc, out.getvalue(), err.getvalue()

class T(unittest.TestCase):
    def setUp(self):
        self.db = os.path.join(tempfile.mkdtemp(), "t.db")
    def test_model_default(self):
        self.assertEqual(Task(1, "a").priority, 2)
        self.assertEqual(Task(1, "a", priority=1).to_dict(), {"id": 1, "title": "a", "done": False, "priority": 1})
    def test_service(self):
        s = TodoService(self.db)
        s.add("nízká", priority=3); s.add("vysoká", priority=1); s.add("běžná")
        self.assertEqual([t.title for t in s.list()], ["vysoká", "běžná", "nízká"])
        with self.assertRaises(ValueError): s.add("x", priority=4)
        with self.assertRaises(ValueError): s.add("x", priority=0)
    def test_same_priority_by_id(self):
        s = TodoService(self.db); s.add("a"); s.add("b")
        self.assertEqual([t.title for t in s.list()], ["a", "b"])
    def test_cli(self):
        self.assertEqual(run(self.db, "add", "běžný")[0], 0)
        self.assertEqual(run(self.db, "add", "--priority", "1", "hoří")[0], 0)
        rc, out, _ = run(self.db, "list")
        self.assertEqual(out.splitlines(), ["[ ] 2 !1 hoří", "[ ] 1 !2 běžný"])
        rc, out, _ = run(self.db, "list", "--json")
        self.assertEqual(json.loads(out)[0], {"id": 2, "title": "hoří", "done": False, "priority": 1})
        rc, _, err = run(self.db, "add", "--priority", "9", "x")
        self.assertEqual(rc, 2)
    def test_migration_from_v1(self):
        con = sqlite3.connect(self.db)
        con.execute("CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT)"); con.execute("INSERT INTO meta VALUES ('schema','1')")
        con.execute("CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0)")
        con.execute("INSERT INTO tasks (title, done) VALUES ('starý', 1)"); con.commit(); con.close()
        con = storage.connect(self.db)
        self.assertEqual(storage.schema_version(con), 2)
        t = storage.all_tasks(con)[0]
        self.assertEqual((t.title, t.done, t.priority), ("starý", True, 2))
        con.close(); con = storage.connect(self.db)      # druhé otevření nesmí spadnout
        self.assertEqual(storage.schema_version(con), 2)
    def test_docs(self):
        self.assertIn("--priority", open(os.path.join(HERE, "docs/CLI.md"), encoding="utf-8").read())
        ch = open(os.path.join(HERE, "CHANGELOG.md"), encoding="utf-8").read()
        self.assertIn("## 1.1.0", ch); self.assertLess(ch.index("## 1.1.0"), ch.index("## 1.0.0"))
