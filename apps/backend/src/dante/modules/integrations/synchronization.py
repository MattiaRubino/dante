"""Private per-link bounded loading generation and independent recovery clock."""

import json
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID, uuid7

from pydantic import AwareDatetime, ValidationError

from dante.modules.intelligence.application.automation import Cause
from dante.modules.intelligence.application.connector_boundary import reconcile_segments
from dante.modules.intelligence.contracts.connector import (
    Busy,
    Change,
    Channel,
    External,
    Page,
    Position,
    Record,
    SegmentedBusy,
    Signal,
    Window,
)
from dante.modules.intelligence.ports.connector import PermanentFormatError
from dante.modules.watches.authority import WorkError

from .credentials import Access, Rotation
from .effects import correlated
from .journal import Hub, Transaction, decode
from .mirror import Load, Mirror, MirrorIdentity, View, clear_connection, save_mirror, source_mirror


class Fact(Record):
    change: Change
    cause: Cause


class Retirement(Record):
    """Only the disposable mirror is cleared. The effect journal is separate."""

    generation: int
    reuse: Literal["blocked"] = "blocked"
    local_mirror: Literal["cleared"] = "cleared"
    remote_erasure: Literal["unconfirmed"] = "unconfirmed"


def _retirement_identity(payload: dict[str, object]) -> MirrorIdentity:
    # Never require a readable page, checkpoint or channel to withdraw access.
    # Require even the fields that have defaults for newly created mirrors.
    try:
        identity = {key: payload[key] for key in MirrorIdentity.model_fields}
        return MirrorIdentity.model_validate_json(json.dumps(identity))
    except (KeyError, ValidationError) as exc:
        raise WorkError("stale_retirement") from exc


async def retire(hub: Hub) -> Retirement:
    async with hub.transaction(None) as tx:
        slot = await tx.get("ACCESS", tx.connection)
        live_generation = False
        if slot:
            rotation = decode(slot, Rotation)
            claim = rotation.access.claim
            if claim.generation >= hub.scope.link.generation:
                if not claim.matches(hub.grant):
                    raise WorkError("stale_retirement")
                live_generation = True
                if rotation.access.state != "revoked":
                    tx.save(
                        slot,
                        "ACCESS",
                        tx.connection,
                        Rotation(
                            access=Access(claim=claim, state="revoked"), checks=rotation.checks
                        ),
                    )
        row = await tx.get("MIRROR", tx.connection)
        if row:
            current = _retirement_identity(row.payload)
            superseded = (
                live_generation and current.scope.link.generation < hub.scope.link.generation
            )
            if not superseded and (
                current.scope,
                current.grant,
                current.recipient,
                current.purpose,
            ) != (
                hub.scope,
                hub.grant.ref,
                hub.grant.recipient,
                hub.grant.purpose,
            ):
                raise WorkError("stale_retirement")
            if current.retired and not superseded:
                return Retirement(generation=hub.scope.link.generation)
        await clear_connection(hub, tx)
    return Retirement(generation=hub.scope.link.generation)


def _protect_channel(tx: Transaction, channel: Channel) -> None:
    def live(at: datetime) -> None:
        if at >= channel.expires:
            raise WorkError("expired_channel")

    tx.protect(live)


async def subscribe(hub: Hub, channel: Channel, *, confirm: bool = False) -> None:
    await _subscription(hub, channel, confirm=confirm, lead=None)


async def prepare_renewal(hub: Hub, channel: Channel, *, lead: timedelta) -> bool:
    """Reserve one replacement under the owner lock. Only confirmation establishes coverage."""
    if lead <= timedelta():
        raise WorkError("invalid_lead")
    return await _subscription(hub, channel, confirm=False, lead=lead)


async def _subscription(
    hub: Hub, channel: Channel, *, confirm: bool, lead: timedelta | None
) -> bool:
    channel = Channel.model_validate(channel)
    async with hub.transaction("sync") as tx:
        hub.protect_callback(tx, "sync")
        m = await source_mirror(hub, tx)
        if (
            channel.scope != hub.scope
            or channel.expires <= tx.at
            or channel.producer != hub.grant.recipient
        ):
            raise WorkError("invalid_channel")
        _protect_channel(tx, channel)
        pending = tuple(c for c in m.pending if c.expires > tx.at)
        active = tuple(c for c in m.channels if c.expires > tx.at)
        if lead is not None:
            # A timer cannot establish an initial or already interrupted subscription.
            if pending or len(active) != 1:
                return False
            end = active[0].expires
            if end - tx.at > lead or channel.expires <= end:
                return False
            _protect_channel(tx, active[0])
        if confirm:
            if channel not in pending or len(active) >= 2:
                raise WorkError("unexpected_confirmation")
            if active:
                _protect_channel(tx, active[0])
            pending = tuple(c for c in pending if c != channel)
            active += (channel,)
        else:
            if len(pending) >= 2 or any(c.ref == channel.ref for c in active + pending):
                raise WorkError("unexpected_channel")
            pending += (channel,)
        await save_mirror(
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
    return True


def _gap(m: Mirror, at: AwareDatetime) -> AwareDatetime | None:
    if m.channels and all(c.expires <= at for c in m.channels):
        return m.gap_since or max(c.expires for c in m.channels)
    return m.gap_since


async def signal(hub: Hub, message: Signal) -> bool:
    try:
        message = Signal.model_validate(message)
    except ValidationError:
        return False
    if hub.adapter.authentic(message) is not True:
        return False
    async with hub.transaction("sync") as tx:
        hub.protect_callback(tx, "sync")
        m = await source_mirror(hub, tx)
        if message.channel not in m.channels or message.channel.expires <= tx.at:
            return False

        def authentic(at: datetime) -> None:
            if hub.adapter.authentic(message) is not True:
                raise WorkError("invalid_signal")

        tx.protect(authentic)
        _protect_channel(tx, message.channel)
        if message.event not in m.signals:
            await save_mirror(
                tx,
                m.model_copy(
                    update={"signals": (*m.signals[-127:], message.event), "signal": m.signal + 1}
                ),
            )
    return True


async def read_busy(
    hub: Hub,
    *,
    check: Callable[[datetime], None] | None = None,
    charge: Callable[[int, int], None] | None = None,
) -> Busy:
    async with hub.transaction("busy") as tx:
        profile = hub.resolve("busy", tx.at, "observed_busy", "bounded_free_if_complete")
        start = tx.at
        if check:
            check(start)
            tx.protect(check)
        verify = hub.dispatch_guard(tx, profile)
    verify()
    try:
        raw = await hub.adapter.busy(hub.scope)
    except PermanentFormatError:
        raise WorkError("invalid_coverage") from None
    if isinstance(raw, SegmentedBusy):
        if "split_intersections" not in profile.guarantees:
            raise WorkError("invalid_coverage")
        bundle = SegmentedBusy.model_validate(raw)
        count = len(bundle.partial.intervals) + sum(
            len(p.answer.intervals) + len(p.incoming) for p in bundle.segments
        )
        if (
            1 + len(bundle.segments) > profile.max_pages
            or bundle.partial.complete
            or bundle.partial.scope != hub.scope
            or count > profile.max_changes
        ):
            raise WorkError("invalid_coverage")
        if charge:
            charge(count, len(bundle.model_dump_json().encode()))
        answer = reconcile_segments(bundle)
    else:
        answer = Busy.model_validate(raw)
        if len(answer.intervals) > profile.max_changes:
            raise WorkError("invalid_coverage")
        if charge:
            charge(len(answer.intervals), len(answer.model_dump_json().encode()))
    async with hub.transaction("busy") as tx:
        if check:
            check(tx.at)
            tx.protect(check)
        if (
            hub.resolve("busy", tx.at, "observed_busy", "bounded_free_if_complete") != profile
            or answer.scope != hub.scope
            or not start <= answer.observed <= tx.at
            or any(
                slot.start < hub.scope.window.start or slot.end > hub.scope.window.end
                for slot in answer.intervals
            )
        ):
            raise WorkError("invalid_coverage")
        return answer


async def current(hub: Hub) -> View | None:
    async with hub.transaction("sync") as tx:
        m = await source_mirror(hub, tx)
        if m.due(tx.at):
            return None

        tx.protect(m.require_fresh)
        return m.view


async def _claim(hub: Hub, force: bool) -> tuple[Position, Callable[[], None]] | None:
    async with hub.transaction("sync") as tx:
        p = hub.resolve("sync", tx.at, "checkpoint", "predecessor")
        m = await source_mirror(hub, tx)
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
        await save_mirror(
            tx,
            m.model_copy(
                update={
                    "loading": load,
                    "gap_since": _gap(m, tx.at),
                    "channels": tuple(c for c in m.channels if c.expires > tx.at),
                }
            ),
        )
        position = Position(
            scope=hub.scope,
            base=m.view.checkpoint if m.view else None,
            loading=load.ref,
            claim=claim,
            continuation=load.continuation,
        )

        def lease(at: datetime) -> None:
            if load.until is None or at >= load.until:
                raise WorkError("lost_claim")

        tx.protect(lease)
        return position, hub.dispatch_guard(tx, p)


def _ordered_changes(
    changes: tuple[Change, ...],
    items: dict[External, Change],
    seen: set[tuple[External, UUID]],
    *,
    baseline: bool,
) -> list[Change]:
    """Resolve opaque predecessor chains before emitting any facts, in linear time."""
    unique: dict[tuple[External, UUID], Change] = {}
    for c in changes:
        if unique.setdefault((c.target, c.revision), c) != c:
            raise WorkError("contradictory_change")

    successors: dict[tuple[External, UUID | None], Change] = {}
    heads: dict[External, UUID | None] = {}
    targets: list[External] = []
    for identity, c in unique.items():
        prior = items.get(c.target)
        if identity in seen:
            if (
                prior
                and prior.revision == c.revision
                and (prior.state, prior.slot) != (c.state, c.slot)
            ):
                raise WorkError("revision_conflict")
            continue
        edge = (c.target, c.previous)
        if edge in successors:
            raise WorkError("unproven_order")
        successors[edge] = c
        targets.append(c.target)
        if not baseline:
            heads[c.target] = prior.revision if prior else None
        elif c.previous is None or (c.target, c.previous) not in unique:
            # A full snapshot can begin after an unavailable historical revision.
            if c.target in heads:
                raise WorkError("unproven_order")
            heads[c.target] = c.previous

    # Preserve the interleaving between resources. Consume each edge once.
    ordered: list[Change] = []
    for target in targets:
        if target not in heads:
            raise WorkError("unproven_order")
        change = successors.pop((target, heads[target]), None)
        if change is None:
            raise WorkError("unproven_order")
        ordered.append(change)
        heads[target] = change.revision
    return ordered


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
    for c in _ordered_changes(changes, items, seen, baseline=m.view is None):
        prior = items.get(c.target)
        if prior and prior.slot:
            invalidated.add(prior.slot)
        if c.slot:
            invalidated.add(c.slot)
        seen.add((c.target, c.revision))
        items[c.target] = c
        if m.view and (prior is None or (prior.state, prior.slot) != (c.state, c.slot)):
            cause = Cause.UNKNOWN
            if c.origin == "independent" and "independent" in p.guarantees:
                cause = Cause.EXTERNAL_CHANGE
            elif (
                c.origin == "echo"
                and "correlation" in p.guarantees
                and await correlated(tx, c, hub)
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
    await save_mirror(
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


async def _invalidate(tx: Transaction, m: Mirror) -> None:
    """Drop this chain without promoting its checkpoint or a false empty view."""
    await save_mirror(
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


async def synchronize(hub: Hub, *, force: bool = False) -> tuple[Fact, ...]:
    """One bounded page per call. A crash leaves a reclaimable lease and stable position."""
    claim = await _claim(hub, force)
    if not claim:
        return ()
    position, verify = claim
    verify()
    try:
        page = Page.model_validate(await hub.adapter.page(position))
    except PermanentFormatError, ValidationError:
        # A non-validating model copy can carry an unknown terminal state.
        # Discard the suspect chain under its original lease, never as an empty result.
        page = None
    except TimeoutError, ConnectionError:
        page = Page(position=position, status="partial")
    error = None
    async with hub.transaction("sync") as tx:
        p = hub.resolve("sync", tx.at)
        m = await source_mirror(hub, tx)
        load = m.loading
        if (
            not load
            or load.ref != position.loading
            or load.claim != position.claim
            or load.until is None
            or load.until <= tx.at
        ):
            raise WorkError("lost_claim")
        until = load.until

        def live(at: datetime) -> None:
            if at >= until:
                raise WorkError("lost_claim")

        tx.protect(live)
        if page is None:
            await _invalidate(tx, m)
            error = "invalid_chain"
        elif page.position != position:
            raise WorkError("wrong_page")
        elif page.status == "expired" or any(c.state == "hidden" for c in page.changes):
            await _invalidate(tx, m)
            return ()
        else:
            if page.status == "partial":
                await save_mirror(
                    tx,
                    m.model_copy(
                        update={"loading": load.model_copy(update={"claim": None, "until": None})}
                    ),
                )
                return ()
            if (
                (page.more is None) == (page.checkpoint is None)
                or (
                    page.more is not None
                    and (page.more in load.visited or page.more == position.base)
                )
                or page.checkpoint in load.visited
                or len(load.visited) >= p.max_pages
                or (page.more is not None and len(load.visited) + 1 >= p.max_pages)
                or len(load.staged) + len(page.changes) > p.max_changes
                or any(
                    c.target.scope != hub.scope
                    or (
                        c.slot
                        and (
                            c.slot.start >= hub.scope.window.end
                            or c.slot.end <= hub.scope.window.start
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
                        "staged": load.staged + page.changes,
                        "continuation": page.more,
                        "visited": (*load.visited, page.more),
                    }
                )
                await save_mirror(tx, m.model_copy(update={"loading": load}))
                return ()
            elif page.checkpoint is not None:
                try:
                    return await _publish(
                        hub, tx, m, load.staged + page.changes, page.checkpoint, load.signal
                    )
                except WorkError as exc:
                    error = str(exc)
            await _invalidate(tx, m)
    raise WorkError(error)
