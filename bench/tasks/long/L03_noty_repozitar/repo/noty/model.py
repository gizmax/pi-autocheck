"""Datový model."""
from dataclasses import dataclass, field


@dataclass
class Note:
    id: int
    title: str
    body: str = ""
    tags: list = field(default_factory=list)   # normalizované, seřazené, bez duplicit
    created: str = ""                           # ISO datum
    pinned: bool = False

    def to_dict(self):
        return {"id": self.id, "title": self.title, "body": self.body, "tags": list(self.tags),
                "created": self.created, "pinned": self.pinned}

    @classmethod
    def from_dict(cls, d):
        return cls(id=int(d["id"]), title=d["title"], body=d.get("body", ""), tags=list(d.get("tags", [])),
                   created=d.get("created", ""), pinned=bool(d.get("pinned", False)))

    def copy(self):
        return Note.from_dict(self.to_dict())
