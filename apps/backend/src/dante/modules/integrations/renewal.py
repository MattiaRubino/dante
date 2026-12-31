"""One durable rotation per connection. Only reconcile an uncertain result by reference."""

import asyncio
from datetime import datetime, timedelta
from time import monotonic
from uuid import uuid7

from pydantic import ValidationError

from dante.modules.intelligence.contracts.connector import Profile, Verb
from dante.modules.intelligence.ports.connector import PermanentFormatError
from dante.modules.watches.authority import WorkError

from .credentials import TERMINAL, Access, Claim, Outcome, Rotation, binding, check_live, manager
from .journal import Hub, Transaction
from .mirror import clear_connection


def _claim(hub: Hub, tx: Transaction, profile: Profile) -> Claim:
    grant = hub.grant
    if grant.credential_ref is None:
        raise WorkError("access_manager_required")
    return Claim(
        ref=uuid7(),
        connection=tx.connection,
        generation=hub.scope.link.generation,
        history=tx.fence.history,
        epoch=tx.fence.epoch,
        execution_generation=tx.fence.generation,
        credential_ref=grant.credential_ref,
        recipient=grant.recipient,
        grant=grant.ref,
        verb=profile.verb,
        max_checks=profile.max_checks,
        scope_digest=binding(grant),
        started=tx.at,
        deadline=min(
            grant.expires,
            tx.fence.valid_until,
            tx.epoch_end,
            tx.at + timedelta(seconds=profile.lifetime_seconds),
        ),
    )


def _protect(hub: Hub, tx: Transaction, profile: Profile, claim: Claim) -> None:
    def valid(at: datetime) -> None:
        if not claim.started <= at < claim.deadline:
            raise WorkError("renewal_expired")
        if hub.resolve(profile.verb, at) != profile:
            raise WorkError("stale_connection")

    valid(tx.at)
    tx.protect(valid)


async def renew_access(hub: Hub, verb: Verb, *, reconcile: bool = False) -> Outcome:
    """Reserve before contact. A crash, timeout or lost receipt never authorizes a replay."""
    adapter = manager(hub.adapter)
    async with hub.transaction(None) as tx:
        await hub.ensure_generation(tx)
        profile = hub.resolve(verb, tx.at)
        prior = await hub.rotation(tx)
        if prior and prior.access.state == "pending":
            claim = prior.access.claim
            if tx.at >= claim.deadline:
                raise WorkError("renewal_expired")
            if not reconcile:
                return "pending"
            if claim.verb != verb or prior.checks >= min(claim.max_checks, profile.max_checks):
                raise WorkError("renewal_check_unavailable")
            pending = Rotation(access=prior.access, checks=prior.checks + 1)
        else:
            if reconcile:
                raise WorkError("renewal_not_pending")
            if prior:
                if prior.access.state in TERMINAL:
                    raise WorkError("retired_connection")
                if prior.access.expires and tx.at < prior.access.expires:
                    await hub.ensure_open(tx, verb)

                    def verify_profile(at: datetime) -> None:
                        if hub.resolve(verb, at) != profile:
                            raise WorkError("stale_connection")

                    tx.protect(verify_profile)
                    return "ready"
            claim = _claim(hub, tx, profile)
            pending = Rotation(access=Access(claim=claim, state="pending"))
        _protect(hub, tx, profile, claim)
        tx.save(await tx.get("ACCESS", tx.connection), "ACCESS", tx.connection, pending)
        verify = hub.dispatch_guard(tx, profile)
        limit = tx.sampled + (claim.deadline - tx.at).total_seconds()

    contact = adapter.renewal_status if reconcile else adapter.renew
    verify()
    try:
        async with asyncio.timeout(limit - monotonic()):
            receipt = Access.model_validate(await contact(claim))
    except TimeoutError, ConnectionError, PermanentFormatError, ValidationError:
        return "pending"
    if receipt.claim != claim or (receipt.expires and receipt.expires > hub.grant.expires):
        raise WorkError("renewal_mismatch")

    async with hub.transaction(None) as tx:
        await hub.ensure_generation(tx)
        _protect(hub, tx, profile, claim)
        current = await hub.rotation(tx)
        if not current or current.access != pending.access:
            raise WorkError("stale_connection")
        if receipt.state == "pending":
            return "pending"
        if receipt.state == "ready":

            def usable(at: datetime) -> None:
                check_live(adapter, receipt, verb, at)

            usable(tx.at)
            tx.protect(usable)
        if receipt.state in TERMINAL:
            await clear_connection(hub, tx)
        tx.save(
            await tx.get("ACCESS", tx.connection),
            "ACCESS",
            tx.connection,
            Rotation(access=receipt, checks=current.checks),
        )
    return receipt.state
