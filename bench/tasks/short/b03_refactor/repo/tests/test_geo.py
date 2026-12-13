import math, os, subprocess, sys, unittest
import geo
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class T(unittest.TestCase):
    def test_public_api(self):
        self.assertEqual(sorted(geo.__all__), sorted(["Point", "distance", "midpoint", "Rect", "rect_area", "rect_contains", "bbox",
            "Circle", "circle_area", "circle_contains", "circles_overlap", "to_wkt", "from_wkt"]))
        for n in geo.__all__: self.assertTrue(hasattr(geo, n), n)
    def test_points(self):
        self.assertEqual(geo.distance(geo.Point(0, 0), geo.Point(3, 4)), 5.0)
        self.assertEqual(geo.midpoint(geo.Point(0, 0), geo.Point(2, 4)), geo.Point(1, 2))
    def test_rects(self):
        r = geo.bbox([geo.Point(1, 5), geo.Point(3, 2)])
        self.assertEqual(geo.rect_area(r), 6.0); self.assertTrue(geo.rect_contains(r, geo.Point(2, 3)))
        with self.assertRaises(ValueError): geo.bbox([])
    def test_circles(self):
        c = geo.Circle(geo.Point(0, 0), 1)
        self.assertAlmostEqual(geo.circle_area(c), math.pi)
        self.assertTrue(geo.circle_contains(c, geo.Point(1, 0)))
        self.assertFalse(geo.circles_overlap(c, geo.Circle(geo.Point(2, 0), 1)))
    def test_wkt(self):
        self.assertEqual(geo.to_wkt(geo.Point(1.5, 2)), "POINT (1.5 2)")
        self.assertEqual(geo.from_wkt("point (1 2)"), geo.Point(1, 2))
        self.assertEqual(geo.to_wkt(geo.Rect(geo.Point(0, 0), geo.Point(1, 2))), "POLYGON ((0 0, 1 0, 1 2, 0 2, 0 0))")
    def test_submodules(self):
        from geo.points import Point
        from geo.rects import Rect
        from geo.circles import Circle
        from geo.wkt import to_wkt
        self.assertIs(Point, geo.Point); self.assertIs(Rect, geo.Rect)
    def test_layout(self):
        r = subprocess.run([sys.executable, "tools/check_layout.py"], cwd=HERE, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
