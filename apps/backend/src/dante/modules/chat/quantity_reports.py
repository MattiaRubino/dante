"""Private comparison of a live Home declaration with an authorized inventory."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, timedelta
from decimal import Decimal, Inexact, localcontext
from fractions import Fraction
from typing import TYPE_CHECKING, Literal
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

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
    literal_amount,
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
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.titles import title_key

if TYPE_CHECKING:
    from .ledger import Job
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
    from .ledger import authorized, locked_turn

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
    r"(?<!\w)(?:a quanto sono arrivat[oa]|quanto ho (?:fatto|raggiunto) in totale|"
    r"qual [eè] (?:il )?(?:mio )?totale|quanto fa in totale|what(?: is|['\u2019]s) (?:my |the )?total|"
    r"how much (?:is that|have i (?:done|covered|read)) in total)(?!\w)(?:[ \t]*\?)?",
    re.I,
)
_WHEN = r"(?:oggi|ieri|today|yesterday|\d{4}-\d{2}-\d{2})"
_SCOPE = re.compile(
    rf"(?<!\w)(?:per|for)\s+(?P<title>[^;?!\n]{{1,240}}?)\s+(?:(?:del|di|il|on)\s+)?(?P<day>{_WHEN})(?!\w)",
    re.I,
)
_REPORT_DAY = re.compile(rf"(?<!\w){_WHEN}(?!\w)", re.I)
_SEPARATORS = " \t\r\n,:;.!"
# "Another" alone does not establish whether the recorded observation
# already includes the reported amount. Explicit links require their own scope.
_LINKED = re.compile(r"\b(?:already|già|oltre a|in addition to|including|compres[aeio])\b", re.I)


# Only an explicit relation to the registered quantity can skip clarification.
# Anchor the whole suffix, then check every remaining word with the measurement owner.
_RELATION = re.compile(
    r"(?:,?\s+)(?:(?P<recorded>(?:già|gia) (?:registrat[aeio]|(?:inclus|compres)[aeio] nel totale registrato)|"
    r"already (?:recorded|included in the recorded total))|"
    r"(?P<additional>(?:oltre (?:a quanto (?:già )?registrato|al totale registrato)|"
    r"in più rispetto (?:a quanto (?:già )?registrato|al totale registrato)|"
    r"in addition to (?:the recorded total|what is already recorded)|on top of the recorded total)))$",
    re.I,
)


@dataclass(frozen=True, slots=True, repr=False)
class Total:
    title: str
    day: date
    start: int
    end: int
    relation: Literal["recorded", "additional"] | None = None
    repeated: str | None = None


def _civil_day(token: str, today: date) -> date | None:
    try:
        value = (
            date.fromisoformat(token)
            if token[0].isdigit()
            else today - timedelta(days=int(token.casefold() in {"ieri", "yesterday"}))
        )
    except ValueError, OverflowError:
        return None
    return value if date.min < value <= today and value < date.max else None


def _report_span(
    raw: str, ask: re.Match[str], scope: re.Match[str]
) -> tuple[int, int, Clarification | None] | None:
    """Remove two non-overlapping roles without joining disconnected fragments."""
    first, second = sorted((ask, scope), key=lambda match: match.start())
    if first.end() > second.start():
        return None
    tail = second.end()
    # The question may end on the scope: "What's my total for ...?"
    if (
        second is scope
        and not raw[first.end() : second.start()].strip()
        and not first[0].endswith("?")
        and raw[tail : tail + 1] == "?"
    ):
        tail += 1
    span = None
    link = None
    for start, end in ((0, first.start()), (first.end(), second.start()), (tail, len(raw))):
        for clause in re.split(r"[;!\n]|\.\s", raw[start:end]):
            part = clause.strip(_SEPARATORS)
            if not part:
                continue
            if "?" in part or link:
                return None
            if span:
                link = clarification(part)
                if not link:
                    return None
            else:
                if not re.search(r"\d", part) or clarification(part):
                    return None
                offset = raw.index(part, start, end)
                span = offset, offset + len(part)
    return (*span, link) if span else None


def addressed(turn: Intake) -> bool:
    """Fence incomplete direct requests without granting access to any objective."""
    return bool(
        direct_metadata(turn)
        and _TOTAL.search(turn.text)
        and _SCOPE.search(turn.text)
        and re.search(r"\d", turn.text)
    )


def total_request(turn: Intake, today: date) -> Total | None:
    """Bind the independent request, dated target and literal in any order."""
    if not direct_metadata(turn):
        return None
    raw = turn.text
    questions = list(_TOTAL.finditer(raw))
    if len(questions) != 1:
        return None
    scopes = list(_SCOPE.finditer(raw))
    if len(scopes) != 1:
        return None
    scope = scopes[0]
    day = _civil_day(scope["day"], today)
    span = _report_span(raw, questions[0], scope)
    if not span or not day:
        return None
    start, end, link = span
    statement = raw[start:end]
    if any(_civil_day(m[0], today) != day for m in _REPORT_DAY.finditer(statement)):
        return None
    relation = link.relation if link else None
    if linked := _RELATION.search(statement):
        if link:
            return None
        relation = "recorded" if linked["recorded"] else "additional"
        statement = statement[: linked.start()].rstrip()
    if not statement or _LINKED.search(statement) or not re.search(r"\d", statement):
        return None
    return Total(
        title_key(scope["title"].strip()),
        day,
        start,
        start + len(statement),
        relation,
        link.literal if link else None,
    )


async def clarify_total(
    db: AsyncSession, ctx: DanteContext, turn: Intake, query: Total, scope: Scope, idle: int
) -> str | Comparison:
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
    if (
        query.repeated is not None
        and literal_amount(query.repeated, unit.code, turn.locale) != claim.amount
    ):
        return recheck(it)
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
    # Comparison only, in addition to fresh authorization. Use the original
    # instant and the native evaluation version even for equal-valued edits.
    basis = uuid5(
        scope.work,
        repr(
            (
                "quantity/v1",
                scope.generation,
                scope.person,
                turn.owner,
                turn.branch,
                turn.request,
                ctx.principal.auth_session_ref,
                turn.accepted.astimezone(UTC),
                turn.zone,
                turn.locale,
                turn.text,
                kind,
                subject,
                row.objective_ref,
                row.observation_ref,
                row.evaluation_state_ref,
                value.amount,
                row.unit_code,
            )
        ),
    )
    return Comparison(basis, result.confirmed, claim.amount, unit.code)


_REFERENCE = re.compile(
    r"(?:(?:le|gli|i|la|il|quei|quelle|questi|queste|the|these|those)\s+)?"
    r"(?P<value>[0-9][^;?!\n]*?)\s+(?:sono|è|are|is)\s+(?P<answer>.+)",
    re.I,
)
_RECORDED = re.compile(
    r"(?:(?:quell[aeio] )?(?:gi[aà] registrat[ieoa]|(?:gi[aà] )?(?:inclus|compres)[ieoa] nel totale registrato)"
    r"|already recorded|(?:already )?included in the recorded total)",
    re.I,
)
_ADDITIONAL = re.compile(
    r"(?:in pi[ùu]|in aggiunta(?: al totale registrato)?|extra|additional|"
    r"in addition(?: to the recorded total)?|on top of the recorded total)",
    re.I,
)
_SUBJECT = re.compile(
    r"(?:(?:(?:quest[ieao]|quell[ieao]) )?(?:sono|è)|(?:they|these|those) are|"
    r"they['\u2019]re|(?:it|that|this) is|it['\u2019]s) ",
    re.I,
)


def decision(message: str) -> Literal["recorded", "additional"] | None:
    """A relation only. A repeated amount must be verified separately."""
    clean = " ".join(message.strip().rstrip(".!").split())
    if subject := _SUBJECT.match(clean):
        clean = clean[subject.end() :]
    if _RECORDED.fullmatch(clean):
        return "recorded"
    if _ADDITIONAL.fullmatch(clean):
        return "additional"
    return None


@dataclass(frozen=True, slots=True, repr=False)
class Clarification:
    relation: Literal["recorded", "additional"]
    literal: str | None = None

    def refers_to(self, comparison: Comparison, it: bool) -> bool:
        return (
            self.literal is None
            or literal_amount(self.literal, comparison.code, "it" if it else "en")
            == comparison.declared
        )


def clarification(message: str) -> Clarification | None:
    clean = message.strip()
    if repeated := _REFERENCE.fullmatch(clean):
        relation = decision(repeated["answer"])
        if relation:
            return Clarification(relation, repeated["value"])
        return None
    choice = decision(clean)
    return Clarification(choice) if choice else None


def possible_reply(message: str) -> bool:
    """A refusal fence only. Modifiers cannot be trimmed to accept a decision."""
    return bool(
        clarification(message)
        or re.search(
            r"\b(?:in pi[ùu]|in aggiunta|gi[aà] registrat[aoie]|already recorded|additional|extra|in addition)\b",
            message,
            re.I,
        )
    )


def recheck(it: bool) -> str:
    return (
        "Ricontrolla il dato registrato prima di calcolare il totale."
        if it
        else "Please check the recorded value before calculating the total."
    )


def _format_amount(value: Fraction, it: bool) -> str:
    # Native PostgreSQL numeric and the anchored decimal have finite base-10
    # expansions. Never round through float or the default Decimal precision.
    with localcontext() as context:
        context.prec = len(str(abs(value.numerator))) + 4 * len(str(value.denominator)) + 1
        context.traps[Inexact] = True
        output = format(Decimal(value.numerator) / Decimal(value.denominator), "f")
    if "." in output:
        output = output.rstrip("0").rstrip(".")
    return output.replace(".", ",") if it else output


@dataclass(frozen=True, slots=True, repr=False)
class Comparison:
    basis: UUID
    recorded: Fraction
    declared: Fraction
    code: str

    def display(self, choice: Literal["recorded", "additional"], it: bool) -> str:
        saved = f"{_format_amount(self.recorded, it)} {self.code}"
        if choice == "recorded":
            if self.declared > self.recorded:
                return recheck(it)
            return f"Totale registrato: {saved}." if it else f"Recorded total: {saved}."
        total = f"{_format_amount(self.recorded + self.declared, it)} {self.code}"
        return (
            f"{total} in tutto, di cui {saved} nel registro."
            if it
            else f"{total} in total, of which {saved} is recorded."
        )


def prompt(it: bool) -> str:
    return (
        "Sono quelle già registrate o sono in più?"
        if it
        else "Are these already recorded or are they additional?"
    )


def reply_stamp(basis: UUID, parent: UUID, turn: UUID, message: str) -> UUID:
    return uuid5(basis, repr(("quantity-reply/v1", parent, turn, message)))


async def project_total(
    db: AsyncSession, ctx: DanteContext, head: Turn, idle: int, stamp: UUID
) -> str:
    """Only materialize a result from the live parent and the current native reading."""
    it = head.request_language == "it"
    if not head.request_language or head.parent_ref != head.expected_head:
        return recheck(it)
    choice = clarification(head.question)
    if not choice:
        return await _reread(db, ctx, head, idle, stamp, it, None)
    if not head.parent_ref:
        return recheck(it)
    parent = await db.scalar(
        select(Turn)
        .where(
            Turn.chat_ref == head.chat_ref,
            Turn.turn_ref == head.parent_ref,
            Turn.status == "completed",
            Turn.model == "boundary",
            Turn.quotation.is_(None),
            Turn.quote_ref.is_(None),
            Turn.source_ref.is_(None),
            Turn.timeline_action.is_(None),
            Turn.read_zone == ctx.effective_zone_id,
        )
        .options(undefer(Turn.presentation_state))
        .execution_options(populate_existing=True)
    )
    if (
        not parent
        or not parent.request_language
        or parent.answer != prompt(parent.request_language == "it")
    ):
        return recheck(it)
    display = stored(parent.presentation_state)
    if (
        not display.quantity_basis
        or display.memory_boundary
        or not display.summary_excluded
        or reply_stamp(display.quantity_basis, parent.turn_ref, head.turn_ref, head.question)
        != stamp
    ):
        return recheck(it)
    return await _reread(db, ctx, parent, idle, display.quantity_basis, it, choice)


async def _reread(
    db: AsyncSession,
    ctx: DanteContext,
    parent: Turn,
    idle: int,
    basis: UUID,
    it: bool,
    choice: Clarification | None,
) -> str:
    if not parent.request_language:
        return recheck(it)
    generation = await db.scalar(
        select(Owner.memory_generation)
        .where(
            Owner.account_ref == ctx.principal.account_ref,
            Owner.self_person_ref == ctx.self_person_ref,
        )
        .with_for_update(read=True)
    )
    if generation is None:
        return recheck(it)
    turn = prepare(
        parent.question,
        request=parent.request_ref,
        owner=ctx.principal.account_ref,
        branch=parent.chat_ref,
        revision=1,
        accepted=parent.created_at,
        zone=ctx.effective_zone_id,
        locale=parent.request_language,
    )
    query = total_request(turn, parent.created_at.astimezone(ZoneInfo(turn.zone)).date())
    if not query or (choice and query.relation):
        return recheck(it)
    scope = Scope(turn.owner, ctx.self_person_ref, generation, parent.turn_ref)
    answer = await clarify_total(db, ctx, turn, query, scope, idle)
    if not isinstance(answer, Comparison) or answer.basis != basis:
        return recheck(it)
    # A zero contribution cannot change the total under either reading.
    if choice and not choice.refers_to(answer, it):
        return recheck(it)
    selected = choice.relation if choice else query.relation
    if not selected and answer.declared:
        return recheck(it)
    return answer.display(selected or "recorded", it)
