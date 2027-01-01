"""Receipt authentication happens before the application opens a transaction."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid7

import pytest
from joserfc import jws, jwt
from joserfc.jwk import ECKey

from dante.modules.chat.accounting_evidence import AccountingAuthority, Grant, Purpose
from dante.modules.chat.billing import Channel
from dante.modules.intelligence.application.exposure import Kind

NOW = datetime(2027, 1, 1, tzinfo=UTC)
STAMP = int(NOW.timestamp())


def _grant(key: ECKey) -> Grant:
    public = key.as_dict(private=False)
    assert isinstance(public["x"], str)
    assert isinstance(public["y"], str)
    return Grant(
        uuid7(),
        uuid7(),
        uuid7(),
        public["x"],
        public["y"],
        Purpose.CALLBACK,
        uuid7(),
        3,
        uuid7(),
        NOW - timedelta(minutes=1),
        NOW + timedelta(minutes=1),
        uuid7(),
    )


def _receipt(grant: Grant) -> dict[str, Any]:
    return {
        "schema_id": "home-accounting-v1",
        "iss": str(grant.issuer),
        "aud": str(grant.audience),
        "source": str(grant.source),
        "purpose": grant.purpose.value,
        "generation": grant.generation,
        "recovery": str(grant.recovery),
        "iat": STAMP,
        "exp": STAMP + 60,
        "account": str(grant.account),
        "invocation": str(uuid7()),
        "attempt": str(uuid7()),
        "profile": "c" * 64,
        "ref": "receipt:01",
        "kind": "final",
        "unit": "usd_nano",
        "amount": 0,
        "previous": None,
    }


def _token(key: ECKey, grant: Grant, claims: dict[str, Any]) -> bytes:
    return jwt.encode(
        {"alg": "ES256", "kid": str(grant.kid)}, claims, key, algorithms=["ES256"]
    ).encode()


def test_only_the_appointed_source_and_receiver_can_settle_the_fact() -> None:
    key = ECKey.generate_key()
    grant = _grant(key)
    authority = AccountingAuthority(lambda: grant)
    claims = _receipt(grant)
    payload = _token(key, grant, claims)
    fact = authority.verify(Channel.CALLBACK, payload)
    assert fact
    assert fact.window
    assert fact.window.permits(NOW)
    assert not fact.window.permits(NOW - timedelta.resolution)
    assert fact.valid_until == grant.end
    assert fact.proof.nano == 0
    assert authority.verify(Channel.POLL, payload) is None
    assert authority.verify_exception(payload) is None
    assert AccountingAuthority(lambda: None).verify(Channel.CALLBACK, payload) is None
    assert authority.verify(Channel.CALLBACK, _token(ECKey.generate_key(), grant, claims)) is None
    assert (
        authority.verify(Channel.CALLBACK, _token(key, replace(grant, kid=uuid7()), claims)) is None
    )
    for invalid in [b"", b"none", b"0" * 8193, b"\xff", payload + b".", payload[:-3]]:
        assert authority.verify(Channel.CALLBACK, invalid) is None
    # Validly signed, ambiguous JSON must also fail.
    import json

    duplicate = b'{"amount":1,' + json.dumps(claims).encode()[1:]
    ambiguous = jws.serialize_compact(
        {"alg": "ES256", "typ": "JWT", "kid": str(grant.kid)}, duplicate, key, algorithms=["ES256"]
    )
    assert authority.verify(Channel.CALLBACK, ambiguous.encode()) is None
    grant = replace(grant, kid=uuid7())
    assert not fact.window.permits(NOW)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("schema_id", "future"),
        ("iss", str(uuid7())),
        ("aud", str(uuid7())),
        ("source", str(uuid7())),
        ("generation", 4),
        ("generation", True),
        ("recovery", None),
        ("purpose", "exception"),
        ("iat", STAMP - 61),
        ("exp", STAMP + 61),
        ("exp", STAMP),
        ("exp", 10**35),
        ("profile", "unknown"),
        ("account", ""),
        ("account", str(uuid7())),
        ("attempt", str(uuid7()) + "a"),
        ("invocation", None),
        ("amount", -1),
        ("amount", True),
        ("amount", "1"),
        ("amount", 2**63),
        ("amount", 0.5),
        ("unit", "USD"),
        ("ref", ""),
        ("ref", "decision:" + "d" * 64),
        ("kind", "unknown"),
        ("kind", "increment"),
        ("previous", "older"),
        ("extra", "reopen"),
    ],
)
def test_even_a_signed_inconsistent_receipt_is_refused(field: str, value: object) -> None:
    key = ECKey.generate_key()
    grant = _grant(key)
    authority = AccountingAuthority(lambda: grant)
    claims = _receipt(grant)
    claims[field] = value
    assert authority.verify(Channel.CALLBACK, _token(key, grant, claims)) is None


@pytest.mark.parametrize("channel", list(Channel))
@pytest.mark.parametrize("kind", [Kind.FINAL, Kind.PARTIAL, Kind.INCREMENT, Kind.SUBSTITUTE])
def test_receipt_identity_survives_channel_and_explicit_correction(
    channel: Channel, kind: Kind
) -> None:
    key = ECKey.generate_key()
    grant = replace(_grant(key), purpose=Purpose(channel.value))
    claims = _receipt(grant)
    previous = "prior" if kind in (Kind.INCREMENT, Kind.SUBSTITUTE) else None
    claims.update(kind=kind.value, previous=previous)
    fact = AccountingAuthority(lambda: grant).verify(channel, _token(key, grant, claims))
    assert fact
    assert fact.proof.kind is kind
    assert fact.proof.previous == previous
    assert fact.proof.identity == (str(grant.source), claims["account"], claims["ref"])


def test_quarantine_transfer_requires_explicit_later_scope_for_a_receipt() -> None:
    from dante.modules.chat.charge_recovery import Quarantine

    key = ECKey.generate_key()
    original = _grant(key)
    assert original.recovery
    target = Quarantine(uuid7(), original.generation + 1)
    for invalid in (
        Quarantine(original.recovery, target.generation),
        Quarantine(target.recovery, original.generation),
        Quarantine(target.recovery, original.generation - 1),
    ):
        with pytest.raises(ValueError, match="invalid_receiving_generation"):
            replace(original, receive_into=invalid)
    for role in (Purpose.EXCEPTION, Purpose.INVENTORY, Purpose.RELEASE):
        with pytest.raises(ValueError, match="invalid_receiving_generation"):
            replace(
                original,
                purpose=role,
                account=original.account if role is Purpose.EXCEPTION else None,
                receive_into=target,
            )
    with pytest.raises(ValueError, match="invalid_account_scope"):
        replace(original, account=None)
    with pytest.raises(ValueError, match="invalid_inventory_scope"):
        replace(original, purpose=Purpose.RELEASE)
    with pytest.raises(ValueError, match="invalid_inventory_scope"):
        replace(original, purpose=Purpose.INVENTORY, account=None, generation=0, recovery=None)


def test_accounting_authority_distinguishes_repeated_hours_on_recheck() -> None:
    from zoneinfo import ZoneInfo

    key = ECKey.generate_key()
    original = _grant(key)
    start = datetime(2026, 10, 25, 2, 10, tzinfo=ZoneInfo("Europe/Rome"))
    end = start + timedelta(hours=2)
    first = replace(original, start=start, end=end)
    live = first
    authority = AccountingAuthority(lambda: live)
    stamp = int(start.timestamp())
    body = {**_receipt(first), "iat": stamp, "exp": stamp + 60}
    payload = _token(key, first, body)
    fact = authority.verify(Channel.CALLBACK, payload)
    assert fact
    assert fact.window
    assert fact.window.permits(start.astimezone(UTC))
    live = replace(first, start=start.replace(fold=1))
    assert not fact.window.permits(start.astimezone(UTC))
    assert authority.verify(Channel.CALLBACK, payload) is None
    same_clock = replace(first, end=start.replace(fold=1))
    assert same_clock.end - same_clock.start == timedelta(hours=1)
    with pytest.raises(ValueError, match="invalid_accounting_grant"):
        replace(first, start=start.replace(fold=1), end=start + timedelta(minutes=1))
