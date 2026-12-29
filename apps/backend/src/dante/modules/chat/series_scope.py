"""Read-only refusal for an all-or-nothing request over a recurring source."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.turn_graph import Intake
from dante.modules.intelligence.application.turn_policy import following_request
from dante.modules.memory import targets
from dante.modules.memory.admission import SeriesName, series_name
from dante.modules.temporal.availability_guard import UnprotectedError, lock_roots
from dante.modules.temporal.occurrence_edit_scope import EditScope
from dante.modules.temporal.personal_plan import ProtectedPlanError

from .preferences import Reply, series_question


@dataclass(frozen=True, slots=True)
class Blocked:
    """Materialized occurrences only. The future template remains untouched."""

    eligible: int
    registration: int = 0
    skipped: int = 0
    local_change: int = 0


# The native scope excludes the anchor for from_next. For this_and_following
# it lists the anchor among targets even when acceptance would reject it.
# Count it once, in the correct bucket. No per-instance payload leaves SQL.
_COUNTS = text("""
    SELECT cardinality(p.target_occurrence_refs) -
               (:include AND p.selected_protection IS NOT NULL)::int AS eligible,
           count(*) FILTER (WHERE reason = 'registration') AS registration,
           count(*) FILTER (WHERE reason = 'skipped') AS skipped,
           count(*) FILTER (WHERE reason IN ('local_change','legacy_unknown')) AS local_change,
           count(*) FILTER (WHERE included) AS total
    FROM dante.get_self_occurrence_profile_edit_preview(:actor,:selected,:scope,:zone) p
    LEFT JOIN LATERAL (
        SELECT item->>'reason' AS reason, true AS included
        FROM jsonb_array_elements(p.protected_occurrences) item
        UNION ALL
        SELECT p.selected_protection, true
        WHERE :include AND p.selected_protection IS NOT NULL
    ) exceptions ON true
    GROUP BY cardinality(p.target_occurrence_refs), p.selected_protection
""")


async def blocked(
    db: AsyncSession,
    ctx: DanteContext,
    selected: UUID,
    scope: EditScope,
) -> Blocked | None:
    """Only rule out a promise. Absence of blockers never authorizes an edit."""
    if scope not in {"this_and_following", "from_next"}:
        raise ProtectedPlanError
    row = (
        (
            await db.execute(
                _COUNTS,
                {
                    "actor": ctx.self_person_ref,
                    "zone": ctx.effective_zone_id,
                    "selected": selected,
                    "scope": scope,
                    "include": scope == "this_and_following",
                },
            )
        )
        .mappings()
        .one()
    )
    if (
        row["eligible"] < 0
        or row["total"] != row["registration"] + row["skipped"] + row["local_change"]
    ):
        raise ProtectedPlanError
    if not row["total"]:
        return None
    return Blocked(row["eligible"], row["registration"], row["skipped"], row["local_change"])


# The inventory includes skipped occurrences and original coordinates even
# after a move. Never infer the successor order from current Schedule times.
_ANCHOR = text("""
WITH seed AS (
    SELECT CASE WHEN :routine THEN dante.get_self_routine_inventory_seed(:actor,:source)
    ELSE (SELECT occurrence_ref FROM dante.list_self_event_deletion_occurrences(:actor,:source) LIMIT 1)
    END AS ref
), candidates AS MATERIALIZED (
    SELECT o.occurrence_ref,
           dante.occurrence_edit_coordinate_instant(:actor,o.occurrence_ref,:zone) AS expected
    FROM seed CROSS JOIN LATERAL dante.list_self_recurrence_edit_occurrences(:actor,seed.ref) o
    WHERE o.source_native_ref=:source AND o.origin_code='recurrence_generated'
)
SELECT occurrence_ref,expected FROM candidates
WHERE CASE WHEN CAST(:day AS date) IS NULL THEN expected > statement_timestamp()
    ELSE (expected AT TIME ZONE :zone)::date=CAST(:day AS date) END
ORDER BY expected LIMIT 2
""")


async def answer(db: AsyncSession, ctx: DanteContext, turn: Intake, it: bool) -> Reply:
    """Summarize blockers only. A complete inventory still cannot grant a series edit."""
    unavailable = Reply(
        "Con questi dati non posso eseguire la richiesta."
        if it
        else "I can't execute that request as written."
    )
    request = following_request(turn)
    if not request or (turn.owner, turn.zone) != (ctx.principal.account_ref, ctx.effective_zone_id):
        return unavailable
    name = series_name(request.subject) or SeriesName(request.subject)
    if name.invalid or not name.title:
        return series_question(it)
    actor = ctx.self_person_ref
    try:
        async with db.begin_nested():
            await lock_roots(db, actor)
            matches = await targets.matching(db, actor, name, turn.zone)
            if len(matches) != 1:
                return series_question(it)
            source = matches[0]
            rows = (
                await db.execute(
                    _ANCHOR,
                    {
                        "actor": actor,
                        "source": source.ref,
                        "routine": source.kind == "routine",
                        "zone": turn.zone,
                        "day": request.day,
                    },
                )
            ).all()
            if not rows or (
                len(rows) > 1 and (request.day or rows[0].expected == rows[1].expected)
            ):
                return unavailable
            result = await blocked(
                db,
                ctx,
                rows[0].occurrence_ref,
                "this_and_following" if request.include_anchor else "from_next",
            )
    except SQLAlchemyError, UnprotectedError, ProtectedPlanError:
        return unavailable
    if not result:
        return unavailable
    total = result.registration + result.skipped + result.local_change
    reasons = ", ".join(
        f"{label} {count}"
        for label, count in (
            ("con registrazioni" if it else "with records", result.registration),
            ("saltate" if it else "skipped", result.skipped),
            ("modificate singolarmente" if it else "individually changed", result.local_change),
        )
        if count
    )
    return Reply(
        f"Non posso modificarle tutte. Occorrenze protette in calendario: {total} ({reasons}). Modificabili: {result.eligible}. Nessuna modifica."
        if it
        else f"I can't change them all. Protected occurrences on the calendar: {total} ({reasons}). Eligible: {result.eligible}. No changes."
    )
