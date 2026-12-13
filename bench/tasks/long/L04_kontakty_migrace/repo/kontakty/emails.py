"""E-mailové adresy: `normalize_email` ořízne mezery, převede na malá písmena a zkontroluje tvar."""
import re

EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$")


def normalize_email(text):
    email = str(text).strip().lower()
    if not EMAIL_RE.match(email) or ".." in email:
        raise ValueError(f"neplatný e-mail: {text!r}")
    return email
