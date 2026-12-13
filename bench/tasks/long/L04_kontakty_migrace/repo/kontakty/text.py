"""Drobné textové pomůcky."""
import unicodedata


def fold(text):
    """Malá písmena bez diakritiky – pro porovnávání a řazení."""
    decomposed = unicodedata.normalize("NFD", str(text).casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def squeeze(text):
    """Ořízne okraje a sloučí vícenásobné mezery."""
    return " ".join(str(text).split())


def digits(text):
    return "".join(ch for ch in str(text) if ch.isdigit())
