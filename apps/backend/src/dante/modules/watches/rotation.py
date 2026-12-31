"""One opportunity per account in the private deadline lane.

All changes run under the existing execution_pool serialization lock. The
queue never locks another account's work and is not an authority to read it.
"""

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.capacity import Demand
from dante.platform.database.mappings.capacity import ExecutionPoolRow

# One turn in millionths. A large overrun cannot ban the owner permanently,
# nor can a burst of cheap work buy an unbounded lead.
_TURN = 1_000_000

# Allow a missed poll, but do not reserve a place for a silent process for
# the whole work lease. This only bounds the ticket, never the mandate.
POLL = timedelta(seconds=5)

# The peer set is scoped to the pool. Recheck current work by primary key
# without waiting on other owners. Each peer can protect at most one place.
# A peer already at its own concurrency ceiling cannot strand spare capacity.
_ROTATE = text("""
    WITH mine AS (
        SELECT CASE WHEN attempt IS NOT NULL THEN ticket ELSE :ticket END AS ticket, credit
        FROM dante.watch_rotation
        WHERE scope=:scope AND owner_ref=:owner AND revision=:revision AND expires_at>:at
    ), candidate AS (
        SELECT coalesce((SELECT ticket FROM mine), :ticket) AS ticket,
               coalesce((SELECT credit FROM mine), 0) AS credit
    ), full_owners AS (
        SELECT owner_ref
        FROM dante.execution_slot
        WHERE scope=:scope AND NOT control
        GROUP BY owner_ref HAVING count(*) >= :per_owner
    ), peers AS MATERIALIZED (
        SELECT r.owner_ref, r.credit, r.ticket
        FROM dante.watch_rotation r
        JOIN dante.private_watch w ON (w.account_ref,w.self_person_ref,w.watch_ref)
            = (r.owner_ref,r.person_ref,r.watch_ref)
        JOIN dante.watch_epoch e ON (e.account_ref,e.self_person_ref,e.epoch)
            = (w.account_ref,w.self_person_ref,w.epoch)
        JOIN dante.watch_check c ON (c.account_ref,c.self_person_ref,c.watch_ref,c.check_ref)
            = (r.owner_ref,r.person_ref,r.watch_ref,r.attempt)
        WHERE :places>0 AND r.scope=:scope AND r.revision=:revision AND r.expires_at>:at
          AND r.owner_ref<>:owner AND r.attempt IS NOT NULL
          AND w.state='ACTIVE' AND w.deadline>:at AND c.revision=w.revision
          AND e.state='OPEN' AND e.opens_at<=:at AND e.ends_at>:at
          AND c.due_at<=:at AND (c.state='DUE' OR (c.state='HELD' AND c.lease_until<=:at))
          AND NOT EXISTS (SELECT FROM full_owners f WHERE f.owner_ref=r.owner_ref)
          AND NOT EXISTS (SELECT FROM dante.execution_slot s
                          WHERE s.scope=r.scope AND s.attempt=r.attempt)
    ), decision AS (
        SELECT me.ticket, me.credit, :places > 0 AND
          (SELECT count(*) FROM peers p
           WHERE (-p.credit, p.ticket) < (-me.credit, me.ticket)) < :places AS won
        FROM candidate me
    ), retired AS (
        DELETE FROM dante.watch_rotation
        WHERE scope=:scope AND owner_ref<>:owner AND (expires_at<=:at OR revision<>:revision)
    ), accrued AS (
        UPDATE dante.watch_rotation r
        SET credit=least(:turn, p.credit+:turn)
        FROM peers p, decision d
        WHERE d.won AND r.scope=:scope AND r.owner_ref=p.owner_ref AND p.credit<:turn
    ), recorded AS (
        INSERT INTO dante.watch_rotation AS r
          (scope,owner_ref,revision,ticket,credit,expires_at,person_ref,watch_ref,attempt)
        SELECT :scope,:owner,:revision,d.ticket,
               CASE WHEN d.won THEN least(d.credit,0) ELSE d.credit END,
               CASE WHEN d.won THEN CAST(:until AS timestamptz) ELSE CAST(:latest AS timestamptz) END,
               CASE WHEN NOT d.won THEN CAST(:person AS uuid) END,
               CASE WHEN NOT d.won THEN CAST(:watch AS uuid) END,
               CASE WHEN NOT d.won THEN CAST(:attempt AS uuid) END
        FROM decision d
        ON CONFLICT (scope,owner_ref) DO UPDATE SET
          revision=excluded.revision,ticket=excluded.ticket,credit=excluded.credit,
          expires_at=excluded.expires_at,person_ref=excluded.person_ref,
          watch_ref=excluded.watch_ref,attempt=excluded.attempt
    )
    SELECT won FROM decision
""")


async def take(
    db: AsyncSession,
    pool: ExecutionPoolRow,
    demand: Demand,
    now: datetime,
    until: datetime,
    candidate: tuple[UUID, UUID],
    places: int,
) -> bool:
    person, watch = candidate
    slack = demand.schedule.slack(now)
    pool.sequence += 1
    won = await db.scalar(
        _ROTATE,
        {
            "scope": pool.scope,
            "owner": demand.owner,
            "revision": pool.revision,
            "ticket": pool.sequence,
            "turn": _TURN,
            "at": now,
            "until": until,
            "latest": now + min(slack, until - now, 2 * POLL),
            "person": person,
            "watch": watch,
            "attempt": demand.attempt,
            "places": places,
            "per_owner": pool.per_owner,
        },
    )
    return won is True


async def settle(
    db: AsyncSession,
    scope: UUID,
    owner: UUID,
    revision: int,
    started: datetime,
    now: datetime,
    estimate_us: int,
) -> None:
    """Adjust the prepaid turn once, on proof of physical release only."""
    elapsed = (now - started) // timedelta.resolution
    if elapsed < 0 or not estimate_us:
        return
    delta = max(-_TURN, (estimate_us - elapsed) * _TURN // estimate_us)
    if delta:
        await db.execute(
            text("""
            UPDATE dante.watch_rotation
            SET credit=greatest(-CAST(:turn AS bigint),least(:turn,credit+:delta))
            WHERE scope=:scope AND owner_ref=:owner AND revision=:revision AND expires_at>:at
        """),
            {
                "scope": scope,
                "owner": owner,
                "revision": revision,
                "at": now,
                "turn": _TURN,
                "delta": delta,
            },
        )
