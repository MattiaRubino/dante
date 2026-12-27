"""C24 private work recovery. A restored epoch has no automatic path back to OPEN."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.watches import PrivateWatchRow as Watch
from dante.platform.database.mappings.watches import WatchEpochRow as Epoch

from .authority import Authority, Fence, Owner, WorkError, authorized, guard, lock_owner
from .receipts import load_proofs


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


async def preflight(db: AsyncSession, authority: Authority, f: Fence) -> int:
    """Validate persisted receipts and quota conservation before a worker can resume.

    Scan one scope on the primary under the same root barrier as its writers.
    No issuance, restoration, compensation, dispatch or automatic repair.
    """
    epoch = await guard(db, f)
    await lock_owner(db, f.owner)
    await authorized(db, authority, f, epoch)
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
        {"account": f.owner.account, "person": f.owner.person, "epoch": f.epoch},
    )
    if invalid is not False:
        raise WorkError("unbalanced_reservations")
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
        await load_proofs(db, f.owner, dict.fromkeys(refs, f.epoch), at)
        count += len(refs)
        if len(refs) < 64:
            break
        cursor = refs[-1]
    await authorized(db, authority, f, epoch)
    return count
