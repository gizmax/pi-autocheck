"""Datový model skladu."""
from dataclasses import dataclass, asdict

DEFAULT_CATEGORY = "ostatni"


@dataclass
class Item:
    code: str
    name: str
    qty: int = 0
    price: float = 0.0
    min_qty: int = 0
    category: str = DEFAULT_CATEGORY

    @property
    def value(self):
        """Hodnota zásoby položky (ks × cena), zaokrouhlená na haléře."""
        return round(self.qty * self.price, 2)

    @property
    def deficit(self):
        """Kolik kusů chybí do minima (0, když nic nechybí)."""
        return max(0, self.min_qty - self.qty)

    @property
    def is_low(self):
        return self.qty < self.min_qty

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(code=d["code"], name=d["name"], qty=int(d.get("qty", 0)),
                   price=float(d.get("price", 0.0)), min_qty=int(d.get("min_qty", 0)),
                   category=d.get("category") or DEFAULT_CATEGORY)


@dataclass
class Movement:
    """Pohyb na skladě: kladná delta = příjem, záporná = výdej."""
    code: str
    delta: int
    note: str = ""

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(code=d["code"], delta=int(d["delta"]), note=d.get("note", ""))
