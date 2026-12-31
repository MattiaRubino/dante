"""Local classification of explicit authentication material, without extracting values."""

import re
from unicodedata import category, normalize

# Match field boundaries, including prefixed configuration names and quoted JSON keys.
# Never infer a credential from a bare opaque ID, an email or a mention of the field.
_FIELD = re.compile(
    r"(?<![^\W_])(?:api[ _-]?key|chiave[ _-]?(?:api|di accesso)|"
    r"(?:access|refresh|auth|id|session|bearer)[ _-]?token|"
    r"(?:client|api|signing)[ _-]?secret|private[ _-]?key|"
    r"authorization|cookie|csrf|password|passwd|pepper|secret|token|verifier)"
    r"""["']?\s*(?:[:=]|%3[ad])\s*["']?[^\s"',;}\]]""",
    re.IGNORECASE,
)
_SERVICE_KEY = re.compile(r"(?<![\w-])sk-(?:proj-|svcacct-)?[a-zA-Z0-9_-]{32,}(?![\w-])")
_AUTH = re.compile(
    r"\bbearer\s+[a-z0-9._~+/=-]{8,}|\bbasic\s+[a-z0-9+/]{8,}={1,2}(?!\w)",
    re.IGNORECASE,
)
_SIGNED = re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b")
_USERINFO = re.compile(r"://[^\s/:@?#]+:[^\s/@?#]+@")
_PRIVATE_KEY = re.compile(r"-----BEGIN (?:[A-Z0-9-]+ )*PRIVATE KEY-----", re.IGNORECASE)


def credential_material(value: str | None) -> bool:
    """A positive decision excludes the entire field. No retained text or secret lookup."""
    if not value:
        return False
    if not value.isascii():
        value = "".join(c for c in normalize("NFKC", value) if category(c) != "Cf")
    return bool(
        ((":" in value or "=" in value or "%" in value) and _FIELD.search(value))
        or ("@" in value and _USERINFO.search(value))
        or ("eyJ" in value and _SIGNED.search(value))
        or ("sk-" in value and _SERVICE_KEY.search(value))
        or ("-----" in value and _PRIVATE_KEY.search(value))
        or _AUTH.search(value)
    )
