"""Private per-link bounded loading generation and independent recovery clock."""

from datetime import timedelta
from typing import Literal
from uuid import UUID, uuid7

from pydantic import AwareDatetime

from dante.modules.intelligence.application.automation import Cause
from dante.modules.intelligence.contracts.connector import (
    Busy,
    Change,
    Channel,
    External,
    Page,
    Position,
    Record,
    Scope,
    Signal,
    Window,
)
from dante.modules.watches.authority import WorkError

from .effects import correlated
from .journal import Hub, Transaction, decode


class Fact(Record):
    change: Change
    cause: Cause


class View(Record):
    checkpoint: UUID
    items: tuple[Change, ...]
    invalidated: tuple[Window, ...]
    observed: AwareDatetime
    # Always a bounded observation. No evidence of intermediate transitions.


class Load(Record):
    ref: UUID
    signal: int
    continuation: UUID | None = None
    visited: tuple[UUID, ...] = ()
    staged: tuple[Change, ...] = ()
    claim: UUID | None = None
    until: AwareDatetime | None = None
    attempts: int = 0


class Mirror(Record):
    format: Literal[1] = 1
    scope: Scope
    grant: UUID
    view: View | None = None
    loading: Load | None = None
    channels: tuple[Channel, ...] = ()
    pending: tuple[Channel, ...] = ()
    signals: tuple[UUID, ...] = ()
    signal: int = 0
    covered: int = 0
    refresh: AwareDatetime | None = None
    gap_since: AwareDatetime | None = None
    retired: bool = False
    seen: tuple[tuple[External, UUID], ...] = ()

    def due(self, at: AwareDatetime) -> bool:
        return (
            self.loading is not None
            or self.view is None
            or self.signal != self.covered
            or self.refresh is None
            or at >= self.refresh
            or any(c.expires <= at for c in self.channels)
        )


async def _load(hub: Hub, tx: Transaction) -> Mirror:
    row = await tx.get("MIRROR", tx.connection)
    if row:
        m = decode(row, Mirror)
        if m.scope == hub.scope and m.grant == hub.grant.ref:
            if m.retired:
                raise WorkError("retired_connection")
            return m
        if m.scope.link.generation > hub.scope.link.generation or (
            m.scope.link.generation == hub.scope.link.generation
            and (m.retired or m.scope.link != hub.scope.link)
        ):
            raise WorkError("stale_connection")
    return Mirror(scope=hub.scope, grant=hub.grant.ref)


async def _save(tx: Transaction, m: Mirror) -> None:
    tx.save(await tx.get("MIRROR", tx.connection), "MIRROR", tx.connection, m)


async def retire(hub: Hub) -> None:
    async with hub.transaction(None) as tx:
        row = await tx.get("MIRROR", tx.connection)
        if row:
            current = decode(row, Mirror)
            if (current.scope, current.grant) != (hub.scope, hub.grant.ref):
                raise WorkError("stale_retirement")
        await _save(tx, Mirror(scope=hub.scope, grant=hub.grant.ref, retired=True))


async def subscribe(hub: Hub, channel: Channel, *, confirm: bool = False) -> None:
    async with hub.transaction("sync") as tx:
        m = await _load(hub, tx)
        if (
            channel.scope != hub.scope
            or channel.expires <= tx.at
            or channel.producer != hub.grant.recipient
        ):
            raise WorkError("invalid_channel")
        pending = tuple(c for c in m.pending if c.expires > tx.at)
        active = tuple(c for c in m.channels if c.expires > tx.at)
        if confirm:
            if channel not in pending or len(active) >= 2:
                raise WorkError("unexpected_confirmation")
            pending = tuple(c for c in pending if c != channel)
            active += (channel,)
        else:
            if len(pending) >= 2 or any(c.ref == channel.ref for c in active + pending):
                raise WorkError("unexpected_channel")
            pending += (channel,)
        await _save(
            tx,
            m.model_copy(
                update={
                    "channels": active,
                    "pending": pending,
                    "signal": m.signal + int(confirm),
                    "gap_since": _gap(m, tx.at),
                }
            ),
        )


def _gap(m: Mirror, at: AwareDatetime) -> AwareDatetime | None:
    if m.channels and all(c.expires <= at for c in m.channels):
        return m.gap_since or max(c.expires for c in m.channels)
    return m.gap_since


async def signal(hub: Hub, message: Signal) -> bool:
    if not hub.adapter.authentic(message):
        return False
    async with hub.transaction("sync") as tx:
        m = await _load(hub, tx)
        if message.channel not in m.channels or message.channel.expires <= tx.at:
            return False
        if message.event not in m.signals:
            await _save(
                tx,
                m.model_copy(
                    update={"signals": (*m.signals[-127:], message.event), "signal": m.signal + 1}
                ),
            )
    return True


async def read_busy(hub: Hub) -> Busy:
    async with hub.transaction("busy") as tx:
        hub.resolve("busy", tx.at, "observed_busy", "bounded_free_if_complete")
        start = tx.at
    answer = await hub.adapter.busy(hub.scope)
    async with hub.transaction("busy") as tx:
        if answer.scope != hub.scope or not start <= answer.observed <= tx.at:
            raise WorkError("invalid_coverage")
        return answer


async def current(hub: Hub) -> View | None:
    async with hub.transaction("sync") as tx:
        m = await _load(hub, tx)
        return None if m.due(tx.at) else m.view


async def _claim(hub: Hub, force: bool) -> Position | None:
    async with hub.transaction("sync") as tx:
        p = hub.resolve("sync", tx.at, "checkpoint", "predecessor")
        m = await _load(hub, tx)
        if not force and not m.due(tx.at):
            return None
        load = m.loading or Load(ref=uuid7(), signal=m.signal)
        if load.until is not None and tx.at < load.until:
            raise WorkError("in_flight")
        if load.attempts >= p.max_pages + p.max_checks:
            raise WorkError("recovery_limit")
        claim = uuid7()
        load = load.model_copy(
            update={
                "claim": claim,
                "until": tx.at + timedelta(seconds=p.lifetime_seconds),
                "attempts": load.attempts + 1,
            }
        )
        await _save(
            tx,
            m.model_copy(
                update={
                    "loading": load,
                    "gap_since": _gap(m, tx.at),
                    "channels": tuple(c for c in m.channels if c.expires > tx.at),
                }
            ),
        )
        return Position(
            scope=hub.scope,
            base=m.view.checkpoint if m.view else None,
            loading=load.ref,
            claim=claim,
            continuation=load.continuation,
        )


async def _publish(
    hub: Hub,
    tx: Transaction,
    m: Mirror,
    changes: tuple[Change, ...],
    checkpoint: UUID,
    covered: int,
) -> tuple[Fact, ...]:
    p = hub.resolve("sync", tx.at)
    items = {c.target: c for c in m.view.items} if m.view else {}
    seen = set(m.seen)
    invalidated: set[Window] = set()
    facts: list[Fact] = []
    for c in changes:
        prior = items.get(c.target)
        key = c.target, c.revision
        if key in seen:
            if (
                prior
                and prior.revision == c.revision
                and (prior.state, prior.slot) != (c.state, c.slot)
            ):
                raise WorkError("revision_conflict")
            continue
        if m.view and c.previous != (prior.revision if prior else None):
            raise WorkError("unproven_order")
        if prior and prior.slot:
            invalidated.add(prior.slot)
        if c.slot:
            invalidated.add(c.slot)
        seen.add(key)
        items[c.target] = c
        if m.view and (prior is None or (prior.state, prior.slot) != (c.state, c.slot)):
            cause = Cause.UNKNOWN
            if c.origin == "independent" and "independent" in p.guarantees:
                cause = Cause.EXTERNAL_CHANGE
            elif (
                c.origin == "echo"
                and "correlation" in p.guarantees
                and await correlated(tx, c, hub.grant.ref)
            ):
                cause = Cause.DERIVED
            facts.append(Fact(change=c, cause=cause))
    if len(seen) > p.max_changes:
        raise WorkError("history_limit")
    view = View(
        checkpoint=checkpoint,
        items=tuple(items.values()),
        observed=tx.at,
        invalidated=tuple(sorted(invalidated, key=lambda s: (s.start, s.end))),
    )
    await _save(
        tx,
        m.model_copy(
            update={
                "loading": None,
                "view": view,
                "covered": covered,
                "seen": tuple(seen),
                "refresh": tx.at + timedelta(seconds=p.lifetime_seconds),
            }
        ),
    )
    return tuple(facts)


async def synchronize(hub: Hub, *, force: bool = False) -> tuple[Fact, ...]:
    """One bounded page per call. A crash leaves a reclaimable lease and stable position."""
    position = await _claim(hub, force)
    if not position:
        return ()
    try:
        page = await hub.adapter.page(position)
    except TimeoutError, ConnectionError:
        page = Page(position=position, status="partial")
    error = None
    async with hub.transaction("sync") as tx:
        p = hub.resolve("sync", tx.at)
        m = await _load(hub, tx)
        load = m.loading
        if (
            not load
            or load.ref != position.loading
            or load.claim != position.claim
            or load.until is None
            or load.until <= tx.at
        ):
            raise WorkError("lost_claim")
        if page.position != position:
            raise WorkError("wrong_page")
        if page.status == "expired" or any(c.state == "hidden" for c in page.changes):
            await _save(
                tx,
                m.model_copy(
                    update={
                        "view": None,
                        "loading": None,
                        "seen": (),
                        "gap_since": m.gap_since or tx.at,
                    }
                ),
            )
            return ()
        if page.status == "partial":
            await _save(
                tx,
                m.model_copy(
                    update={"loading": load.model_copy(update={"claim": None, "until": None})}
                ),
            )
            return ()
        staged = load.staged + page.changes
        if (
            (page.more is None) == (page.checkpoint is None)
            or (page.more is not None and (page.more in load.visited or page.more == position.base))
            or len(load.visited) >= p.max_pages
            or len(staged) > p.max_changes
            or any(
                c.target.scope != hub.scope
                or (
                    c.slot
                    and (
                        c.slot.start >= hub.scope.window.end or c.slot.end <= hub.scope.window.start
                    )
                )
                for c in page.changes
            )
        ):
            error = "invalid_chain"
        elif page.more is not None:
            load = load.model_copy(
                update={
                    "claim": None,
                    "until": None,
                    "staged": staged,
                    "continuation": page.more,
                    "visited": (*load.visited, page.more),
                }
            )
            await _save(tx, m.model_copy(update={"loading": load}))
            return ()
        elif page.checkpoint is not None:
            try:
                return await _publish(hub, tx, m, staged, page.checkpoint, load.signal)
            except WorkError as exc:
                error = str(exc)
        # Invalidate the suspect chain without promoting its checkpoint or a false empty view.
        await _save(
            tx,
            m.model_copy(
                update={
                    "view": None,
                    "loading": None,
                    "seen": (),
                    "gap_since": m.gap_since or tx.at,
                }
            ),
        )
    raise WorkError(error)
