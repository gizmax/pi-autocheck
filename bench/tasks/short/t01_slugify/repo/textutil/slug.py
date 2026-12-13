import re

def slugify(text):
    """Vrátí URL slug: malá písmena, bez diakritiky, slova oddělená pomlčkou."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text
