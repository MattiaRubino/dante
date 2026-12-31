"""Reconstruct a discrete watch grid under the owner's lock, one batch at a time."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.watches import PrivateWatchRow as Watch
from dante.platform.database.mappings.watches import WatchCheckRow as Check
from dante.platform.database.mappings.watches import WatchRevisionRow as Revision

from .authority import Owner, WorkError
from .receipts import Proof, on_grid


@dataclass(frozen=True, slots=True)
class RevisionChecks:
    last: datetime | None
    following: datetime | None
    observed: int
    unknown: int
    missed: int
    held_until: datetime | None
    latest: datetime | None


async def progress(
    db: AsyncSession, owner: Owner, refs: tuple[UUID, ...], at: datetime
) -> dict[tuple[UUID, int], RevisionChecks]:
    """Aggregate by functional revision, without fetching each technical attempt."""
    rows = await db.execute(
        select(
            Check.watch_ref,
            Check.revision,
            func.max(Check.observed_at).filter(Check.state.in_(("NO_WINDOW", "WINDOW"))),
            func.min(Check.due_at).filter(Check.state.in_(("DUE", "HELD"))),
            func.count(Check.observed_at),
            func.max(Check.lease_until).filter(Check.state == "HELD"),
            func.count().filter(Check.state == "UNKNOWN"),
            func.sum(Check.missed_through - Check.slot + 1).filter(Check.state == "GAP"),
            func.bool_and(
                on_grid()
                & (
                    (Check.state != "WINDOW")
                    | ((Watch.state == "PUBLISHED") & (Watch.revision == Check.revision))
                )
            ).filter(Check.observed_at.is_not(None)),
            func.count().filter(Check.state == "WINDOW"),
            func.max(Check.observed_at),
        )
        .select_from(Check)
        .join_from(Check, Revision)
        .join_from(Revision, Watch)
        .where(
            Check.account_ref == owner.account,
            Check.self_person_ref == owner.person,
            Check.watch_ref.in_(refs),
        )
        .group_by(Check.watch_ref, Check.revision)
    )
    result = {}
    for ref, rev, last, due, observed, held_until, unknown, gaps, valid, matches, latest in rows:
        if matches > 1:
            raise WorkError("unproven_publication")
        if observed and (valid is not True or latest is None or latest > at):
            raise WorkError("unproven_watch")
        result[ref, rev] = RevisionChecks(
            last, due, observed, unknown, int(gaps or 0), held_until, latest
        )
    return result


def summarize(
    proof: Proof, checks: dict[tuple[UUID, int], RevisionChecks]
) -> tuple[datetime, datetime | None, int, int]:
    w = proof.watch
    last = w.anchor_at
    step = timedelta(seconds=w.cadence_seconds)
    missed = unknown = 0
    following = None
    for revision in proof.revisions:
        if revision.decision == "STOPPED":
            continue
        row = checks.get((w.watch_ref, revision.revision))
        if row is None:
            raise WorkError("unproven_watch")
        if row.last is not None:
            last = max(last, row.last)
        unknown += row.unknown
        if revision.revision < w.revision or w.state == "EXPIRED":
            # A cancelled reservation may overlap a skipped range or a later
            # reservation. Count elapsed grid positions once, not once per row.
            end = revision.deadline - timedelta.resolution
            if revision.revision < w.revision:
                end = min(end, proof.revisions[revision.revision].recorded_at)
            elapsed = (end - w.anchor_at) // step - (revision.recorded_at - w.anchor_at) // step
            if (
                elapsed < row.observed
                or row.following is not None
                or (row.latest is not None and row.latest > end)
            ):
                raise WorkError("unproven_watch")
            missed += elapsed - row.observed
        else:
            missed += row.missed
            following = row.following
    return last, following, missed, unknown
