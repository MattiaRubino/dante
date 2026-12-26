"""Comparison keys only. Keep the original display title and native identity."""

from unicodedata import normalize


def title_key(value: str) -> str:
    """Canonical equivalence and full case folding, without removing diacritics."""
    return normalize("NFC", normalize("NFC", value).casefold())
