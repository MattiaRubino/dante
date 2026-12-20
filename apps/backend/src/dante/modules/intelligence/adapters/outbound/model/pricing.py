"""Frozen short-context prices shared by the UAT and evaluation compositions."""

from decimal import Decimal

from dante.modules.intelligence.application.attempts import Tariff

# Standard, short context, USD per million (input, output, cached, cache write).
PRICES = {
    "luna": ("gpt-6-luna", "0.1", "0.5", "0.01", "0.125"),
    "terra": ("gpt-6.1-terra", "1", "5", "0.05", "1.25"),
    "sol": ("gpt-6.2-sol", "2", "10", "0.1", "2.5"),
    "astra": ("gpt-6.3-astra", "8", "40", "0.4", "10"),
}
ENDPOINT = "https://api.openai.com/v1/responses"


def tariff(name: str) -> Tariff:
    _, i, o, r, w = PRICES[name]
    return Tariff(
        "standard-short-2026-12-19-" + name,
        Decimal(i) / 1000000,
        Decimal(o) / 1000000,
        Decimal(r) / 1000000,
        Decimal(w) / 1000000,
    )
