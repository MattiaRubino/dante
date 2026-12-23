"""Cross-writer fence for the personal Temporal domain."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class UnprotectedError(RuntimeError):
    """Abort the entire unit. Never continue with a partial lock set."""


@dataclass(frozen=True, slots=True)
class Root:
    person: UUID
    membership: int
    basis: int
    epoch: int
    # Derived changes, not new user commands. All changes to the root in one
    # commit share the same cause, including writes through SQL capabilities.
    change: int


async def read_root(db: AsyncSession, person: UUID) -> Root:
    """Optimistic snapshot for bounded exploration. Reacquire for update before adoption."""
    row = (
        await db.execute(
            text("""SELECT self_person_ref,membership_rev,basis_rev,epoch,basis_xid
        FROM dante.availability_guard WHERE self_person_ref=:person"""),
            {"person": person},
        )
    ).one_or_none()
    if not row:
        raise UnprotectedError
    return Root(*row)


async def lock_roots(db: AsyncSession, *people: UUID) -> tuple[Root, ...]:
    if not people or not db.in_transaction():
        raise UnprotectedError
    ordered = sorted(set(people))
    rows = (
        await db.execute(
            text("""
        SELECT self_person_ref, membership_rev, basis_rev, epoch, basis_xid
          FROM dante.availability_guard
         WHERE self_person_ref = ANY(CAST(:people AS uuid[]))
         ORDER BY self_person_ref FOR UPDATE
    """),
            {"people": ordered},
        )
    ).all()
    if [r[0] for r in rows] != ordered:
        raise UnprotectedError
    return tuple(Root(*row) for row in rows)


def restartable(error: BaseException) -> bool:
    """Only SQL-confirmed transaction aborts. Never retry a lost commit response."""
    cause: BaseException | None = error
    while cause is not None:
        if getattr(cause, "sqlstate", None) in ("40001", "40P01"):
            return True
        cause = cause.__cause__
    return False
