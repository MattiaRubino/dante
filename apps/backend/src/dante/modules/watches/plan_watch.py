"""Private sampled plan conditions, separate from interval watches and suggestions.

The trusted host supplies the exact terms, a dedicated capacity reservation
and the current complete source. No schedule, web handler or transport is
enabled here. All planning happens after releasing the PostgreSQL locks.
"""

import asyncio
import json
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from time import monotonic
from typing import Literal
from uuid import UUID, uuid5

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.temporal.availability import Basis, Question, Window, assess, assess_scheduled
from dante.modules.temporal.course_plan import (
    MINUTE,
    LoadLimit,
    Problem,
    Result,
    Sitting,
    Witness,
    solve,
    verified_return,
    verify,
)
from dante.modules.temporal.plan_projection import project_period
from dante.platform.database.mappings.attention import PlanWatchRow as Row

from . import authority
from .authority import Fence, Policy, Profile, WorkError
from .panel import Panel
from .receipts import plan_receipt


def _limit_key(limit: LoadLimit) -> tuple[tuple[int, ...], int, int]:
    return tuple(sorted(limit.slots)), limit.minimum, limit.maximum


@dataclass(frozen=True, slots=True, repr=False)
class Terms:
    """Immutable maximum search scope. Only availability may change."""

    ref: UUID
    target: Problem
    deadline: datetime
    cadence: int
    condition: Literal["all_sittings"] | None

    def __post_init__(self) -> None:
        p = self.target
        if (
            type(p) is not Problem
            or not isinstance(self.ref, UUID)
            or not self.ref.int
            or self.deadline.utcoffset() is None
            or type(self.cadence) is not int
            or not 1 <= self.cadence <= 86400
            or self.condition not in (None, "all_sittings")
            or not p.complete
            or p.fixed
            or p.supply is not None
            or self.deadline > min(w.start for w in p.slots)
        ):
            raise WorkError("invalid_plan_condition")
        object.__setattr__(self, "deadline", self.deadline.astimezone(UTC))

    def question(self) -> Question:
        slots = self.target.slots
        return Question(
            Window(min(w.start for w in slots), max(w.end for w in slots)), 1, self.target.zone
        )

    def identity(self, fence: Fence) -> UUID:
        # Windows are addressed by position. Bounds are a conjunction, and
        # neither their order nor the iteration order of sets carries meaning.
        p = self.target
        payload = (
            "sample-plan/v2",
            fence.version,
            fence.owner.account.hex,
            fence.owner.person.hex,
            fence.epoch,
            fence.history.hex,
            fence.generation,
            p.revision.hex,
            p.owner.hex,
            p.method.hex,
            p.calendar.hex,
            p.zone,
            [(w.start.isoformat(), w.end.isoformat()) for w in p.slots],
            p.total,
            p.minimum,
            p.maximum,
            p.preparation,
            p.exact_count,
            sorted(p.prohibited),
            sorted(map(_limit_key, p.limits)),
            self.deadline.isoformat(),
            self.cadence,
            self.condition,
        )
        return uuid5(self.ref, json.dumps(payload, separators=(",", ":")))

    def matches_record(self, fence: Fence, recorded: UUID) -> bool:
        # Only an already committed row may use the previous format. Never
        # try permutations to recover an uninterpretable historical intent.
        return recorded == self.identity(fence) or (
            fence.version == 1 and recorded == self._legacy_identity(fence)
        )

    def _legacy_identity(self, fence: Fence) -> UUID:
        return uuid5(
            self.ref,
            repr(
                (
                    "sample-plan/v1",
                    fence.owner,
                    fence.epoch,
                    fence.history,
                    fence.generation,
                    self.target,
                    self.deadline,
                    self.cadence,
                    self.condition,
                )
            ),
        )


@dataclass(frozen=True, slots=True, repr=False)
class Sample:
    """Owner projection. None means unavailable evidence, never verified absence."""

    terms: Terms
    fence: Fence
    revision: UUID
    observed: datetime
    until: datetime
    closures: tuple[Window, ...]
    profile: Profile
    confirmation: UUID | None = None

    def __post_init__(self) -> None:
        if (
            type(self.fence) is not Fence
            or type(self.terms) is not Terms
            or not isinstance(self.revision, UUID)
            or self.observed.utcoffset() is None
            or not self.revision.int
            or self.until.utcoffset() is None
            or type(self.closures) is not tuple
            or any(type(w) is not Window for w in self.closures)
        ):
            raise WorkError("invalid_sample")
        object.__setattr__(self, "observed", self.observed.astimezone(UTC))
        object.__setattr__(self, "until", self.until.astimezone(UTC))


# Synchronous local snapshot, constrained to one owner and watch, never a remote call.
type Reader = Callable[[Fence, UUID], Sample | None]


@dataclass(frozen=True, slots=True, repr=False)
class Answer:
    state: Literal[
        "clarify",
        "current",
        "unknown",
        "confirm",
        "active",
        "published",
        "stopped",
        "expired",
        "waiting",
        "unavailable",
    ]
    plan: Witness | None = None
    offer: UUID | None = None
    receipt: UUID | None = None


@dataclass(frozen=True, slots=True, repr=False)
class _Snapshot:
    fence: Fence
    sample: Sample
    problem: Problem
    position: int
    until: datetime


def _check(read: Reader, f: Fence, ref: UUID, at: datetime, *, committed: bool = False) -> Sample:
    item = read(f, ref)
    if (
        type(item) is not Sample
        or item.fence != f
        or item.observed > at
        or type(item.profile) is not Profile
        or item.terms.ref != ref
        or item.terms.target.owner != f.owner.person
        or at >= item.until
    ):
        raise WorkError("unavailable")
    # Keep both solver snapshots comparable when a reader rebuilds a
    # conjunction in another order. V1 comparisons require the original order.
    terms = item.terms
    target = terms.target
    if len(target.limits) > 1:
        limits = tuple(sorted(target.limits, key=_limit_key))
        if limits != target.limits and (
            item.confirmation is None or item.confirmation == terms.identity(f)
        ):
            item = replace(item, terms=replace(terms, target=replace(target, limits=limits)))
    # Once admitted, compare the same execution evidence on every read.
    # A change in the right to create *another* watch is immaterial.
    if committed and item.profile.admit is not False:
        return replace(item, profile=replace(item.profile, admit=False))
    return item


def _match(row: Row, f: Fence, at: datetime) -> None:
    if (
        row.epoch != f.epoch
        or row.generation != f.generation
        or row.history_ref != f.history
        or row.changed_at > at
    ):
        raise WorkError("stale_generation")


async def _guard(db: AsyncSession, policy: Policy, f: Fence) -> tuple[datetime, datetime]:
    epoch = await authority.guard(db, f)
    await authority.lock_owner(db, f.owner)
    at = await authority.authorized(db, policy, f, epoch)
    return at, min(f.valid_until, epoch.ends_at)


async def _final(db: AsyncSession, policy: Policy, read: Reader, snap: _Snapshot) -> None:
    f = snap.fence
    ref = snap.sample.terms.ref
    at = await authority.now(db)
    if (
        at >= snap.until
        or authority.current_at(policy, f.owner, f.epoch, at) != f
        or _check(read, f, ref, at, committed=snap.position > 0) != snap.sample
    ):
        raise WorkError("stale_sample")
    after = await authority.now(db)
    if not at <= after < snap.until or authority.current_at(policy, f.owner, f.epoch, after) != f:
        raise WorkError("stale_sample")


@dataclass(frozen=True, slots=True)
class _Held:
    row: Row
    scope: Terms
    fence: Fence
    until: datetime

    async def authorize(self, db: AsyncSession) -> tuple[UUID, UUID, Question, datetime]:
        # Only constructed after acquiring both owner locks and checking the
        # active mandate. Scheduled access never borrows a browser session.
        if (
            self.row not in db
            or self.row.state != "ACTIVE"
            or not self.scope.matches_record(self.fence, self.row.terms_ref)
            or (self.row.account_ref, self.row.self_person_ref) != self.fence.owner.key
            or self.row.watch_ref != self.scope.ref
            or self.until > self.row.deadline
        ):
            raise WorkError("not_permitted")
        return (*self.fence.owner.key, self.scope.question(), self.until)


def _project(item: Sample, basis: Basis) -> Problem | None:
    return project_period(
        item.terms.target,
        basis,
        ("plan-watch/v1", item.revision, item.closures),
        closures=item.closures,
    )


def _calculate(problem: Problem, end: float) -> Result:
    remaining = end - monotonic()
    return solve(problem, seconds=remaining) if remaining > 0 else Result("unknown")


def _position(admitted: datetime, at: datetime, cadence: int) -> int:
    return (at - admitted) // timedelta(seconds=cadence)


def _capacity(profile: Profile, terms: Terms, at: datetime, until: datetime) -> bool:
    # Every due time is strictly before the deadline. The profile allocates
    # a dedicated watch budget, independent of the interval-watch service.
    count = _position(at, terms.deadline - timedelta(microseconds=1), terms.cadence)
    return (
        profile.can_fulfill
        and terms.cadence == profile.cadence_minutes * 60
        and 1 <= count <= profile.capacity
        and terms.deadline <= until
    )


async def admit(
    panel: Panel, ref: UUID, read: Reader, *, confirm: UUID | None = None, seconds: float = 1.5
) -> Answer:
    """Answer now, or offer the precise transition only on a verified negative."""
    end = _deadline(seconds)
    source = None
    result = None
    for _ in range(2):
        if monotonic() >= end:
            return Answer("unknown")
        async with authority.write_transaction(panel.factory, end) as db:
            f, at, until = await panel._scope(db)
            item = _check(read, f, ref, at)
            terms = item.terms
            row = await db.get(Row, (*f.owner.key, ref), populate_existing=True)
            if row:
                _match(row, f, at)
                if (
                    confirm != row.terms_ref
                    or item.confirmation != row.terms_ref
                    or not terms.matches_record(f, row.terms_ref)
                    or terms.deadline != row.deadline
                    or terms.cadence != row.cadence
                ):
                    raise WorkError("intent_conflict")
                at = await authority.now(db)
                if (
                    at >= min(until, item.until)
                    or authority.current_at(panel.policy, f.owner, f.epoch, at) != f
                    or not item.profile.can_show_card
                    or item.profile.source != "AVAILABLE"
                ):
                    raise WorkError("not_permitted")
                return Answer(_status(row, at))
            key = terms.identity(f)
            if confirm is not None and (confirm != key or item.confirmation != key):
                raise WorkError("confirmation_required")
            if terms.target.zone != panel.ctx.effective_zone_id or at >= terms.deadline:
                return Answer("unavailable")
            profile = item.profile
            if not profile.can_show_card or profile.source != "AVAILABLE":
                return Answer("unavailable")
            epoch = await authority.guard(db, f)
            valid = min(until, terms.deadline, item.until)
            q = terms.question()
            evidence = await assess(db, panel.ctx, q, until=valid)
            if evidence.basis is None or not evidence.supports(panel.ctx, q, until=valid):
                return Answer("unknown")
            p = _project(item, evidence.basis)
            if p is None:
                return Answer("unknown")
            snap = _Snapshot(f, item, p, 0, valid)
            if source is not None:
                if snap != source or result is None or monotonic() >= end:
                    return Answer("unknown")
                await _final(db, panel.policy, read, snap)
                if result.witness and not verified_return(p, result, None):
                    return Answer("unknown")
                if terms.condition is None:
                    return Answer("clarify", result.witness)
                if result.witness:
                    return Answer("current", result.witness)
                if result.status != "impossible":
                    return Answer("unknown")
                at = await authority.now(db)
                if profile.admit is not True or not _capacity(
                    profile, terms, at, min(epoch.ends_at, f.valid_until)
                ):
                    return Answer("unavailable")
                if confirm is None:
                    return Answer("confirm", offer=key)
                db.add(
                    Row(
                        account_ref=f.owner.account,
                        self_person_ref=f.owner.person,
                        watch_ref=ref,
                        epoch=f.epoch,
                        generation=f.generation,
                        history_ref=f.history,
                        terms_ref=key,
                        admitted_at=at,
                        deadline=terms.deadline,
                        cadence=terms.cadence,
                        state="ACTIVE",
                        changed_at=at,
                        position=0,
                    )
                )
                await db.flush()
                await _final(db, panel.policy, read, snap)
                return Answer("active")
            source = snap
        result = await asyncio.to_thread(_calculate, source.problem, end)
    raise AssertionError("unreachable")


def _deadline(seconds: float) -> float:
    if isinstance(seconds, bool) or not 0 < seconds <= 3:
        raise WorkError("invalid_budget")
    return monotonic() + seconds


def _status(row: Row, at: datetime) -> Literal["active", "stopped", "expired", "published"]:
    if row.state == "PUBLISHED":
        return "published"
    if row.state == "STOPPED":
        return "stopped"
    if row.state == "EXPIRED" or at >= row.deadline:
        return "expired"
    return "active"


async def sample(
    factory: async_sessionmaker[AsyncSession],
    policy: Policy,
    f: Fence,
    ref: UUID,
    read: Reader,
    *,
    seconds: float = 1.5,
) -> Answer:
    """Consume at most one scheduled position. A later worker fences a late result."""
    end = _deadline(seconds)
    source = None
    result = None
    for _ in range(2):
        if monotonic() >= end:
            return Answer("unknown")
        async with authority.write_transaction(factory, end) as db:
            at, until = await _guard(db, policy, f)
            row = await db.get(Row, (*f.owner.key, ref), populate_existing=True)
            if row is None:
                raise WorkError("missing")
            _match(row, f, at)
            state = _status(row, at)
            if state != "active":
                if state == "expired" and row.state == "ACTIVE":
                    row.state, row.changed_at = "EXPIRED", at
                return Answer(state)
            position = _position(row.admitted_at, at, row.cadence)
            if source is None:
                if position <= row.position:
                    return Answer("waiting")
            elif position != source.position or row.position != source.position:
                return Answer("unknown")
            item = _check(read, f, ref, at, committed=True)
            terms = item.terms
            profile = item.profile
            if (
                item.confirmation != row.terms_ref
                or not terms.matches_record(f, row.terms_ref)
                or terms.condition != "all_sittings"
                or terms.deadline != row.deadline
                or terms.cadence != row.cadence
                or not _capacity(profile, terms, row.admitted_at, until)
            ):
                raise WorkError("not_permitted")
            if source is None:
                # Reserve this ordinal before releasing the lock for the solver.
                # A crash or inconclusive result spends this check, not the alert.
                row.position, row.changed_at = position, at
            # A sample does not imply continuous coverage of missed positions.
            valid = min(
                until,
                row.deadline,
                item.until,
                row.admitted_at + timedelta(seconds=(position + 1) * row.cadence),
            )
            evidence = await assess_scheduled(db, _Held(row, terms, f, valid))
            if not evidence.complete or evidence.basis is None:
                return Answer("unknown")
            p = _project(item, evidence.basis)
            if p is None:
                return Answer("unknown")
            snap = _Snapshot(f, item, p, position, valid)
            if source is not None:
                if source != snap or result is None or monotonic() >= end:
                    return Answer("unknown")
                plan = result.witness
                if plan is not None and not verified_return(p, result, None):
                    return Answer("unknown")
                if plan is None and result.status != "impossible":
                    return Answer("unknown")
                row.changed_at = await authority.now(db)
                if row.changed_at >= valid:
                    raise WorkError("stale_sample")
                if plan is not None:
                    row.slots = [s.slot for s in plan.sittings]
                    row.starts = [s.start for s in plan.sittings]
                    row.ends = [s.end for s in plan.sittings]
                    row.basis_ref = p.revision
                    row.card_ref = plan_receipt(row)
                    row.state = "PUBLISHED"
                await db.flush()
                await _final(db, policy, read, snap)
                return Answer("published" if plan else "active", receipt=row.card_ref)
            source = snap
        result = await asyncio.to_thread(_calculate, source.problem, end)
    raise AssertionError("unreachable")


async def consult(panel: Panel, ref: UUID, read: Reader) -> Answer:
    """Only reconstruct the published placements, never alternative free time."""
    async with panel.factory.begin() as db:
        f, at, until = await panel._scope(db)
        row = await db.get(Row, (*f.owner.key, ref), populate_existing=True)
        if row is None:
            raise WorkError("missing")
        _match(row, f, at)
        if row.state != "PUBLISHED":
            return Answer(_status(row, at))
        item = _check(read, f, ref, at, committed=True)
        terms = item.terms
        if (
            not item.profile.can_show_card
            or item.profile.source != "AVAILABLE"
            or item.confirmation != row.terms_ref
            or not terms.matches_record(f, row.terms_ref)
            or terms.deadline != row.deadline
            or terms.cadence != row.cadence
            or terms.target.zone != panel.ctx.effective_zone_id
            or not row.starts
            or not row.ends
            or not row.slots
            or not row.basis_ref
            or row.card_ref != plan_receipt(row)
            or at >= min(row.starts)
        ):
            return Answer("unavailable")
        valid = min(until, item.until, min(row.starts))
        q = terms.question()
        evidence = await assess(db, panel.ctx, q, until=valid)
        if evidence.basis is None or not evidence.supports(panel.ctx, q, until=valid):
            return Answer("unavailable")
        p = _project(item, evidence.basis)
        if p is None:
            return Answer("unavailable")
        try:
            proof = verify(
                p,
                tuple(
                    Sitting(slot, a, a + MINUTE * p.preparation, b)
                    for slot, a, b in zip(row.slots, row.starts, row.ends, strict=True)
                ),
            )
        except ValueError:
            return Answer("unavailable")
        await _final(db, panel.policy, read, _Snapshot(f, item, p, row.position, valid))
        return Answer("published", plan=proof, receipt=row.card_ref)


async def stop(panel: Panel, ref: UUID) -> Answer:
    """Stopping does not require the catalog to remain available."""
    async with authority.write_transaction(panel.factory) as db:
        f, at, _ = await panel._scope(db, stop=True)
        row = await db.get(Row, (*f.owner.key, ref), populate_existing=True)
        if row is None:
            raise WorkError("missing")
        _match(row, f, at)
        state = _status(row, at)
        if state == "active":
            row.state, row.changed_at = "STOPPED", at
            return Answer("stopped")
        return Answer(state)
