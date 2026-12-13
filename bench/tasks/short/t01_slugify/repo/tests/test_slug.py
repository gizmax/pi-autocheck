import unittest
from textutil.slug import slugify

class T(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify("Hello World"), "hello-world")
    def test_diacritics(self):
        self.assertEqual(slugify("Příliš žluťoučký kůň"), "prilis-zlutoucky-kun")
    def test_trim(self):
        self.assertEqual(slugify("  --Ahoj, světe!--  "), "ahoj-svete")
    def test_empty(self):
        self.assertEqual(slugify("!!!"), "")
    def test_numbers(self):
        self.assertEqual(slugify("Verze 2.0 (beta)"), "verze-2-0-beta")
