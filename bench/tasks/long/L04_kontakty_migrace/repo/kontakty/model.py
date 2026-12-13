"""Datový model – odpovídá textovému formátu 1."""
from dataclasses import dataclass, field


@dataclass
class Contact:
    id: int
    name: str
    email: str = ""
    phone: str = ""
    tags: list = field(default_factory=list)
    born: str = ""                               # 'RRRRMMDD' nebo prázdné

    def to_record(self):
        return {"id": str(self.id), "name": self.name, "email": self.email, "phone": self.phone,
                "tags": ",".join(self.tags), "born": self.born}

    @classmethod
    def from_record(cls, rec):
        return cls(id=int(rec["id"]), name=rec["name"], email=rec["email"], phone=rec["phone"],
                   tags=[t.strip() for t in rec["tags"].split(",") if t.strip()], born=rec["born"])
