class KontaktyError(Exception):
    """Základ chyb aplikace."""


class FormatError(KontaktyError):
    """Soubor s adresářem nemá očekávanou podobu."""


class NotFound(KontaktyError):
    def __init__(self, contact_id):
        super().__init__(f"kontakt {contact_id} neexistuje")
        self.contact_id = contact_id
