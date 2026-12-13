import unittest
from cache import LRUCache
class Clock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t
class T(unittest.TestCase):
    def test_lru(self):
        c = LRUCache(2)
        c.put("a", 1); c.put("b", 2)
        self.assertEqual(c.get("a"), 1)
        c.put("c", 3)
        self.assertIsNone(c.get("b"))
        self.assertEqual(c.get("a"), 1); self.assertEqual(c.get("c"), 3)
        self.assertEqual(len(c), 2)
    def test_update(self):
        c = LRUCache(2)
        c.put("a", 1); c.put("b", 2); c.put("a", 10); c.put("c", 3)
        self.assertEqual(c.get("a"), 10); self.assertIsNone(c.get("b"))
    def test_ttl(self):
        k = Clock(); c = LRUCache(2, ttl=10, clock=k)
        c.put("a", 1); k.t = 9.9
        self.assertEqual(c.get("a"), 1)
        k.t = 10.0
        self.assertIsNone(c.get("a"))
        self.assertEqual(len(c), 0)
    def test_default(self):
        c = LRUCache(1)
        self.assertEqual(c.get("x", "nic"), "nic")
    def test_capacity(self):
        with self.assertRaises(ValueError):
            LRUCache(0)
    def test_stats(self):
        c = LRUCache(1); c.put("a", 1); c.get("a"); c.get("b"); c.put("b", 2)
        self.assertEqual(c.stats(), {"hits": 1, "misses": 1, "evictions": 1})
