"""Telefonní čísla.

`normalize_phone` vrací mezinárodní tvar bez mezer: '+420123456789'.
- mezery, pomlčky, lomítka a závorky se ignorují
- předvolba '00…' je totéž co '+…'
- devítimístné číslo bez předvolby je české (+420)
- české číslo musí mít po +420 přesně 9 číslic, jiné země 7–14 číslic za '+'
- cokoli jiného → ValueError
"""
import re

_JUNK = re.compile(r"[\s\-/()]")


def normalize_phone(text):
    raw = _JUNK.sub("", str(text))
    if raw.startswith("00"):
        raw = "+" + raw[2:]
    if raw.isdigit() and len(raw) == 9:
        raw = "+420" + raw
    if not raw.startswith("+") or not raw[1:].isdigit() or not raw.isascii():
        raise ValueError(f"neplatné telefonní číslo: {text!r}")
    digits = raw[1:]
    if digits.startswith("420"):
        if len(digits) != 12:
            raise ValueError(f"české číslo musí mít 9 číslic: {text!r}")
    elif not 7 <= len(digits) <= 14 or digits.startswith("0"):
        raise ValueError(f"neplatné telefonní číslo: {text!r}")
    return raw


def format_phone(phone):
    """Čitelný tvar pro výpisy: '+420601111222' → '+420 601 111 222'; cizí čísla beze změny."""
    if phone.startswith("+420") and len(phone) == 13:
        return f"{phone[:4]} {phone[4:7]} {phone[7:10]} {phone[10:]}"
    return phone
