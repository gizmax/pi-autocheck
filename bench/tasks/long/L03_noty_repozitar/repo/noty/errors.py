class NotyError(Exception):
    """Základ chyb aplikace; CLI je převádí na návratový kód 2."""


class NoteNotFound(NotyError):
    def __init__(self, note_id):
        super().__init__(f"poznámka {note_id} neexistuje")
        self.note_id = note_id


class StoreError(NotyError):
    """Soubor s poznámkami nejde přečíst."""
