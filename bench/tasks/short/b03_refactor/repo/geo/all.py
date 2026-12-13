"""Všechno v jednom souboru. Úkol: rozdělit (viz ticket)."""
import math

__all__ = ["Point", "distance", "midpoint", "Rect", "rect_area", "rect_contains", "bbox", "Circle", "circle_area",
           "circle_contains", "circles_overlap", "to_wkt", "from_wkt"]

class Point:
    def __init__(self, x, y):
        self.x = float(x); self.y = float(y)
    def __eq__(self, o):
        return isinstance(o, Point) and (self.x, self.y) == (o.x, o.y)
    def __repr__(self):
        return f"Point({self.x:g}, {self.y:g})"

def distance(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)

def midpoint(a, b):
    return Point((a.x + b.x) / 2, (a.y + b.y) / 2)

class Rect:
    def __init__(self, p1, p2):
        self.min = Point(min(p1.x, p2.x), min(p1.y, p2.y))
        self.max = Point(max(p1.x, p2.x), max(p1.y, p2.y))

def rect_area(r):
    return (r.max.x - r.min.x) * (r.max.y - r.min.y)

def rect_contains(r, p):
    return r.min.x <= p.x <= r.max.x and r.min.y <= p.y <= r.max.y

def bbox(points):
    pts = list(points)
    if not pts:
        raise ValueError("žádné body")
    return Rect(Point(min(p.x for p in pts), min(p.y for p in pts)), Point(max(p.x for p in pts), max(p.y for p in pts)))

class Circle:
    def __init__(self, center, r):
        if r < 0:
            raise ValueError("záporný poloměr")
        self.center = center; self.r = float(r)

def circle_area(c):
    return math.pi * c.r ** 2

def circle_contains(c, p):
    return distance(c.center, p) <= c.r

def circles_overlap(a, b):
    return distance(a.center, b.center) < a.r + b.r

def to_wkt(obj):
    if isinstance(obj, Point):
        return f"POINT ({obj.x:g} {obj.y:g})"
    if isinstance(obj, Rect):
        a, b = obj.min, obj.max
        return f"POLYGON (({a.x:g} {a.y:g}, {b.x:g} {a.y:g}, {b.x:g} {b.y:g}, {a.x:g} {b.y:g}, {a.x:g} {a.y:g}))"
    raise TypeError(type(obj).__name__)

def from_wkt(s):
    s = s.strip()
    if s.upper().startswith("POINT"):
        x, y = s[s.index("(") + 1:s.rindex(")")].split()
        return Point(x, y)
    raise ValueError("nepodporované WKT")
