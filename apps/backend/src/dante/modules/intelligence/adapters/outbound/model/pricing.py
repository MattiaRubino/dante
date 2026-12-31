"""Frozen short-context prices shared by the UAT and evaluation compositions."""

from decimal import Decimal
from types import MappingProxyType

from dante.modules.intelligence.application.attempts import Tariff

# Standard, short context, USD per million (input, output, cached, cache write).
_SHORT_20261219 = MappingProxyType(
    {
        "luna": ("gpt-6-luna", "0.1", "0.5", "0.01", "0.125"),
        "terra": ("gpt-6.1-terra", "1", "5", "0.05", "1.25"),
        "sol": ("gpt-6.2-sol", "2", "10", "0.1", "2.5"),
        "astra": ("gpt-6.3-astra", "8", "40", "0.4", "10"),
    }
)
PRICES = _SHORT_20261219
ENDPOINT = "https://api.openai.com/v1/responses"


def _short_20261219(name: str) -> Tariff:
    _, i, o, r, w = _SHORT_20261219[name]
    return Tariff(
        "standard-short-2026-12-19-" + name,
        Decimal(i + "e-6"),
        Decimal(o + "e-6"),
        Decimal(r + "e-6"),
        Decimal(w + "e-6"),
    )


# Retired routes keep their own dated settlement source even if the live
# catalogue loses a model. Membership here never grants dispatch permission.
SHORT_20261219_BY_MODEL = MappingProxyType(
    {row[0]: (name, _short_20261219(name)) for name, row in _SHORT_20261219.items()}
)


def tariff(name: str) -> Tariff:
    return SHORT_20261219_BY_MODEL[PRICES[name][0]][1]
