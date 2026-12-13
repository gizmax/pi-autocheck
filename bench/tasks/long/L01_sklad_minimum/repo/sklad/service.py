"""Operace nad skladem. Každá změna se hned ukládá."""
from . import storage, validate
from .errors import NotFound, ValidationError
from .model import Item, Movement
from .parser import parse_records


class Inventory:
    def __init__(self, path):
        self.path = path
        self.items, self.movements = storage.load(path)

    def _save(self):
        storage.save(self.path, self.items, self.movements)

    # ── čtení ──
    def get(self, code):
        code = str(code).strip().upper()
        if code not in self.items:
            raise NotFound(f"neznámá položka {code}")
        return self.items[code]

    def all(self):
        """Položky seřazené podle kódu."""
        return [self.items[c] for c in sorted(self.items)]

    def total_value(self):
        return round(sum(it.value for it in self.items.values()), 2)

    # ── změny ──
    def add_item(self, code, name, qty=0, price=0.0):
        code = validate.check_code(code)
        if code in self.items:
            raise ValidationError(f"položka {code} už existuje")
        item = Item(code, validate.check_name(name), validate.check_qty(qty), validate.check_price(price))
        self.items[code] = item
        self._save()
        return item

    def _move(self, code, delta, note):
        item = self.get(code)
        if item.qty + delta < 0:
            raise ValidationError(f"nedostatek kusů {item.code}: na skladě {item.qty}, požadováno {-delta}")
        item.qty += delta
        self.movements.append(Movement(item.code, delta, note))
        self._save()
        return item

    def receive(self, code, n, note=""):
        if validate.check_qty(n) == 0:
            raise ValidationError("počet kusů musí být kladný")
        return self._move(code, n, note)

    def issue(self, code, n, note=""):
        if validate.check_qty(n) == 0:
            raise ValidationError("počet kusů musí být kladný")
        return self._move(code, -n, note)

    def import_lines(self, lines):
        """Naimportuje řádky (viz parser). Vrací (přidáno, aktualizováno).

        Existující položka: kusy se přičtou, název a cena se přepíšou.
        Vadný vstup nic nezmění."""
        records = parse_records(lines)
        added = updated = 0
        for rec in records:
            item = self.items.get(rec["code"])
            if item is None:
                self.items[rec["code"]] = Item(**rec)
                added += 1
            else:
                item.qty += rec["qty"]
                item.name, item.price = rec["name"], rec["price"]
                updated += 1
            if rec["qty"]:
                self.movements.append(Movement(rec["code"], rec["qty"], "import"))
        self._save()
        return added, updated
