"""Práce s textem: štítky, porovnávání bez diakritiky, úryvky."""
import re
import unicodedata

TAG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def fold(text):
    """Malá písmena bez diakritiky – pro hledání."""
    decomposed = unicodedata.normalize("NFD", str(text).lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def normalize_tag(tag):
    """' Práce ' → 'prace'; mezery uvnitř → pomlčka; neplatný štítek → ValueError."""
    tag = "-".join(fold(tag).lstrip("#").split())
    if not TAG_RE.match(tag):
        raise ValueError(f"neplatný štítek: {tag!r}")
    return tag


def normalize_tags(tags):
    return sorted({normalize_tag(t) for t in tags})


def snippet(text, width=40):
    """První řádek textu zkrácený na `width` znaků."""
    first = str(text).strip().splitlines()[0] if str(text).strip() else ""
    return first if len(first) <= width else first[: width - 1].rstrip() + "…"


def word_count(text):
    return len(str(text).split())
