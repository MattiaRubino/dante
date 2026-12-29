"""Private comparison of a live Home declaration with an authorized inventory."""

from collections.abc import Callable

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.turn_graph import prepare
from dante.modules.memory.contributions import authorized_scope
from dante.modules.memory.episode_quantities import Reading, Summary, reconcile, reported_from_turn
from dante.modules.memory.measurements import Unit
from dante.modules.memory.source_derivations import Ref
from dante.modules.memory.source_identity import Cut

from .ledger import Job, authorized, locked_turn
from .origin import Origin
from .presentation import stored


async def compare_quantity(
    db: AsyncSession,
    ctx: DanteContext,
    job: Job,
    cut: Cut,
    unit: Unit,
    readings: tuple[Reading, ...],
    *,
    expected: frozenset[Ref],
    current: Callable[[Cut], bool],
    limit: int,
) -> Summary | None:
    """Compare only at the request owner's initiative, never by title or amount.

    The caller owns eligibility, dimension, conversion and native inventory.
    A report can only make this result pending. Neither the provider nor a
    client can assign an episode or obtain the original literal from here.
    """
    if (
        job.owner != ctx.principal
        or cut.scope.account != ctx.principal.account_ref
        or cut.scope.person != ctx.self_person_ref
        or cut.scope.work != job.turn
        or not cut.complete
        or current(cut) is not True
    ):
        raise PermissionError("quantity unavailable")
    if (
        type(limit) is not int
        or limit < 1
        or not isinstance(readings, tuple)
        or len(readings) >= limit
        or not isinstance(expected, frozenset)
        or len(expected) >= limit
    ):
        raise ValueError("quantity budget")
    if (
        job.interpretation
        or job.extraction
        or job.plan.quoted
        or job.basis.origin != Origin.USER_COMMAND
    ):
        return None
    conversation, row = await locked_turn(db, job)
    if (
        conversation.deleted
        or conversation.archived
        or conversation.head_ref != job.turn
        or conversation.revision != job.basis.revision + int(row.expected_head is not None)
        or not row.request_language
        or row.status != "running"
        or not job.matches(row)
        or not job.plan.verified()
        or not await authorized(db, job)
    ):
        raise PermissionError("quantity unavailable")
    display = stored(row.presentation_state)
    if (
        row.source_ref
        or row.quote_ref
        or row.quotation
        or display.summary_excluded
        or display.memory_boundary
        or row.question != job.plan.turn.text
    ):
        return None
    async with authorized_scope(db, ctx, cut.scope, idle=job.idle, require_enabled=True):
        turn = prepare(
            row.question,
            request=row.request_ref,
            owner=cut.scope.account,
            branch=conversation.chat_ref,
            revision=conversation.revision,
            accepted=row.created_at,
            zone=row.view_zone_id or ctx.effective_zone_id,
            locale=row.request_language,
        )
        report = reported_from_turn(cut, turn, unit)
        if not report:
            return None
        if report.origin in expected:
            raise ValueError("conflicting inventory")
        result = reconcile(
            cut,
            (*readings, report),
            unit,
            expected=expected | {report.origin},
            current=current,
            limit=limit,
        )
    if current(cut) is not True:
        raise PermissionError("quantity unavailable")
    return result
