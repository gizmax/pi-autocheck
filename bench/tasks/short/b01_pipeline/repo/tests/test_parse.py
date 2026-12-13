import unittest
from pipe.parse import parse_lines, ParseError
class T(unittest.TestCase):
    def test_lineno_is_1_based(self):
        with self.assertRaises(ParseError) as c:
            parse_lines(["a;b;c;1;1.0;CZK\n", "# k\n", "a;b;c;dva;1.0;CZK\n"])
        self.assertEqual(c.exception.lineno, 3)
    def test_decimal_comma(self):
        self.assertEqual(parse_lines(["d;c;i;1;2,50;CZK"])[0]["price"], 2.5)
    def test_fields(self):
        with self.assertRaises(ParseError):
            parse_lines(["a;b;c"])
