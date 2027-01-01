"""Serialized, private attention receipts. There is deliberately no sending adapter."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID, uuid7

from sqlalchemy import ColumnElement, any_, bindparam, or_, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.attention import (
    Decision,
    Limits,
    Opportunity,
    Route,
    SlotHistory,
    Timing,
    absolute_time,
    digest,
    interrupt,
)
from dante.platform.database.mappings.attention import AttentionEntryRow as Entry

from . import authority
from .attention_recovery import settlement_version
from .authority import Fence, Owner, WorkError
from .panel import Panel


def entry(
    owner: Owner,
    kind: str,
    key: UUID,
    topic: UUID,
    basis: UUID,
    state: str,
    at: datetime,
    deadline: datetime | None = None,
) -> Entry:
    return Entry(
        account_ref=owner.account,
        self_person_ref=owner.person,
        kind=kind,
        entry_ref=key,
        topic_ref=topic,
        version_ref=uuid7(),
        basis_ref=basis,
        state=state,
        recorded_at=at,
        changed_at=at,
        use_before=deadline,
    )


async def get(db: AsyncSession, owner: Owner, kind: str, ref: UUID) -> Entry | None:
    return await db.get(Entry, (*owner.key, kind, ref), populate_existing=True)


@dataclass(frozen=True, slots=True)
class Permission:
    """Snapshot from the independent authority, never accepted over HTTP."""

    limits: Limits
    topic_version: UUID
    item: Opportunity
    urgent: bool
    focus_until: datetime | None = None
    timing: Timing | None = None

    def __post_init__(self) -> None:
        if self.focus_until is not None and self.focus_until.utcoffset() is not None:
            object.__setattr__(self, "focus_until", absolute_time(self.focus_until))

    def cutoff(self) -> datetime | None:
        return self.item.deadline if self.timing is None else self.timing.cutoff(self.item.deadline)


@dataclass(frozen=True, slots=True)
class Selection:
    decision: Decision
    key: UUID | None = None
    revision: UUID | None = None


type Verification = Callable[[AsyncSession, Fence, datetime], Awaitable[bool]]


def _allowed(panel: Panel, fence: Fence, at: datetime) -> bool:
    if not authority.permits_at(panel.policy, fence, at):
        return False
    profile = panel.policy.profile(fence, None)
    return (
        profile.revoked is False
        and profile.controls is True
        and profile.check is True
        and profile.expose is True
        and profile.publish is True
        and profile.source == "AVAILABLE"
    )


async def _eligible(
    db: AsyncSession, owner: Owner, grants: tuple[Permission, ...], now: datetime
) -> tuple[dict[UUID, Permission], dict[UUID, Entry]]:
    # All account keys are bound parameters, regardless of the number of sources.
    candidates = [
        grant
        for grant in grants
        if grant.item.eligible(owner.person, now)
        and grant.limits.topic == grant.item.topic
        and grant.urgent is True
    ]
    if not candidates:
        return {}, {}
    keys = {g.item.key for g in candidates}
    causes = {g.item.cause_ref for g in candidates}
    topics = {k for g in candidates for k in (g.item.topic, g.item.permission)}

    def identities(values: set[UUID]) -> ColumnElement[bool]:
        return any_(bindparam(None, list(values), type_=ARRAY(PG_UUID(as_uuid=True))))

    rows = await db.scalars(
        select(Entry)
        .where(
            Entry.account_ref == owner.account,
            Entry.self_person_ref == owner.person,
            or_(
                (Entry.kind == "TOPIC") & (Entry.entry_ref == identities(topics)),
                (Entry.kind == "SLOT") & (Entry.entry_ref == identities(keys)),
                (Entry.kind == "PANEL")
                & or_(
                    (Entry.entry_ref == identities(keys | causes)),
                    (Entry.version_ref == identities(causes)),
                ),
            ),
        )
        .execution_options(populate_existing=True)
    )
    controls: dict[UUID, Entry] = {}
    slots: dict[UUID, Entry] = {}
    outputs: set[UUID] = set()
    for row in rows:
        if row.kind == "TOPIC":
            controls[row.entry_ref] = row
        elif row.kind == "SLOT":
            slots[row.entry_ref] = row
        else:
            outputs.update((row.entry_ref, row.version_ref))
    eligible: dict[UUID, Permission] = {}
    disputed: set[UUID] = set()
    for grant in candidates:
        item = grant.item
        topic = controls.get(item.topic)
        origin = controls.get(item.permission)
        slot = slots.get(item.key)
        if (
            topic is None
            or topic.state != "ON"
            or topic.version_ref != grant.topic_version
            or origin is None
            or origin.state != "ON"
            or origin.basis_ref != topic.version_ref
            or (slot is not None and slot.state != "RELEASED")
            or item.key in outputs
            or item.cause_ref in outputs
        ):
            continue
        old = eligible.setdefault(item.key, grant)
        # Equivalent aliases can differ only in provenance. A conflicting
        # material revision, policy or effective deadline suspends the key.
        alias = replace(
            item, origin=old.item.origin, cause=old.item.cause, cause_ref=old.item.cause_ref
        )
        if replace(grant, item=alias) != old:
            disputed.add(item.key)
        elif (item.origin, item.cause_ref) < (old.item.origin, old.item.cause_ref):
            eligible[item.key] = grant
    for key in disputed:
        del eligible[key]
    # All topics spend the same personal capacity. Inconsistent views
    # of that capacity must not let the most permissive snapshot win.
    personal = {
        (g.limits.window, g.limits.separation, g.limits.personal) for g in eligible.values()
    }
    policies: dict[UUID, Limits] = {}
    if len(personal) > 1 or any(
        policies.setdefault(g.item.topic, g.limits) != g.limits for g in eligible.values()
    ):
        return {}, {}
    return eligible, slots


async def _history(
    db: AsyncSession, owner: Owner, now: datetime, grants: dict[UUID, Permission]
) -> tuple[SlotHistory, UUID | None]:
    horizon = max(max(g.limits.window, g.limits.separation) for g in grants.values())
    active = (
        Entry.account_ref == owner.account,
        Entry.self_person_ref == owner.person,
        Entry.kind == "SLOT",
        Entry.state != "RELEASED",
    )
    # Preserve the last topic for rotation even across an empty rolling window.
    last = (
        select(Entry.entry_ref)
        .where(*active)
        .order_by(Entry.changed_at.desc(), Entry.version_ref.desc())
        .limit(1)
        .correlate(None)
        .scalar_subquery()
    )
    rows = (
        (
            await db.execute(
                select(Entry.topic_ref, Entry.changed_at)
                .where(*active, or_(Entry.changed_at > now - horizon, Entry.entry_ref == last))
                .order_by(Entry.changed_at.desc(), Entry.version_ref.desc())
            )
        )
        .tuples()
        .all()
    )
    return SlotHistory(rows), rows[0][0] if rows else None


def _choose(
    person: UUID,
    eligible: dict[UUID, Permission],
    now: datetime,
    history: SlotHistory,
    last_topic: UUID | None,
) -> Selection:
    ready = []
    waiting: datetime | None = None
    for grant in eligible.values():
        end = grant.cutoff()
        if end is None:
            continue
        projected = replace(grant.item, deadline=end)
        result = interrupt(
            projected,
            person,
            grant.limits,
            now,
            history,
            urgent=grant.urgent,
            focus_until=grant.focus_until,
            exposure=grant.timing.after if grant.timing and grant.timing.after else timedelta(),
        )
        if result.route is Route.INTERRUPT:
            ready.append(projected)
        elif result.retry is not None and (waiting is None or result.retry < waiting):
            waiting = result.retry
    if ready:
        first = digest(ready, person, now, last_topic=last_topic)[0]
        return Selection(Decision(Route.INTERRUPT, "reserve"), first.key)
    if waiting is not None:
        return Selection(Decision(Route.DEFER, "attention", waiting))
    return Selection(Decision(Route.DROP, "not_permitted"))


async def reserve_next(
    panel: Panel,
    current: Callable[[], tuple[Permission, ...]],
    *,
    limit: int,
) -> Selection:
    """Arbitrate one bounded local snapshot. No send and no per-candidate transaction."""
    return await _reserve(panel, current, limit, None)


async def reserve(
    panel: Panel,
    item: Opportunity,
    current: Callable[[], Permission | None],
    *,
    verify_source: Verification | None = None,
) -> Decision:
    def one() -> tuple[Permission, ...]:
        grant = current()
        return (grant,) if grant and grant.item == item else ()

    return (await _reserve(panel, one, 1, verify_source)).decision


async def _reserve(
    panel: Panel,
    current: Callable[[], tuple[Permission, ...]],
    limit: int,
    verify_source: Verification | None,
) -> Selection:
    owner = panel.owner
    denied = Selection(Decision(Route.DROP, "not_permitted"))
    async with panel.factory.begin() as db:
        fence, start, until = await panel._scope(db)
        if (
            start >= until
            or not _allowed(panel, fence, start)
            or type(limit) is not int
            or limit < 1
        ):
            return denied
        grants = current()
        if not isinstance(grants, tuple) or not 0 < len(grants) <= limit:
            return denied
        eligible, slots = await _eligible(db, owner, grants, start)
        if not eligible:
            return denied
        try:
            history, last_topic = await _history(db, owner, start, eligible)
        except OverflowError, ValueError:
            return denied

        async def review(previous: datetime) -> tuple[Selection, datetime]:
            now = await authority.now(db)
            if (
                not previous <= now < until
                or not _allowed(panel, fence, now)
                or current() != grants
            ):
                return denied, now
            choice = _choose(owner.person, eligible, now, history, last_topic)
            if choice.key is not None and verify_source:
                end = eligible[choice.key].cutoff()
                if end is None or not await verify_source(db, fence, min(until, end)):
                    return denied, now
                checked = await authority.now(db)
                if (
                    not now <= checked < until
                    or not _allowed(panel, fence, checked)
                    or current() != grants
                ):
                    return denied, checked
                return _choose(owner.person, eligible, checked, history, last_topic), checked
            return choice, now

        selected, at = await review(start)
        if selected.key is None:
            return selected
        grant = eligible[selected.key]
        item = grant.item
        slot = slots.get(selected.key)
        if slot is None:
            slot = entry(
                owner,
                "SLOT",
                item.key,
                item.topic,
                grant.limits.revision,
                "RESERVED",
                at,
                grant.cutoff(),
            )
            db.add(slot)
        else:
            slot.state = "RESERVED"
            slot.changed_at, slot.version_ref, slot.basis_ref, slot.use_before = (
                at,
                uuid7(),
                grant.limits.revision,
                grant.cutoff(),
            )
        await db.flush()
        final, _ = await review(at)
        if final != selected:
            await db.rollback()
            # Never substitute a different winner for the row just written.
            return denied if final.key is not None else final
        return replace(selected, revision=slot.version_ref)


type Settlement = Literal["RELEASED", "UNKNOWN", "ACCEPTED"]


@dataclass(frozen=True, slots=True)
class AttemptReceipt:
    """Final evidence from the trusted owner. Rejection proves absence of effect."""

    key: UUID
    attempt: UUID
    outcome: Literal["ACCEPTED", "REJECTED"]


async def settle_attempt(
    panel: Panel, selection: Selection, receipt: AttemptReceipt | None
) -> None:
    """Settle an existing attempt only. No fallback, send, retry or device selection."""
    key, attempt = selection.key, selection.revision
    if not key or not attempt or selection.decision.route is not Route.INTERRUPT:
        raise WorkError("revision_conflict")
    result: Settlement = "UNKNOWN"
    if receipt is not None:
        if (
            receipt.key != key
            or receipt.attempt != attempt
            or receipt.outcome not in ("ACCEPTED", "REJECTED")
        ):
            raise WorkError("revision_conflict")
        result = "ACCEPTED" if receipt.outcome == "ACCEPTED" else "RELEASED"
    await _settle(panel, key, attempt, result, correlated=True)


async def reconcile(panel: Panel, ref: UUID, revision: UUID, result: Settlement) -> None:
    """A local reservation can be returned before use. Uncertainty needs evidence."""
    await _settle(panel, ref, revision, result, correlated=False)


async def _settle(
    panel: Panel, ref: UUID, attempt: UUID, result: Settlement, *, correlated: bool
) -> None:
    # Preserve the relationship to the original attempt across process restarts.
    # This is a version identity only. It grants no right to send or to read.
    def version(state: Settlement) -> UUID:
        return settlement_version(ref, attempt, state)

    async with panel.factory.begin() as db:
        _, now, _ = await panel._scope(db, stop=True)
        slot = await get(db, panel.owner, "SLOT", ref)
        if not slot:
            raise WorkError("revision_conflict")
        if correlated and slot.state == result and slot.version_ref == version(result):
            return
        initial = slot.state == "RESERVED" and slot.version_ref == attempt
        late = correlated and slot.state == "UNKNOWN" and slot.version_ref == version("UNKNOWN")
        if not (initial or late):
            raise WorkError("revision_conflict")
        slot.state = result
        # A late acknowledgement must never shorten the occupied interval.
        slot.changed_at = max(now, slot.changed_at)
        slot.version_ref = version(result)
