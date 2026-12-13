"""Výjimky skladu. Všechny dědí ze SkladError, CLI je převádí na návratový kód 2."""


class SkladError(Exception):
    """Základ všech chyb skladu."""


class ParseError(SkladError):
    """Vadný řádek importu; `lineno` je číslo řádku počítané od 1."""

    def __init__(self, lineno, msg):
        super().__init__(f"řádek {lineno}: {msg}")
        self.lineno = lineno


class ValidationError(SkladError):
    """Neplatná hodnota (kód, počet kusů, cena…)."""


class NotFound(SkladError):
    """Položka s daným kódem neexistuje."""


class StorageError(SkladError):
    """Soubor skladu nejde přečíst nebo má neznámou verzi."""
