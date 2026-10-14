from intelligence.exceptions import AIUnavailable

from .provider import get_provider


def embed_text(text):
    cleaned = (text or "").strip()
    if not cleaned:
        raise AIUnavailable("Texte vide.")
    return get_provider().embed(cleaned[:2000])
