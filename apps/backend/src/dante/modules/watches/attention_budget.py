"""Serialized, private attention receipts. There is deliberately no sending adapter."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid7

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.attention import (
    Decision,
    Limits,
    Opportunity,
    Route,
    absolute_time,
    interrupt,
)
from dante.platform.database.mappings.attention import AttentionEntryRow as Entry

from . import authority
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

    def __post_init__(self) -> None:
        if self.focus_until is not None and self.focus_until.utcoffset() is not None:
            object.__setattr__(self, "focus_until", absolute_time(self.focus_until))


async def reserve(
    panel: Panel,
    item: Opportunity,
    current: Callable[[], Permission | None],
    *,
    verify_source: Callable[[AsyncSession, Fence, datetime], Awaitable[bool]] | None = None,
) -> Decision:
    # Take the same account lock as topic changes and dismissals before inspecting
    # either dimension. A release must have positive proof of non-dispatch.
    owner = panel.owner
    async with panel.factory.begin() as db:
        fence, _, until = await panel._scope(db)
        topic = await get(db, owner, "TOPIC", item.topic)
        permitted = await get(db, owner, "TOPIC", item.permission)
        card = await get(db, owner, "PANEL", item.key)
        old = await get(db, owner, "SLOT", item.key)
        if old is not None and old.state != "RELEASED":
            return Decision(Route.DROP, "consumed")
        grant = current()
        if (
            grant is None
            or grant.item != item
            or topic is None
            or topic.state != "ON"
            or topic.version_ref != grant.topic_version
            or permitted is None
            or permitted.state != "ON"
            or permitted.basis_ref != topic.version_ref
            or card is not None
        ):
            return Decision(Route.DROP, "not_permitted")
        if verify_source and not await verify_source(db, fence, until):
            return Decision(Route.DROP, "not_permitted")
        limits = grant.limits
        at = await authority.now(db)
        rows = (
            (
                await db.execute(
                    select(Entry.topic_ref, Entry.changed_at).where(
                        Entry.account_ref == owner.account,
                        Entry.self_person_ref == owner.person,
                        Entry.kind == "SLOT",
                        Entry.state != "RELEASED",
                        Entry.changed_at > at - max(limits.window, limits.separation),
                    )
                )
            )
            .tuples()
            .all()
        )
        at = await authority.now(db)
        profile = panel.policy.profile(fence, None)
        if (
            at >= until
            or panel.policy.current(owner, fence.epoch) != fence
            or current() != grant
            or profile.revoked is not False
            or profile.controls is not True
            or profile.source != "AVAILABLE"
        ):
            return Decision(Route.DROP, "revoked")
        decision = interrupt(
            item, owner.person, limits, at, rows, urgent=grant.urgent, focus_until=grant.focus_until
        )
        if decision.route is Route.INTERRUPT:
            if old is None:
                db.add(
                    entry(
                        owner,
                        "SLOT",
                        item.key,
                        item.topic,
                        limits.revision,
                        "RESERVED",
                        at,
                        item.deadline,
                    )
                )
            else:
                old.state = "RESERVED"
                old.changed_at, old.version_ref, old.basis_ref, old.use_before = (
                    at,
                    uuid7(),
                    limits.revision,
                    item.deadline,
                )
            await db.flush()
            if verify_source and not await verify_source(db, fence, until):
                await db.rollback()
                return Decision(Route.DROP, "revoked")
            checked = await authority.now(db)
            latest = panel.policy.profile(fence, None)
            if (
                checked < at
                or checked >= until
                or panel.policy.current(owner, fence.epoch) != fence
                or current() != grant
                or latest.revoked is not False
                or latest.controls is not True
                or latest.source != "AVAILABLE"
            ):
                await db.rollback()
                return Decision(Route.DROP, "revoked")
            final = interrupt(
                item,
                owner.person,
                limits,
                checked,
                rows,
                urgent=grant.urgent,
                focus_until=grant.focus_until,
            )
            if final.route is not Route.INTERRUPT:
                await db.rollback()
                return final
        return decision


async def reconcile(
    panel: Panel, ref: UUID, revision: UUID, result: Literal["RELEASED", "UNKNOWN", "ACCEPTED"]
) -> None:
    async with panel.factory.begin() as db:
        _, now, _ = await panel._scope(db, stop=True)
        slot = await get(db, panel.owner, "SLOT", ref)
        if not slot or slot.version_ref != revision or slot.state not in ("RESERVED", "UNKNOWN"):
            raise WorkError("revision_conflict")
        slot.state = result
        # A late acknowledgement must never shorten the occupied interval.
        slot.changed_at = max(now, slot.changed_at)
        slot.version_ref = uuid7()
