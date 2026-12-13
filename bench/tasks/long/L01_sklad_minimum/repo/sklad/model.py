"""Datový model skladu."""
from dataclasses import dataclass, asdict


@dataclass
class Item:
    code: str
    name: str
    qty: int = 0
    price: float = 0.0

    @property
    def value(self):
        """Hodnota zásoby položky (ks × cena), zaokrouhlená na haléře."""
        return round(self.qty * self.price, 2)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(code=d["code"], name=d["name"], qty=int(d.get("qty", 0)),
                   price=float(d.get("price", 0.0)))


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
