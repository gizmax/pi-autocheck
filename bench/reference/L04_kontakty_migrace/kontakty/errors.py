class KontaktyError(Exception):
    """Základ chyb aplikace."""


class FormatError(KontaktyError):
    """Soubor s adresářem nemá očekávanou podobu."""


class NeedsMigration(FormatError):
    """Soubor je ve starém textovém formátu 1 a je potřeba ho nejdřív převést příkazem migrate."""


class NotFound(KontaktyError):
    def __init__(self, contact_id):
        super().__init__(f"kontakt {contact_id} neexistuje")
        self.contact_id = contact_id
