import io
import os
from datetime import date
from decimal import Decimal as D

from fakt.model import Invoice, Line

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data(name):
    return os.path.join(ROOT, "data", name)


def inv(*lines, **kw):
    """Doklad z řádků (název, množství, cena[, sazba[, sleva %]])."""
    ls = [Line(l[0], D(str(l[1])), D(str(l[2])), *(l[3:4] or ["standard"]), D(str(l[4])) if len(l) > 4 else D(0))
          for l in lines]
    kw.setdefault("discount", D(0))
    return Invoice("2026-0001", date(2026, 3, 2), "Test", ls, **kw)


def cli(*argv):
    from fakt.cli import main
    out, err = io.StringIO(), io.StringIO()
    rc = main([str(a) for a in argv], out=out, err=err)
    return rc, out.getvalue(), err.getvalue()
