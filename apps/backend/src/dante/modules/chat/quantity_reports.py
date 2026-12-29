"""Private comparison of a live Home declaration with an authorized inventory."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.turn_graph import (
    Intake,
    direct_metadata,
    direct_source,
    prepare,
)
from dante.modules.memory.contributions import Scope, authorized_scope
from dante.modules.memory.episode_quantities import (
    Reading,
    Summary,
    literal_anchor,
    native,
    reconcile,
    reported_from_turn,
)
from dante.modules.memory.measurements import Unit, objective_quantity
from dante.modules.memory.source_derivations import Ref
from dante.modules.memory.source_identity import Cut
from dante.modules.temporal import application as temporal
from dante.modules.temporal.availability_guard import lock_roots
from dante.platform.titles import title_key

from .ledger import Job, authorized, locked_turn
from .origin import Origin
from .presentation import stored
from .timeline_checks import window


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


_TOTAL = re.compile(
    r"(?:[,.;!]\s*|(?<!\s)\s+)(?:a quanto sono arrivat[oa]|quanto ho (?:fatto|raggiunto) in totale|"
    r"qual [eè] (?:il )?(?:mio )?totale|quanto fa in totale|what(?: is|['\u2019]s) (?:my |the )?total|"
    r"how much (?:is that|have i (?:done|covered|read)) in total)\s*\??\s*$",
    re.I,
)
_WHEN = r"(?:oggi|ieri|today|yesterday|\d{4}-\d{2}-\d{2})"
_SCOPE = re.compile(
    rf"(?<!\S)(?:per|for)\s+(?P<title>[^;?!\n]{{1,240}}?)\s+(?:(?:del|di|il|on)\s+)?(?P<day>{_WHEN})(?!\w)",
    re.I,
)
# "Another" alone does not establish whether the recorded observation
# already includes the reported amount. Explicit links require their own scope.
_LINKED = re.compile(r"\b(?:already|già|oltre a|in addition to|including|compres[aeio])\b", re.I)


@dataclass(frozen=True, slots=True, repr=False)
class Total:
    title: str
    day: date
    start: int
    end: int


def total_request(turn: Intake, today: date) -> Total | None:
    """One named day entry, one independent report and an explicit total question."""
    if not direct_metadata(turn):
        return None
    raw = turn.text
    ask = _TOTAL.search(raw)
    if not ask:
        return None
    body = raw[: ask.start()]
    scopes = list(_SCOPE.finditer(body))
    if len(scopes) != 1:
        return None
    scope = scopes[0]
    if not body[: scope.start()].strip():
        start = scope.end()
        if not body[start : start + 1] or body[start] not in " :,\t":
            return None
        end = len(body)
    elif not body[scope.end() :].strip():
        start, end = 0, scope.start()
    else:
        return None
    statement = body[start:end].strip(" \t,:")
    if not statement or _LINKED.search(statement) or not re.search(r"\d", statement):
        return None
    start = body.index(statement, start, end)
    token = scope["day"].lower()
    try:
        day = (
            date.fromisoformat(token)
            if token[0].isdigit()
            else today - timedelta(days=int(token in {"ieri", "yesterday"}))
        )
    except ValueError, OverflowError:
        return None
    if day in (date.min, date.max) or day > today:
        return None
    return Total(title_key(scope["title"].strip()), day, start, start + len(statement))


async def clarify_total(
    db: AsyncSession, ctx: DanteContext, turn: Intake, query: Total, scope: Scope, idle: int
) -> str:
    """No client-defined goals, unit inference or transfer between subjects."""
    it = turn.locale == "it"
    unavailable = (
        "Con questi dati non posso eseguire la richiesta."
        if it
        else "I can't execute that request as written."
    )
    if (
        turn.owner != scope.account
        or ctx.principal.account_ref != scope.account
        or ctx.self_person_ref != scope.person
        or ctx.effective_zone_id != turn.zone
        or not direct_source(turn)
        or query != total_request(turn, turn.accepted.astimezone(ZoneInfo(turn.zone)).date())
    ):
        return unavailable
    await lock_roots(db, ctx.self_person_ref)
    matches = [
        row for row in await window(db, ctx, query.day) if title_key(row.title) == query.title
    ]
    if len(matches) > 1:
        return "Quale appuntamento intendi?" if it else "Which appointment do you mean?"
    if not matches:
        return unavailable
    item = matches[0]
    kind: Literal["occurrence", "activity", "event"]
    if isinstance(
        item, (temporal.TimelineExpectedOccurrenceItem, temporal.TimelineScheduledOccurrenceItem)
    ):
        kind, subject = "occurrence", item.occurrence_ref
    elif hasattr(item, "activity_ref"):
        kind, subject = "activity", item.activity_ref
    else:
        kind, subject = "event", item.event_ref
    # Compare only within this single objective's exact scale and evaluation.
    # No cross-unit mapping or episode binding follows from equal numbers.
    inventory = text("""
        SELECT objective_ref,unit_code,observation_ref,evaluation_state_ref
        FROM dante.list_self_temporal_objectives(:actor,:kind,:subject)
        WHERE result_kind='quantity'
        ORDER BY objective_ref
    """)
    params = {"actor": scope.person, "kind": kind, "subject": subject}
    rows = (await db.execute(inventory, params)).all()
    report = prepare(
        turn.text[query.start : query.end],
        request=turn.request,
        owner=turn.owner,
        branch=turn.branch,
        revision=turn.revision,
        accepted=turn.accepted,
        zone=turn.zone,
        locale=turn.locale,
    )
    codes = {r.unit_code for r in rows if r.unit_code and not r.unit_code.startswith("@dante/")}
    matching_codes = {code for code in codes if literal_anchor(report, code)}
    matches_by_unit = [r for r in rows if r.unit_code in matching_codes]
    if len(matches_by_unit) != 1:
        return unavailable
    row = matches_by_unit[0]
    if not row.observation_ref or not row.evaluation_state_ref:
        return unavailable
    unit = Unit(row.unit_code, row.objective_ref, row.evaluation_state_ref)
    cut = Cut(scope, row.evaluation_state_ref, scope.work, True)
    claim = reported_from_turn(cut, report, unit)
    if not claim:
        return unavailable
    value = await objective_quantity(
        db, ctx, scope, kind, subject, row.objective_ref, unit, idle=idle
    )
    if not value or value.observation != row.observation_ref or value.evaluation != cut.revision:
        return unavailable
    confirmed = native(cut, value)
    result = reconcile(
        cut,
        (confirmed, claim),
        unit,
        expected=frozenset({confirmed.origin, claim.origin}),
        current=lambda candidate: (
            candidate.scope == value.scope and candidate.revision == value.evaluation
        ),
        limit=2,
    )
    if (
        not result.pending
        or result.confirmed is None
        or (await db.execute(inventory, params)).all() != rows
    ):
        return unavailable
    return (
        "Sono quelle già registrate o sono in più?"
        if it
        else "Are these already recorded or are they additional?"
    )
