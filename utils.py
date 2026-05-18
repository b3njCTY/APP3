import unicodedata


def normalize(text):
    """Normalise un texte (accents, casse, espaces)."""
    text = text.strip().lower()
    text = unicodedata.normalize('NFD', text)
    text = ''.join(ch for ch in text if unicodedata.category(ch) != 'Mn')
    return ' '.join(text.split())


def format_seconds(total_seconds):
    """Affiche un temps en minutes/secondes."""
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes} min {seconds:02d} s"
