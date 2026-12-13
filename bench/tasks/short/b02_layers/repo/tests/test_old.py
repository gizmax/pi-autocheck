import os, tempfile, unittest
from todo.service import TodoService
class T(unittest.TestCase):
    def test_basic(self):
        s = TodoService(os.path.join(tempfile.mkdtemp(), "t.db"))
        t = s.add("  koupit mléko "); self.assertEqual(t.title, "koupit mléko")
        s.done(t.id); self.assertEqual(s.list(only_open=True), [])
        with self.assertRaises(KeyError): s.done(99)
        with self.assertRaises(ValueError): s.add("   ")
