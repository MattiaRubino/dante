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
from dante.platform.time import InvalidTimeZoneError

from .authority import Authority, Owner, Policy, WorkError, authorized, guard
from .mandates import Control, Mandate, intent, kind


@dataclass(frozen=True, slots=True)
class Status:
    clause: UUID
    decided: datetime
    watch: UUID
    revision: int
    deadline: datetime
    state: str
    card: UUID | None


@dataclass(frozen=True, slots=True)
class Proof:
    watch: Watch
    revisions: tuple[Revision, ...]
    card: Publication | None
    observation: Check | None


def _matches_command(w: Watch, revision: Revision, command: Command) -> bool:
    """Rebuild the original instruction, including the deadline at that revision."""
    action: Mandate | Control
    try:
        if revision.revision == 1:
            action = Mandate(
                w.starts_at,
                w.ends_at,
                w.duration_seconds,
                w.zone,
                revision.deadline,
                w.cadence_seconds,
                w.node_limit,
                w.unit_limit,
                w.exam_limit,
            )
        else:
            action = Control(
                w.watch_ref,
                revision.revision - 1,
                None if revision.decision == "STOPPED" else revision.deadline,
            )
    except InvalidTimeZoneError, WorkError:
        return False
    return command.kind == kind(action) and command.intent == intent(action)


async def load_proofs(
    db: AsyncSession, owner: Owner, epochs: dict[UUID, int], at: datetime
) -> dict[UUID, Proof]:
    """Read under the caller's epoch grants. Lock roots before reading their evidence."""
    if not epochs:
        return {}
    roots = (
        await db.scalars(
            select(Watch)
            .where(
                Watch.account_ref == owner.account,
                Watch.self_person_ref == owner.person,
                Watch.watch_ref.in_(epochs.keys()),
            )
            .order_by(Watch.watch_ref)
            .with_for_update(read=True)
            .execution_options(populate_existing=True)
        )
    ).all()
    if len(roots) != len(epochs) or any(row.epoch != epochs[row.watch_ref] for row in roots):
        raise WorkError("unproven_watch")
    watches = {w.watch_ref: w for w in roots}
    history: dict[UUID, list[Revision]] = {ref: [] for ref in epochs}
    rows = await db.execute(
        select(Revision, Command)
        .join(Command)
        .where(
            Revision.account_ref == owner.account,
            Revision.self_person_ref == owner.person,
            Revision.watch_ref.in_(epochs.keys()),
        )
        .order_by(Revision.watch_ref, Revision.revision)
        .execution_options(populate_existing=True)
    )
    for revision, command in rows:
        chain = history[revision.watch_ref]
        previous = chain[-1] if chain else None
        watch = watches[revision.watch_ref]
        if (
            command.epoch != epochs[revision.watch_ref]
            or revision.revision != len(chain) + 1
            or not command.issued_at <= revision.recorded_at < command.expires_at
            or revision.recorded_at > at
            or revision.deadline > watch.starts_at
            or (revision.decision != "STOPPED" and revision.recorded_at >= revision.deadline)
            or (
                previous is not None
                and (
                    previous.decision == "STOPPED"
                    or revision.recorded_at < previous.recorded_at
                    or (
                        revision.decision == "REVISED" and revision.recorded_at >= previous.deadline
                    )
                    or (revision.decision == "STOPPED" and revision.deadline != previous.deadline)
                )
            )
            or not _matches_command(watch, revision, command)
        ):
            raise WorkError("unproven_watch")
        chain.append(revision)
    published = await db.execute(
        select(Publication, Check)
        .outerjoin(Check)
        .where(
            Publication.account_ref == owner.account,
            Publication.self_person_ref == owner.person,
            Publication.watch_ref.in_(epochs.keys()),
        )
        .execution_options(populate_existing=True)
    )
    cards = {card.watch_ref: (card, observation) for card, observation in published}
    result = {}
    for w in roots:
        chain = history[w.watch_ref]
        if (
            len(chain) != w.revision
            or not chain
            or chain[0].envelope_ref != w.envelope_ref
            or chain[0].recorded_at != w.anchor_at
        ):
            raise WorkError("unproven_watch")
        current = chain[-1]
        card, observation = cards.get(w.watch_ref, (None, None))
        if (
            current.deadline != w.deadline
            or (current.decision == "STOPPED") != (w.state == "STOPPED")
            or (w.state == "PUBLISHED") != (card is not None)
            or (w.state == "EXPIRED" and at < w.deadline)
        ):
            raise WorkError("unproven_terminal")
        if card and (
            not observation
            or observation.state != "WINDOW"
            or observation.revision != w.revision
            or not observation.observed_at
            or not w.starts_at <= card.window_start < card.window_end <= w.ends_at
            or (card.window_end - card.window_start).total_seconds() < w.duration_seconds
            or not current.recorded_at <= observation.observed_at <= card.decided_at < w.deadline
            or card.decided_at > at
            or (w.opened_at is not None and not card.decided_at <= w.opened_at <= at)
        ):
            raise WorkError("unproven_publication")
        result[w.watch_ref] = Proof(w, tuple(chain), card, observation)
    return result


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
    at = await authorized(db, authority, f, epoch, control=True)
    receipt = await db.scalar(
        select(Revision).where(
            Revision.account_ref == owner.account,
            Revision.self_person_ref == owner.person,
            Revision.envelope_ref == envelope,
        )
    )
    if not receipt:
        raise WorkError("outcome_unknown")
    proof = (await load_proofs(db, owner, {receipt.watch_ref: cmd.epoch}, at))[receipt.watch_ref]
    w, card = proof.watch, proof.card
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
