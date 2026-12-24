"""Read the command and its current proven state without advancing the queue."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.watches import (
    PrivateWatchRow as Watch,
)
from dante.platform.database.mappings.watches import (
    WatchCheckRow as Check,
)
from dante.platform.database.mappings.watches import (
    WatchCommandRow as Command,
)
from dante.platform.database.mappings.watches import (
    WatchPublicationRow as Publication,
)
from dante.platform.database.mappings.watches import (
    WatchRevisionRow as Revision,
)

from .authority import Authority, Owner, Policy, WorkError, authorized, guard


@dataclass(frozen=True, slots=True)
class Status:
    clause: UUID
    decided: datetime
    watch: UUID
    revision: int
    deadline: datetime
    state: str
    card: UUID | None


async def lookup(
    db: AsyncSession, authority: Authority | None, owner: Owner, envelope: UUID
) -> Status:
    cmd = await db.get(Command, (*owner.key, envelope))
    if not cmd:
        raise WorkError("missing")
    f = authority.current(owner, cmd.epoch) if authority else None
    if authority is None or f is None or f.owner != owner or f.epoch != cmd.epoch:
        raise WorkError("unproven_history")
    epoch = await guard(db, f, control=True)
    await authorized(db, authority, f, epoch, control=True)
    receipt = await db.scalar(
        select(Revision).where(
            Revision.account_ref == owner.account,
            Revision.self_person_ref == owner.person,
            Revision.envelope_ref == envelope,
        )
    )
    if not receipt:
        raise WorkError("outcome_unknown")
    key = (*owner.key, receipt.watch_ref)
    w = await db.get(Watch, key, with_for_update={"read": True}, populate_existing=True)
    if (
        w is None
        or w.epoch != cmd.epoch
        or (cmd.kind == "CREATE" and (w.envelope_ref != envelope or receipt.decision != "ACCEPTED"))
    ):
        raise WorkError("unproven_watch")
    current = await db.get(Revision, (*key, w.revision))
    card = await db.get(Publication, key)
    if (
        current is None
        or current.deadline != w.deadline
        or (current.decision == "STOPPED") != (w.state == "STOPPED")
        or (w.state == "PUBLISHED") != (card is not None)
    ):
        raise WorkError("unproven_terminal")
    if (
        w.state == "EXPIRED"
        and await authorized(db, authority, f, epoch, control=True) < w.deadline
    ):
        raise WorkError("unproven_terminal")
    if card:
        observation = await db.get(Check, (*key, card.check_ref))
        if (
            not observation
            or observation.state != "WINDOW"
            or observation.revision != w.revision
            or not observation.observed_at
            or not w.starts_at <= card.window_start < card.window_end <= w.ends_at
            or (card.window_end - card.window_start).total_seconds() < w.duration_seconds
            or not observation.observed_at <= card.decided_at < w.deadline
        ):
            raise WorkError("unproven_publication")
    await authorized(db, authority, f, epoch, control=True)
    # A control-only authority can prove the mandate, never the card.
    visible = (
        card is not None
        and isinstance(authority, Policy)
        and authority.profile(f, w.watch_ref).can_show_card
    )
    return Status(
        cmd.clause_ref,
        receipt.recorded_at,
        w.watch_ref,
        w.revision,
        w.deadline,
        w.state,
        card.card_ref if card and visible else None,
    )


async def for_turn(
    db: AsyncSession, authority: Authority | None, account: UUID, turn: UUID
) -> list[Status]:
    rows = (
        await db.execute(
            select(Command.self_person_ref, Command.envelope_ref)
            .where(
                Command.account_ref == account, Command.turn_ref == turn, Command.kind == "CREATE"
            )
            .order_by(Command.issued_at, Command.envelope_ref)
        )
    ).all()
    return [
        await lookup(db, authority, Owner(account, person), envelope) for person, envelope in rows
    ]
