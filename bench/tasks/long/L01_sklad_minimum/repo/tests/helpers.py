"""Pomůcky testů: dočasný adresář uvnitř repa a spuštění CLI v procesu."""
import io
import os
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tmpdir():
    return tempfile.TemporaryDirectory(prefix=".tmp_test_", dir=ROOT)


def cli(*argv):
    """Vrací (návratový kód, stdout, stderr)."""
    from sklad.cli import main
    out, err = io.StringIO(), io.StringIO()
    rc = main([str(a) for a in argv], out=out, err=err)
    return rc, out.getvalue(), err.getvalue()
