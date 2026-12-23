"""Real PostgreSQL recovery. Only the provider, independent grants and clock are synthetic."""

import asyncio
from collections.abc import Callable
from dataclasses import replace
from uuid import UUID, uuid7

import pytest
from tests.integration.database.watch_support import BASE, MIN, Scenario
from tests.integration.database.watch_support import scene as scene

from dante.modules.integrations.effects import dispatch, inspect_effect, poll, receive, stop
from dante.modules.integrations.journal import Hub
from dante.modules.integrations.synchronization import (
    current,
    read_busy,
    retire,
    signal,
    subscribe,
    synchronize,
)
from dante.modules.intelligence.application.automation import Cause
from dante.modules.intelligence.application.connector_boundary import (
    Inventory,
    MissingCapabilityError,
    NotPermittedError,
    offline_profiles,
)
from dante.modules.intelligence.contracts.connector import (
    Attempt,
    Busy,
    Change,
    Channel,
    Command,
    External,
    Grant,
    Link,
    Page,
    Position,
    Proof,
    Scope,
    Signal,
    Window,
)
from dante.modules.watches.authority import Fence, Owner, WorkError

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]
WINDOW = Window(start=BASE, end=BASE + 240 * MIN)
SLOT = Window(start=BASE, end=BASE + 30 * MIN)
NEXT = Window(start=BASE + 60 * MIN, end=BASE + 90 * MIN)


class Offline:
    def __init__(self, s: Scenario):
        self.s = s
        dest, reason = uuid7(), uuid7()
        profiles = offline_profiles(
            dest, reason, lifetime_seconds=60, max_pages=4, max_changes=24, max_checks=3
        )
        scope = Scope(
            link=Link(connection=uuid7(), generation=1, organization=uuid7(), account=uuid7()),
            collection=uuid7(),
            filters=uuid7(),
            window=WINDOW,
        )
        self.grant = Grant(
            owner=s.fence.owner.key,
            ref=uuid7(),
            scope=scope,
            recipient=dest,
            purpose=reason,
            expires=BASE + 120 * MIN,
            operations=frozenset(p.verb for p in profiles),
            fields=frozenset(field for p in profiles for field in p.fields),
        )
        self.hub = Hub(s.factory, self, s.fence, self.grant, self, Inventory(profiles))
        self.event = Change(
            target=External(scope=scope, object_id=uuid7(), original_start=BASE),
            revision=uuid7(),
            slot=SLOT,
        )
        self.command = Command(
            ref=uuid7(),
            target=self.event.target,
            basis=self.event.revision,
            desired=NEXT,
            expires=BASE + 30 * MIN,
        )
        self.admission = uuid7()
        self.operation = uuid7()
        self.version = uuid7()
        self.active = True
        self.valid = True
        self.timeout = False
        self.sent: list[Attempt] = []
        self.polls = 0
        self.requests: list[Position] = []
        self.fetch: Callable[[Position], Page] = lambda pos: Page(
            position=pos, changes=(self.event,), checkpoint=uuid7()
        )
        self.before_return: Callable[[], None] = lambda: None

    @property
    def binding(self) -> tuple[Link, UUID]:
        return self.grant.scope.link, self.grant.recipient

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        return self.s.current(owner, epoch)

    def current_grant(self, fence: Fence, connection: UUID) -> Grant | None:
        return (
            self.grant if self.active and connection == self.grant.scope.link.connection else None
        )

    def approved(self, fence: Fence, grant: Grant, command: Command) -> UUID | None:
        return self.admission if command == self.command else None

    def authentic(self, message: Signal | Proof) -> bool:
        return self.valid

    async def busy(self, scope: Scope) -> Busy:
        self.before_return()
        return Busy(scope=scope, observed=self.s.at, intervals=(SLOT,), complete=True)

    async def page(self, position: Position) -> Page:
        self.requests.append(position)
        response = self.fetch(position)
        self.before_return()
        return response

    def proof(self) -> Proof:
        a = self.sent[0]
        return Proof(
            target=a.command.target,
            correlation=a.correlation,
            command=a.command.ref,
            result="applied",
            operation=self.operation,
            revision=self.version,
        )

    async def patch(self, attempt: Attempt) -> Proof:
        self.sent.append(attempt)
        assert (await inspect_effect(self.hub, self.command.ref)).attempt == attempt
        self.before_return()
        if self.timeout:
            raise TimeoutError
        return self.proof().model_copy(update={"result": "accepted", "revision": None})

    async def status(self, correlation: UUID, operation: UUID | None) -> Proof:
        self.polls += 1
        assert correlation == self.sent[0].correlation
        assert operation in {None, self.operation}
        return self.proof()

    def revoke(self) -> None:
        self.active = False

    def reconnect(self) -> None:
        old = self.grant.scope
        link = old.link.model_copy(
            update={"generation": old.link.generation + 1, "account": uuid7()}
        )
        self.grant = self.grant.model_copy(
            update={"ref": uuid7(), "scope": old.model_copy(update={"link": link})}
        )
        self.hub = replace(self.hub, grant=self.grant)
        self.before_return = lambda: None


@pytest.fixture
def provider(scene: Scenario) -> Offline:
    return Offline(scene)


async def test_page_resume_partial_empty_continuation_and_expired_cursor(provider: Offline) -> None:
    p = provider
    first, second, base = uuid7(), uuid7(), uuid7()
    p.fetch = lambda pos: Page(position=pos, changes=(p.event,), more=first)
    assert await synchronize(p.hub) == ()
    assert await current(p.hub) is None
    p.fetch = lambda pos: Page(position=pos, status="partial", checkpoint=uuid7())
    await synchronize(replace(p.hub))
    p.fetch = lambda pos: Page(position=pos, more=second)
    await synchronize(p.hub)
    assert [r.continuation for r in p.requests] == [None, first, first]
    assert await current(p.hub) is None
    p.fetch = lambda pos: Page(position=pos, checkpoint=base)
    assert await synchronize(p.hub) == ()
    view = await current(p.hub)
    assert p.requests[-1].continuation == second
    assert view
    assert view.checkpoint == base
    assert view.items == (p.event,)
    p.fetch = lambda pos: Page(position=pos, status="expired")
    await synchronize(p.hub, force=True)
    assert p.requests[-1].base == base
    assert await current(p.hub) is None
    p.fetch = lambda pos: Page(
        position=pos,
        changes=(p.event.model_copy(update={"origin": "independent"}),),
        checkpoint=uuid7(),
    )
    assert await synchronize(p.hub) == ()
    assert tuple(p.requests)[-1].base is None
    assert await current(p.hub)


async def test_cycle_and_lost_lease_never_promote_the_suspect_generation(provider: Offline) -> None:
    p = provider
    token = uuid7()
    p.fetch = lambda pos: Page(position=pos, more=token)
    await synchronize(p.hub)
    with pytest.raises(WorkError, match="invalid_chain"):
        await synchronize(p.hub)
    assert await current(p.hub) is None

    def stall() -> None:
        p.s.at += MIN

    p.before_return = stall
    with pytest.raises(WorkError, match="lost_claim"):
        await synchronize(p.hub)
    p.before_return = lambda: None
    p.fetch = lambda pos: Page(position=pos, checkpoint=uuid7())
    await synchronize(p.hub)
    assert p.requests[-1].loading == p.requests[-2].loading
    assert p.requests[-1].claim != p.requests[-2].claim


async def test_overlapping_channels_coalesce_and_preserve_signal_during_rebuild(
    provider: Offline,
) -> None:
    p = provider
    one = Channel(scope=p.hub.scope, ref=uuid7(), producer=p.grant.recipient, expires=BASE + MIN)
    two = one.model_copy(update={"ref": uuid7()})
    for ch in (one, two):
        await subscribe(p.hub, ch)
        assert not await signal(p.hub, Signal(channel=ch, event=uuid7()))
        await subscribe(p.hub, ch, confirm=True)
    p.valid = False
    assert not await signal(p.hub, Signal(channel=one, event=uuid7()))
    p.valid = True
    p.fetch = lambda pos: Page(position=pos, more=uuid7())
    await synchronize(p.hub)
    message = Signal(channel=one, event=uuid7())
    assert await signal(p.hub, message)
    p.fetch = lambda pos: Page(position=pos, changes=(p.event,), checkpoint=uuid7())
    assert await synchronize(p.hub) == ()
    assert await current(p.hub) is None
    assert await synchronize(p.hub) == ()
    assert await current(p.hub)
    assert await signal(p.hub, message.model_copy(update={"channel": two}))
    assert await synchronize(p.hub) == ()
    assert len(p.requests) == 3
    p.s.at += MIN
    assert not await signal(p.hub, message)
    assert await current(p.hub) is None
    await synchronize(p.hub)
    assert len(p.requests) == 4
    assert await current(p.hub)


async def test_reconnect_during_read_rejects_late_data_and_old_cursor(provider: Offline) -> None:
    p = provider
    await synchronize(p.hub)
    old = p.hub
    p.before_return = p.reconnect
    with pytest.raises(NotPermittedError):
        await synchronize(old, force=True)
    assert await current(p.hub) is None
    p.fetch = lambda pos: Page(position=pos, checkpoint=uuid7())
    await synchronize(p.hub)
    assert tuple(p.requests)[-1].base is None
    with pytest.raises(WorkError, match="stale_retirement"):
        await retire(old)
    assert (await read_busy(p.hub)).intervals == (SLOT,)
    p.before_return = p.revoke
    with pytest.raises(NotPermittedError):
        await read_busy(p.hub)
    await retire(p.hub)
    p.active = True
    with pytest.raises(WorkError, match="retired_connection"):
        await read_busy(p.hub)


async def test_window_change_forces_new_baseline_and_revoked_history_blocks_reads(
    provider: Offline,
) -> None:
    p = provider
    await synchronize(p.hub)
    week = 7 * 24 * 60 * MIN
    shifted = Window(start=WINDOW.start + week, end=WINDOW.end + week)
    p.grant = p.grant.model_copy(
        update={"scope": p.hub.scope.model_copy(update={"window": shifted})}
    )
    p.hub = replace(p.hub, grant=p.grant)
    p.fetch = lambda pos: Page(position=pos, checkpoint=uuid7())
    await synchronize(p.hub)
    assert tuple(p.requests)[-1].base is None
    assert p.requests[-1].scope.window == shifted
    p.s.trusted = False
    with pytest.raises(WorkError, match="unproven_history"):
        await current(p.hub)


async def test_mixed_page_respects_opaque_versions_and_invalidates_both_slots(
    provider: Offline,
) -> None:
    p = provider
    await synchronize(p.hub)
    effect = await dispatch(p.hub, p.command)
    await receive(p.hub, p.proof())
    echo = Change(
        target=p.event.target,
        revision=p.version,
        previous=p.event.revision,
        slot=NEXT,
        origin="echo",
        command=p.command.ref,
        correlation=effect.attempt.correlation,
    )
    independent = Change(
        target=External(scope=p.hub.scope, object_id=uuid7()),
        revision=uuid7(),
        slot=SLOT,
        origin="independent",
    )
    mixed = independent.model_copy(
        update={"origin": "mixed", "target": External(scope=p.hub.scope, object_id=uuid7())}
    )
    p.fetch = lambda pos: Page(
        position=pos, changes=(echo, independent, mixed, independent), checkpoint=uuid7()
    )
    facts = await synchronize(p.hub, force=True)
    assert [f.cause for f in facts] == [Cause.DERIVED, Cause.EXTERNAL_CHANGE, Cause.UNKNOWN]
    view = await current(p.hub)
    assert view
    assert view.invalidated == (SLOT, NEXT)
    assert len(view.items) == 3
    cancelled = Change(
        target=echo.target,
        revision=uuid7(),
        previous=p.version,
        state="cancelled",
        origin="independent",
    )
    p.fetch = lambda pos: Page(position=pos, changes=(cancelled, echo), checkpoint=uuid7())
    assert len(await synchronize(p.hub, force=True)) == 1
    view = await current(p.hub)
    assert view
    assert view.items[0] == cancelled
    assert view.invalidated == (NEXT,)
    assert await synchronize(p.hub, force=True) == ()
    p.fetch = lambda pos: Page(
        position=pos, changes=(echo.model_copy(update={"revision": uuid7()}),), checkpoint=uuid7()
    )
    with pytest.raises(WorkError, match="unproven_order"):
        await synchronize(p.hub, force=True)
    assert await current(p.hub) is None


async def test_concurrent_dispatch_stop_and_late_poll_callback_share_one_receipt(
    provider: Offline,
) -> None:
    p = provider
    key = p.command.ref
    results = await asyncio.gather(
        dispatch(p.hub, p.command), dispatch(p.hub, p.command), return_exceptions=True
    )
    assert sum(isinstance(r, WorkError) for r in results) == 1
    assert (await inspect_effect(p.hub, key)).state == "accepted"
    await stop(p.hub, key)
    with pytest.raises(WorkError, match="already_admitted"):
        await dispatch(p.hub, p.command)
    result = await poll(p.hub, key)
    assert result.stopped
    assert result.state == "applied"
    assert result.delivered is None
    assert await receive(p.hub, p.proof()) == result
    assert await poll(p.hub, key) == result
    assert len(p.sent) == 1
    assert p.polls == 1
    with pytest.raises(WorkError, match="uncorrelated"):
        await receive(p.hub, p.proof().model_copy(update={"correlation": uuid7()}))
    conflict = await receive(p.hub, p.proof().model_copy(update={"revision": uuid7()}))
    assert conflict.quarantined
    assert conflict.revision == result.revision
    p.reconnect()
    with pytest.raises(WorkError, match="stale_attempt"):
        await receive(p.hub, p.proof())


async def test_lost_response_and_observed_state_do_not_prove_authorship_or_allow_retry(
    provider: Offline,
) -> None:
    p = provider
    p.timeout = True
    unknown = await dispatch(p.hub, p.command)
    assert unknown.state == "possible"
    observation = p.proof().model_copy(
        update={"result": "observed", "revision": None, "observed": NEXT}
    )
    outcome = await receive(p.hub, observation)
    assert outcome.observed == NEXT
    assert outcome.state == "possible"
    assert not outcome.resolved
    p.s.at = unknown.attempt.deduplicate_until
    with pytest.raises(WorkError, match="verification_limit"):
        await poll(p.hub, p.command.ref)
    with pytest.raises(WorkError, match="already_admitted"):
        await dispatch(p.hub, p.command)
    assert len(p.sent) == 1
    assert p.polls == 0


async def test_version_failure_does_not_replace_precondition_or_authorize_put(
    provider: Offline,
) -> None:
    p = provider
    for extra in ("require_free", "replace_all", "invitation"):
        with pytest.raises(MissingCapabilityError):
            await dispatch(p.hub, p.command.model_copy(update={extra: True}))
    with pytest.raises(NotPermittedError):
        await dispatch(p.hub, p.command.model_copy(update={"basis": uuid7()}))
    assert not p.sent
    await dispatch(p.hub, p.command)
    conflict = await receive(
        p.hub, p.proof().model_copy(update={"result": "conflict", "revision": None})
    )
    assert conflict.state == "conflict"
    with pytest.raises(WorkError, match="already_admitted"):
        await dispatch(p.hub, p.command.model_copy(update={"basis": uuid7()}))
    assert len(p.sent) == 1
    assert p.sent[0].command.basis == p.event.revision


async def test_revocation_after_dispatch_retains_only_possible_exposure_and_blocks_poll(
    provider: Offline,
) -> None:
    p = provider
    p.before_return = p.revoke
    with pytest.raises(NotPermittedError):
        await dispatch(p.hub, p.command)
    with pytest.raises(NotPermittedError):
        await poll(p.hub, p.command.ref)
    assert len(p.sent) == 1
    assert p.polls == 0
    with p.s.admin() as db:
        state = db.execute(
            "SELECT payload->>'state' FROM dante.connector_record WHERE account_ref=%s AND entry_ref=%s",
            (p.s.fence.owner.account, p.command.ref),
        ).fetchone()
        assert state == ("possible",)


async def test_owner_mismatch_and_unqualified_verification_fail_before_egress(
    provider: Offline,
) -> None:
    p = provider
    no_status = Inventory(tuple(x for x in p.hub.inventory.profiles if x.verb != "status"))
    with pytest.raises(MissingCapabilityError):
        await dispatch(replace(p.hub, inventory=no_status), p.command)
    p.grant = p.grant.model_copy(update={"owner": (uuid7(), uuid7())})
    with pytest.raises(NotPermittedError):
        await dispatch(replace(p.hub, grant=p.grant), p.command)
    assert not p.sent
