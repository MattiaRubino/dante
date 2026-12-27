"""Deployment-owned receipt keys. No shared or generated fallback secrets."""

import base64
import binascii
import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from pydantic import SecretStr

RECEIPT_KEYS = "dante.memory.receipt_keys"


@dataclass(frozen=True, slots=True, repr=False)
class ReceiptKeys:
    active: str
    keys: Mapping[str, bytes]

    @classmethod
    def parse(cls, raw: SecretStr) -> ReceiptKeys:
        keys: dict[str, bytes] = {}
        for item in raw.get_secret_value().split(","):
            label, _, encoded = item.partition(":")
            if (
                not re.fullmatch(r"[0-9]{9}", label)
                or label in keys
                or not re.fullmatch(r"[A-Za-z0-9_-]{43}", encoded)
            ):
                raise ValueError("invalid memory receipt key configuration")
            try:
                key = base64.urlsafe_b64decode(encoded + "=")
            except binascii.Error:
                raise ValueError("invalid memory receipt key material") from None
            if (
                base64.urlsafe_b64encode(key)[:-1].decode("ascii") != encoded
                or key in keys.values()
            ):
                raise ValueError("invalid or reused memory receipt key")
            keys[label] = key
        return cls(next(iter(keys)), MappingProxyType(keys))
