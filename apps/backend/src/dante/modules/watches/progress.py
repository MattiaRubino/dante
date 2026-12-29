"""Owner-only continuity checks for injected histories. No scheduling or delivery."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid5

from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.attention import (
    CivilPeriod,
    Decision,
    Opportunity,
    Origin,
    PeriodCursor,
    StateChange,
    absolute_time,
    origin_permission,
    periodic_digest,
    recovered_entries,
)
from dante.platform.database.mappings.attention import AttentionProgressRow as Progress

from . import authority
from .attention_budget import Permission, get, reserve
from .authority import Fence, WorkError
from .panel import Panel


@dataclass(frozen=True, slots=True)
class Stream:
    kind: Literal["PERIOD", "TRANSITION"]
    ref: UUID
    topic: UUID
    version: UUID
    origin: Origin


@dataclass(frozen=True, slots=True)
class Transitions:
    initial: StateChange
    changes: tuple[StateChange, ...]


@dataclass(frozen=True, slots=True)
class Periods:
    initial: PeriodCursor
    periods: tuple[CivilPeriod, ...]


@dataclass(frozen=True, slots=True, repr=False)
class Snapshot:
    """Issued locally for one immutable source revision and this owner only."""

    fence: Fence
    stream: Stream
    revision: UUID
    expires: datetime
    limit: int
    through: int
    history: Transitions | Periods
    bootstrap: bool = False


@dataclass(frozen=True, slots=True, repr=False)
class Observed:
    """A replay of a verified cut remains subject to independent contact receipts."""

    through: int
    replay: bool
    entries: tuple[StateChange, ...] = ()
    candidates: tuple[Opportunity, ...] = ()


@dataclass(frozen=True, slots=True, repr=False)
class _Cut:
    start: int
    before: UUID
    after: UUID
    batch: UUID
    result: Observed


def _transition(row: StateChange) -> UUID:
    fact = row.fact
    return uuid5(
        row.epoch,
        f"transition/v1:{fact.condition}:{row.position}:{fact.start.isoformat()}:{fact.received.isoformat()}:{fact.value}",
    )


def _civil(stream: UUID, position: int, boundary: datetime, rule: UUID, zone: str) -> UUID:
    return uuid5(
        stream, f"period/v1:{position}:{absolute_time(boundary).isoformat()}:{rule}:{zone}"
    )


def _check(grant: Snapshot, at: datetime) -> _Cut:
    scope = grant.stream
    last = grant.through
    if (
        type(grant.limit) is not int
        or grant.limit < 1
        or type(last) is not int
        or not 0 < last < 2**63
        or absolute_time(grant.expires) <= at
    ):
        raise WorkError("invalid_observation")
    history = grant.history
    if isinstance(history, Transitions):
        first = history.initial
        start = first.position
        if (
            scope.kind != "TRANSITION"
            or first.fact.condition != scope.ref
            or not 0 < len(history.changes) <= grant.limit
        ):
            raise WorkError("wrong_stream")
        entries = recovered_entries(first, last, at, history.changes)
        if entries is None or start >= last:
            raise WorkError("incomplete_history")
        before = _transition(first)
        rows = {r.position: _transition(r) for r in history.changes}
        after = rows[last]
        result = Observed(last, False, entries=entries)
    else:
        cursor = history.initial
        start = cursor.through
        if (
            scope.kind != "PERIOD"
            or cursor.series != scope.ref
            or cursor.topic != scope.topic
            or cursor.person != grant.fence.owner.person
            or not 0 < len(history.periods) <= grant.limit
            or any(p.candidate.origin is not scope.origin for p in history.periods)
        ):
            raise WorkError("wrong_stream")
        items = periodic_digest(cursor, last, history.periods, at)
        if items is None or start >= last:
            raise WorkError("incomplete_history")
        before = _civil(scope.ref, start, cursor.boundary, cursor.rule, cursor.zone)
        rows = {}
        tail = max(history.periods, key=lambda p: p.position)
        after = _civil(scope.ref, tail.position, tail.end, tail.rule, tail.zone)
        for period in history.periods:
            item = period.candidate
            end = _civil(scope.ref, period.position, period.end, period.rule, period.zone)
            rows[period.position] = uuid5(
                end,
                f"{item.material}:{item.origin}:{item.cause}:{item.cause_ref}:{item.deadline.isoformat()}:{item.benefit}",
            )
        result = Observed(last, False, candidates=items)
    # Bind every position, not merely the last value. Duplicate and shuffled
    # copies have already been checked by the owner-specific reconstructor.
    ordered = ":".join(str(rows[i]) for i in range(start + 1, last + 1))
    batch = uuid5(
        grant.revision,
        f"observed/v1:{scope.kind}:{scope.topic}:{scope.version}:{scope.origin}:{before}:{ordered}",
    )
    return _Cut(start, before, after, batch, result)


type Reader = Callable[[Fence, Stream, int | None], Snapshot | None]


async def observe(panel: Panel, stream: Stream, read: Reader) -> Observed:
    """Read an authorized in-memory cut twice around SQL. No network under lock.

    The position is a verified source prefix, never an acknowledgement of
    delivery. A producer may replay the last batch after losing the response.
    """
    if not isinstance(stream.origin, Origin) or stream.kind not in ("PERIOD", "TRANSITION"):
        raise WorkError("wrong_stream")
    owner = panel.owner
    async with panel.factory.begin() as db:
        fence, at, until = await panel._scope(db)
        topic = await get(db, owner, "TOPIC", stream.topic)
        permission = await get(db, owner, "TOPIC", origin_permission(stream.topic, stream.origin))
        if (
            topic is None
            or topic.state != "ON"
            or topic.version_ref != stream.version
            or permission is None
            or permission.state != "ON"
            or permission.basis_ref != stream.version
        ):
            raise WorkError("not_permitted")
        row = await db.get(Progress, (*owner.key, stream.kind, stream.ref), populate_existing=True)
        if row and (
            row.history_ref != fence.history or row.topic_ref != stream.topic or row.changed_at > at
        ):
            raise WorkError("unproven_history")
        position = row.through_position if row else None

        async def verified() -> _Cut:
            now = await authority.now(db)
            profile = panel.policy.profile(fence, None)
            if (
                not at <= now < until
                or panel.policy.current(owner, fence.epoch) != fence
                or profile.controls is not True
                or profile.check is not True
                or profile.expose is not True
                or profile.revoked is not False
                or profile.source != "AVAILABLE"
            ):
                raise WorkError("not_permitted")
            grant = read(fence, stream, position)
            if grant is None or grant.fence != fence or grant.stream != stream:
                raise WorkError("not_permitted")
            cut = _check(grant, now)
            end = await authority.now(db)
            if (
                not now <= end < min(until, absolute_time(grant.expires))
                or panel.policy.current(owner, fence.epoch) != fence
                or panel.policy.profile(fence, None) != profile
                or any(c.deadline <= end for c in cut.result.candidates)
            ):
                raise WorkError("not_permitted")
            if position is None and grant.bootstrap is not True:
                raise WorkError("unproven_history")
            return cut

        cut = await verified()
        replay = False
        if row is None:
            row = Progress(
                account_ref=owner.account,
                self_person_ref=owner.person,
                kind=stream.kind,
                stream_ref=stream.ref,
                topic_ref=stream.topic,
                history_ref=fence.history,
            )
            db.add(row)
        elif row.through_position == cut.result.through:
            if row.boundary_ref != cut.after or row.batch_ref != cut.batch:
                raise WorkError("conflicting_history")
            replay = True
        elif row.through_position != cut.start or row.boundary_ref != cut.before:
            raise WorkError("incomplete_history")
        if not replay:
            row.through_position = cut.result.through
            row.boundary_ref = cut.after
            row.batch_ref = cut.batch
            row.changed_at = at
            await db.flush()
        if await verified() != cut:
            raise WorkError("changed_history")
        if replay:
            return Observed(cut.result.through, True, cut.result.entries, cut.result.candidates)
        return cut.result


async def reserve_period(
    panel: Panel,
    stream: Stream,
    item: Opportunity,
    read: Reader,
    current: Callable[[], Permission | None],
) -> Decision:
    """Reserve only against a currently reproducible, already verified civil cut."""

    async def verify(db: AsyncSession, fence: Fence, until: datetime) -> bool:
        at = await authority.now(db)
        profile = panel.policy.profile(fence, None)
        if (
            at >= until
            or not item.eligible(fence.owner.person, at)
            or stream.kind != "PERIOD"
            or stream.ref != item.target
            or stream.topic != item.topic
            or stream.origin is not item.origin
            or item.owner != fence.owner.person
            or profile.check is not True
            or profile.expose is not True
            or profile.controls is not True
            or profile.source != "AVAILABLE"
            or profile.revoked is not False
            or panel.policy.current(fence.owner, fence.epoch) != fence
            or at >= fence.valid_until
        ):
            return False
        stored = await db.get(
            Progress, (*fence.owner.key, stream.kind, stream.ref), populate_existing=True
        )
        # A lock or a slow read may outlive either the offer or its authority.
        now = await authority.now(db)
        if (
            not at <= now < min(until, item.deadline)
            or panel.policy.current(fence.owner, fence.epoch) != fence
            or panel.policy.profile(fence, None) != profile
            or stored is None
            or stored.topic_ref != stream.topic
            or stored.history_ref != fence.history
            or stored.changed_at > at
        ):
            return False
        grant = read(fence, stream, stored.through_position)
        if grant is None or grant.stream != stream or grant.fence != fence:
            return False
        try:
            cut = _check(grant, now)
        except ValueError, KeyError, OverflowError:
            return False
        return (
            cut.batch == stored.batch_ref
            and cut.after == stored.boundary_ref
            and cut.result.through == stored.through_position
            and item in cut.result.candidates
            and now
            <= await authority.now(db)
            < min(until, item.deadline, absolute_time(grant.expires))
            and panel.policy.current(fence.owner, fence.epoch) == fence
            and panel.policy.profile(fence, None) == profile
        )

    def permission() -> Permission | None:
        value = current()
        return value if value and value.topic_version == stream.version else None

    return await reserve(panel, item, permission, verify_source=verify)
