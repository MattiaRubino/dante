"""C24 private work recovery. A restored epoch has no automatic path back to OPEN."""

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.attention import PlanWatchRow
from dante.platform.database.mappings.watches import PrivateWatchRow as Watch
from dante.platform.database.mappings.watches import WatchEpochRow as Epoch

from . import authority as clock
from . import capacity
from .attention_recovery import Inventory, inventory
from .authority import Authority, Fence, Owner, WorkError, authorized, guard, lock_owner
from .receipts import Proof, load_proofs, plan_receipt
from .sampling import progress, summarize


@dataclass(frozen=True, slots=True)
class Continuity:
    """Independent, process-local evidence for one history. No database self-certification."""

    grant: Fence
    primary_exclusive: bool
    commits_complete: bool
    revocations_complete: bool
    outputs_complete: bool
    restored: bool

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        if self.restored is not False or any(
            flag is not True
            for flag in (
                self.primary_exclusive,
                self.commits_complete,
                self.revocations_complete,
                self.outputs_complete,
            )
        ):
            return None
        return self.grant if (owner, epoch) == (self.grant.owner, self.grant.epoch) else None


async def isolate_restored(db: AsyncSession, history: UUID) -> int:
    """Owner-only recovery step before runtime access. Invalidate every prior lease."""
    result = await db.scalars(
        update(Epoch)
        .where(Epoch.history_ref == history, Epoch.state != "ISOLATED")
        .values(state="ISOLATED", generation=Epoch.generation + 1)
        .returning(Epoch.epoch)
    )
    return len(result.all())


async def _verified_batch(
    db: AsyncSession, owner: Owner, epochs: dict[UUID, int], at: datetime
) -> dict[UUID, Proof]:
    if not epochs:
        return {}
    proofs = await load_proofs(db, owner, epochs, at)
    checks = await progress(db, owner, tuple(epochs), at)
    for proof in proofs.values():
        summarize(proof, checks)
    return proofs


async def preflight(db: AsyncSession, authority: Authority, f: Fence) -> int:
    """Validate persisted receipts and quota conservation before a worker can resume.

    Scan one scope on the primary under the same root barrier as its writers.
    No issuance, restoration, compensation, dispatch or automatic repair.
    """
    epoch = await guard(db, f)
    await lock_owner(db, f.owner)
    await authorized(db, authority, f, epoch)
    await _check_balance(db, f.owner, f.epoch)
    # Bounded batches under the owner lock. Do not retain a server cursor
    # while the same connection revalidates the commands and publications.
    cursor = None
    count = 0
    while True:
        query = select(Watch.watch_ref).where(
            Watch.account_ref == f.owner.account,
            Watch.self_person_ref == f.owner.person,
            Watch.epoch == f.epoch,
        )
        if cursor is not None:
            query = query.where(Watch.watch_ref > cursor)
        refs = (await db.scalars(query.order_by(Watch.watch_ref).limit(64))).all()
        at = await authorized(db, authority, f, epoch)
        proofs = await _verified_batch(db, f.owner, dict.fromkeys(refs, f.epoch), at)
        configured = capacity.configured(authority)
        for proof in proofs.values():
            w = proof.watch
            if (
                w.state == "ACTIVE"
                and w.deadline > at
                and (configured is None or w.execution_scope == configured.scope)
                and not capacity.matches(w, configured)
            ):
                raise WorkError("incompatible_capacity")
        count += len(refs)
        if len(refs) < 64:
            break
        cursor = refs[-1]
    boundary = capacity.configured(authority)
    if boundary is not None:
        await capacity.preflight(db, boundary)
    await authorized(db, authority, f, epoch)
    return count


async def _check_balance(db: AsyncSession, owner: Owner, epoch: int) -> None:
    # Group separately: joining deliveries directly to jobs would count a
    # convergent job more than once. One reservation decision must own each job.
    invalid = await db.scalar(
        text("""
        SELECT EXISTS (
          SELECT FROM dante.private_watch w
          WHERE w.account_ref=:account AND w.self_person_ref=:person AND w.epoch=:epoch
            AND (
              (SELECT w.nodes<>count(*) OR w.units<>coalesce(sum(j.units),0) FROM dante.watch_check j
                 WHERE (j.account_ref,j.self_person_ref,j.watch_ref)=(w.account_ref,w.self_person_ref,w.watch_ref))
              OR w.exams <> (SELECT count(*) FROM dante.watch_consumption c
                 WHERE (c.account_ref,c.self_person_ref,c.watch_ref)=(w.account_ref,w.self_person_ref,w.watch_ref))
              OR EXISTS (
                SELECT FROM dante.watch_check j
                WHERE (j.account_ref,j.self_person_ref,j.watch_ref)=(w.account_ref,w.self_person_ref,w.watch_ref)
                AND ((j.state IN ('HELD','DUE') AND (w.state<>'ACTIVE' OR j.revision<>w.revision))
                OR (SELECT count(*) FROM dante.watch_consumption c
                     WHERE (c.account_ref,c.self_person_ref,c.watch_ref,c.check_ref,c.revision,c.slot,c.units)=
                           (j.account_ref,j.self_person_ref,j.watch_ref,j.check_ref,j.revision,j.slot,j.units)
                     AND c.decision='RESERVED') <> 1)
              )
            )
        )
    """),
        {"account": owner.account, "person": owner.person, "epoch": epoch},
    )
    if invalid is not False:
        raise WorkError("unbalanced_reservations")


def _digest(*values: object) -> str:
    return sha256(json.dumps(values, separators=(",", ":"), default=str).encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class _Entry:
    watch: UUID
    revisions: tuple[str, ...]
    state: str
    card: UUID | None
    publication: str | None
    opened: datetime | None

    @classmethod
    def from_proof(cls, proof: Proof) -> _Entry:
        w, card = proof.watch, proof.card
        revisions = tuple(
            _digest(
                c.envelope_ref,
                c.turn_ref,
                c.request_ref,
                c.clause_ref,
                c.intent,
                c.issued_at.astimezone(UTC),
                c.expires_at.astimezone(UTC),
                r.decision,
                r.recorded_at.astimezone(UTC),
                r.deadline.astimezone(UTC),
                *(
                    (w.execution_scope, w.execution_revision, w.reserved_us)
                    if w.execution_scope is not None
                    else ()
                ),
            )
            for r, c in zip(proof.revisions, proof.commands, strict=True)
        )
        return cls(
            w.watch_ref,
            revisions,
            w.state,
            card.card_ref if card else None,
            _digest(
                card.check_ref,
                card.decided_at.astimezone(UTC),
                card.window_start.astimezone(UTC),
                card.window_end.astimezone(UTC),
            )
            if card
            else None,
            w.opened_at.astimezone(UTC) if w.opened_at else None,
        )

    def extends(self, previous: _Entry) -> bool:
        if self.revisions[: len(previous.revisions)] != previous.revisions:
            return False
        if previous.state == "ACTIVE":
            return True
        return (
            self.state == previous.state
            and self.revisions == previous.revisions
            and self.card == previous.card
            and self.publication == previous.publication
            and (previous.opened is None or self.opened == previous.opened)
        )


@dataclass(frozen=True, slots=True)
class _PlanEntry:
    watch: UUID
    admission: str
    position: int
    changed: datetime
    state: str
    card: UUID | None

    @classmethod
    def from_row(cls, row: PlanWatchRow, root: Epoch) -> _PlanEntry:
        if (
            row.history_ref != root.history_ref
            or row.generation > root.generation
            or (row.changed_at - row.admitted_at) // timedelta(seconds=row.cadence) < row.position
            or (row.state == "PUBLISHED" and row.card_ref != plan_receipt(row))
            or (row.state == "EXPIRED" and row.changed_at < row.deadline)
        ):
            raise WorkError("invalid_plan_history")
        return cls(
            row.watch_ref,
            _digest(
                row.terms_ref,
                row.generation,
                row.admitted_at.astimezone(UTC),
                row.deadline.astimezone(UTC),
                row.cadence,
            ),
            row.position,
            row.changed_at.astimezone(UTC),
            row.state,
            row.card_ref,
        )

    def extends(self, previous: _PlanEntry) -> bool:
        if previous.state != "ACTIVE":
            return self == previous
        return (
            self.admission == previous.admission
            and self.position >= previous.position
            and self.changed >= previous.changed
        )


async def _plan_inventory(db: AsyncSession, owner: Owner, root: Epoch) -> tuple[_PlanEntry, ...]:
    """The caller holds the epoch and owner barriers. Do not retain placements."""
    entries: list[_PlanEntry] = []
    while True:
        query = select(PlanWatchRow).where(
            PlanWatchRow.account_ref == owner.account,
            PlanWatchRow.self_person_ref == owner.person,
            PlanWatchRow.epoch == root.epoch,
        )
        if entries:
            query = query.where(PlanWatchRow.watch_ref > entries[-1].watch)
        batch = (
            await db.scalars(
                query.order_by(PlanWatchRow.watch_ref)
                .limit(64)
                .execution_options(populate_existing=True)
            )
        ).all()
        entries.extend(_PlanEntry.from_row(row, root) for row in batch)
        if len(batch) < 64:
            return tuple(entries)


@dataclass(frozen=True, slots=True)
class IsolatedCut:
    """Canonical evidence from a sealed private channel. Never an issuance grant."""

    owner: Owner
    history: UUID
    epoch: int
    generation: int
    entries: tuple[_Entry, ...]
    plans: tuple[_PlanEntry, ...]
    attention: Inventory

    @property
    def digest(self) -> str:
        return _digest(
            "watch-cut-v3",
            *self.owner.key,
            self.history,
            self.epoch,
            self.generation,
            [
                (e.watch, e.revisions, e.state, e.card, e.publication, e.opened)
                for e in self.entries
            ],
            [(p.watch, p.admission, p.position, p.changed, p.state, p.card) for p in self.plans],
            self.attention.records,
            self.attention.cursors,
        )


@dataclass(frozen=True, slots=True)
class Attestation:
    """Host-verified final head and exclusive replacement authority, outside both copies."""

    digest: str
    continuity: Continuity


@dataclass(frozen=True, slots=True)
class Reconciliation:
    """Historical dispositions only. No command, new lease or reactivation capability."""

    withdrawn: tuple[UUID, ...]
    published: tuple[tuple[UUID, UUID, datetime | None], ...]
    unresolved: tuple[UUID, ...]
    closed: tuple[UUID, ...]
    plan_states: tuple[tuple[UUID, str, UUID | None], ...]
    attention: Inventory


async def isolated_root(db: AsyncSession, owner: Owner, epoch: int) -> Epoch:
    """Hold the same quarantine and owner locks for every recovery inventory."""
    root = await db.get(
        Epoch, (*owner.key, epoch), with_for_update={"read": True}, populate_existing=True
    )
    if not root or root.state != "ISOLATED" or root.format_version != 1:
        raise WorkError("isolation_required")
    await lock_owner(db, owner)
    return root


def require_attestation(
    owner: Owner,
    epoch: int,
    history: UUID,
    generation: int,
    digest: str,
    witness: Attestation | None,
) -> Fence:
    """The caller checks the returned deadline after the last blocking operation."""
    if witness is None or witness.digest != digest:
        raise WorkError("unproven_history")
    grant = witness.continuity.grant
    if (
        witness.continuity.current(owner, grant.epoch) != grant
        or grant.epoch <= epoch
        or grant.generation <= generation
        or grant.history == history
        or grant.version != 1
    ):
        raise WorkError("unproven_history")
    return grant


async def read_isolated(db: AsyncSession, owner: Owner, epoch: int) -> IsolatedCut:
    """Reconstruct only from canonical, already isolated rows, never from chat text."""
    root = await isolated_root(db, owner, epoch)
    await _check_balance(db, owner, epoch)
    entries: list[_Entry] = []
    while True:
        query = select(Watch.watch_ref).where(
            Watch.account_ref == owner.account,
            Watch.self_person_ref == owner.person,
            Watch.epoch == epoch,
        )
        if entries:
            query = query.where(Watch.watch_ref > entries[-1].watch)
        refs = (await db.scalars(query.order_by(Watch.watch_ref).limit(64))).all()
        proofs = await _verified_batch(db, owner, dict.fromkeys(refs, epoch), await clock.now(db))
        entries.extend(_Entry.from_proof(proofs[ref]) for ref in refs)
        if len(refs) < 64:
            return IsolatedCut(
                owner,
                root.history_ref,
                epoch,
                root.generation,
                tuple(entries),
                await _plan_inventory(db, owner, root),
                await inventory(db, owner),
            )


async def reconcile(
    db: AsyncSession,
    owner: Owner,
    epoch: int,
    final: IsolatedCut,
    witness: Attestation | None,
    *,
    attempts: tuple[tuple[UUID, UUID], ...] = (),
) -> Reconciliation:
    """Compare a restored copy with independently covered evidence up to fencing.

    A complete final inventory is required even for a missing suffix. Prior
    withdrawals must survive. Never reissue work present only in the final cut.
    """
    grant = require_attestation(
        owner, epoch, final.history, final.generation, final.digest, witness
    )
    copy = await read_isolated(db, owner, epoch)
    if grant.valid_until <= await clock.now(db):
        raise WorkError("unproven_history")
    latest = {e.watch: e for e in final.entries}
    plans = {entry.watch: entry for entry in final.plans}
    if (
        final.owner != owner
        or final.history != copy.history
        or final.epoch != epoch
        or final.generation < copy.generation
        or len(plans) != len(final.plans)
        or any(p.watch not in plans or not plans[p.watch].extends(p) for p in copy.plans)
        or len(latest) != len(final.entries)
        or any(e.watch not in latest or not latest[e.watch].extends(e) for e in copy.entries)
    ):
        raise WorkError("divergent_history")
    final.attention.compare(copy.attention, attempts)
    return Reconciliation(
        attention=final.attention,
        plan_states=tuple((p.watch, p.state, p.card) for p in final.plans),
        withdrawn=tuple(e.watch for e in final.entries if e.state in ("STOPPED", "REVOKED")),
        published=tuple((e.watch, e.card, e.opened) for e in final.entries if e.card is not None),
        unresolved=tuple(e.watch for e in final.entries if e.state == "ACTIVE"),
        closed=tuple(e.watch for e in final.entries if e.state in ("FAILED", "EXPIRED")),
    )
