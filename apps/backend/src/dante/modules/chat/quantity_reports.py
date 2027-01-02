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
from dante.modules.intelligence.application.quantity_language import REPORT_BREAK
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
    interpret_report,
    literal_amount,
    native,
    reconcile,
    report_codes,
)
from dante.modules.memory.measurements import Mode, Unit, objective_quantity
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
        # A literal proves a quantity, not an additive contribution. Use
        # the same role check as the total question, with or without a revision.
        scalar = interpret_report(cut, turn, unit)
        report = scalar.contribution if scalar else None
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
    r"how much (?:is that|have i (?:done|covered|read)) in total|"
    r"quant[ei] (?P<it_unit>[^\W\d_]+) ho (?P<it_action>[^\W\d_]+) in totale|"
    r"how many (?P<en_unit>[^\W\d_]+) have i (?P<en_action>[^\W\d_]+) in total)(?!\w)(?:[ \t]*\?)?",
    re.I,
)
_WHEN = r"(?:oggi|ieri|today|yesterday|\d{4}-\d{2}-\d{2})"
_SCOPE = re.compile(
    rf"(?<!\w)(?P<leading>{_WHEN})\s+(?:per|for)\s+(?P<first_title>[^;?!\n]{{1,240}}?)"
    r"(?=\s+(?:ho|i)\s+|[,;])|"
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


type Relation = Literal["recorded", "additional", "position", "counter"]


@dataclass(frozen=True, slots=True, repr=False)
class Total:
    title: str
    day: date
    start: int
    end: int
    relation: Relation | None = None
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
    return _parts(raw, ((0, first.start()), (first.end(), second.start()), (tail, len(raw))))


def _parts(
    raw: str, ranges: tuple[tuple[int, int], ...]
) -> tuple[int, int, Clarification | None] | None:
    span = None
    link = None
    for start, end in ranges:
        for clause in REPORT_BREAK.split(raw[start:end]):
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


@dataclass(frozen=True, slots=True, repr=False)
class TotalIntent:
    """One local scan per admission. Never reuse this across the authority check."""

    total: Total | None = None
    addressed: bool = False
    continuing: bool = False


def classify(turn: Intake, today: date, *, previous: Total | None = None) -> TotalIntent:
    if not direct_metadata(turn):
        return TotalIntent()
    raw = turn.text
    questions = list(_TOTAL.finditer(raw))
    if not questions or not re.search(r"\d", raw):
        return TotalIntent()
    scopes = list(_SCOPE.finditer(raw))
    total = _bind(raw, today, previous, questions[0], scopes) if len(questions) == 1 else None
    return TotalIntent(total, bool(scopes), not scopes)


def addressed(turn: Intake) -> bool:
    """Fence incomplete direct requests without granting access to any objective."""
    return classify(turn, turn.accepted.date()).addressed


def continuing(turn: Intake) -> bool:
    """A possible reference, not permission to traverse the history."""
    return classify(turn, turn.accepted.date()).continuing


def total_request(turn: Intake, today: date, *, previous: Total | None = None) -> Total | None:
    return classify(turn, today, previous=previous).total


def _bind(
    raw: str,
    today: date,
    previous: Total | None,
    question: re.Match[str],
    scopes: list[re.Match[str]],
) -> Total | None:
    """Bind the independent request, dated target and literal in any order."""
    if len(scopes) == 1 and not previous:
        scope = scopes[0]
        day = _civil_day(scope["day"] or scope["leading"], today)
        title = title_key((scope["title"] or scope["first_title"]).strip())
        if not title or _REPORT_DAY.search(title):
            return None
        span = _report_span(raw, question, scope)
    elif not scopes and previous and previous.day <= today:
        day = previous.day
        title = previous.title
        span = _parts(raw, ((0, question.start()), (question.end(), len(raw))))
    else:
        return None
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
    # A specific question cannot silently change the unit or reported action.
    if unit := question["it_unit"] or question["en_unit"]:
        action = question["it_action"] or question["en_action"]
        if not re.search(
            rf"(?<!\w){re.escape(action)}\s+\d+(?:[.,]\d+)?\s+{re.escape(unit)}(?!\w)",
            statement,
            re.I,
        ):
            return None
    return Total(
        title,
        day,
        start,
        start + len(statement),
        relation,
        link.literal if link else None,
    )


def _statement(turn: Intake, query: Total) -> Intake:
    return prepare(
        turn.text[query.start : query.end],
        request=turn.request,
        owner=turn.owner,
        branch=turn.branch,
        revision=turn.revision,
        accepted=turn.accepted,
        zone=turn.zone,
        locale=turn.locale,
    )


async def clarify_total(
    db: AsyncSession,
    ctx: DanteContext,
    turn: Intake,
    query: Total | None,
    scope: Scope,
    idle: int,
    *,
    previous_ref: UUID | None = None,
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
    prior = None
    if query is None:
        if not previous_ref or not continuing(turn):
            return recheck(it)
        prior = await _prior(db, turn, previous_ref)
        if not prior:
            return recheck(it)
        query = total_request(
            turn, turn.accepted.astimezone(ZoneInfo(turn.zone)).date(), previous=prior.query
        )
        if not query:
            return recheck(it)
        unavailable = recheck(it)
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
    report = _statement(turn, query)
    codes = {r.unit_code for r in rows if r.unit_code and not r.unit_code.startswith("@dante/")}
    matching_codes = report_codes(report, codes)
    matches_by_unit = [r for r in rows if r.unit_code in matching_codes]
    if len(matches_by_unit) != 1:
        return unavailable
    row = matches_by_unit[0]
    if not row.observation_ref or not row.evaluation_state_ref:
        return unavailable
    unit = Unit(row.unit_code, row.objective_ref, row.evaluation_state_ref)
    cut = Cut(scope, row.evaluation_state_ref, scope.work, True)
    claim = interpret_report(cut, report, unit)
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
    rows_to_check = (confirmed, claim.contribution) if claim.contribution else (confirmed,)
    result = reconcile(
        cut,
        rows_to_check,
        unit,
        expected=frozenset(reading.origin for reading in rows_to_check),
        current=lambda candidate: (
            candidate.scope == value.scope and candidate.revision == value.evaluation
        ),
        limit=2,
    )
    if (
        bool(result.pending) != (claim.contribution is not None)
        or result.confirmed is None
        or (await db.execute(inventory, params)).all() != rows
    ):
        return unavailable

    # Comparison only, in addition to fresh authorization. Use the original
    # instant and the native evaluation version even for equal-valued edits.
    def binding(work: UUID, source: Intake, mode: Mode | None) -> UUID:
        return uuid5(
            work,
            repr(
                (
                    "quantity/v1" if mode is Mode.INCREMENT else ("quantity/v2", mode),
                    scope.generation,
                    scope.person,
                    source.owner,
                    source.branch,
                    source.request,
                    ctx.principal.auth_session_ref,
                    source.accepted.astimezone(UTC),
                    source.zone,
                    source.locale,
                    source.text,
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

    basis = binding(scope.work, turn, claim.mode)
    if prior:
        # Use the same locked inventory, subject and evaluation to validate
        # both messages. A stamped reference cannot switch units or goals.
        original = _statement(prior.source, prior.query)
        previous_codes = report_codes(original, codes)
        if previous_codes != matching_codes:
            return recheck(it)
        old = interpret_report(cut, original, unit)
        if not old or binding(prior.work, prior.source, old.mode) != prior.basis:
            return recheck(it)
        old_answer = Comparison(
            prior.basis, result.confirmed, old.amount, unit.code, old.mode, prior.query.relation
        )
        if not prior.valid(old_answer):
            return recheck(it)
        basis = uuid5(basis, repr(("continued/v1", previous_ref, prior.stamp)))
    return Comparison(basis, result.confirmed, claim.amount, unit.code, claim.mode, query.relation)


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


def decision(message: str) -> Relation | None:
    """A relation only. A repeated amount must be verified separately."""
    clean = " ".join(message.strip().rstrip(".!").split())
    if subject := _SUBJECT.match(clean):
        clean = clean[subject.end() :]
    if _RECORDED.fullmatch(clean):
        return "recorded"
    if re.fullmatch(
        r"(?:(?:una |la )?(?:nuova )?lettura(?: del (?:totale|contatore))?|(?:a |the )?(?:new )?(?:meter )?reading(?: of the total)?)",
        clean,
        re.I,
    ):
        return "counter"
    if re.fullmatch(
        r"(?:(?:il )?(?:valore attuale|nuovo totale)|(?:the )?(?:current value|new total))",
        clean,
        re.I,
    ):
        return "position"
    if _ADDITIONAL.fullmatch(clean) or re.fullmatch(
        r"(?:(?:una quantità )?da aggiungere|(?:an amount )?to add)", clean, re.I
    ):
        return "additional"
    return None


@dataclass(frozen=True, slots=True, repr=False)
class Clarification:
    relation: Relation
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
            r"\b(?:in pi[ùu]|in aggiunta|gi[aà] registrat[aoie]|already recorded|additional|extra|in addition|nuova lettura|new reading|valore attuale|current value|da aggiungere|to add)\b",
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
    mode: Mode | None = Mode.INCREMENT
    relation: Relation | None = None

    def needs_clarification(self) -> bool:
        return self.relation is None and (
            self.mode is None or (self.mode is Mode.INCREMENT and bool(self.declared))
        )

    def question(self, it: bool) -> str:
        if self.mode is None:
            return (
                "È una quantità da aggiungere o una nuova lettura del totale?"
                if it
                else "Is this an amount to add or a new reading of the total?"
            )
        return prompt(it)

    def resolve(self, choice: Relation | None) -> Relation | None:
        if self.mode in (Mode.POSITION, Mode.COUNTER):
            if choice is not None and choice != self.mode.value:
                return None
            return "position" if self.mode is Mode.POSITION else "counter"
        if self.mode not in (None, Mode.INCREMENT):
            return None
        if choice is None and not self.declared and self.mode is Mode.INCREMENT:
            return "recorded"
        if choice == "recorded" and self.declared > self.recorded:
            return None
        return choice

    def display(self, choice: Relation | None, it: bool) -> str:
        choice = self.resolve(choice)
        saved = f"{_format_amount(self.recorded, it)} {self.code}"
        if choice in ("position", "counter"):
            declared = f"{_format_amount(self.declared, it)} {self.code}"
            if choice == "counter":
                return (
                    f"Lettura dichiarata: {declared}. Lettura registrata: {saved}."
                    if it
                    else f"Declared reading: {declared}. Recorded reading: {saved}."
                )
            return (
                f"Valore attuale dichiarato: {declared}. Valore registrato: {saved}."
                if it
                else f"Declared current value: {declared}. Recorded value: {saved}."
            )
        if choice == "recorded":
            return f"Totale registrato: {saved}." if it else f"Recorded total: {saved}."
        if choice != "additional":
            return recheck(it)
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


async def _previous_turn(db: AsyncSession, branch: UUID, ref: UUID, zone: str) -> Turn | None:
    row: Turn | None = await db.scalar(
        select(Turn)
        .where(
            Turn.chat_ref == branch,
            Turn.turn_ref == ref,
            Turn.parent_ref.is_not_distinct_from(Turn.expected_head),
            Turn.status == "completed",
            Turn.model == "boundary",
            Turn.quotation.is_(None),
            Turn.quote_ref.is_(None),
            Turn.source_ref.is_(None),
            Turn.timeline_action.is_(None),
            Turn.read_zone == zone,
        )
        .options(undefer(Turn.presentation_state))
        .execution_options(populate_existing=True)
    )
    return row


@dataclass(frozen=True, slots=True, repr=False)
class _Prior:
    source: Intake
    query: Total
    work: UUID
    basis: UUID
    stamp: UUID
    choice: Clarification | None
    prompt_text: str | None
    it: bool

    def valid(self, answer: Comparison) -> bool:
        if self.choice:
            if (
                not answer.needs_clarification()
                or self.prompt_text != answer.question(self.source.locale == "it")
                or not self.choice.refers_to(answer, self.it)
            ):
                return False
        elif answer.needs_clarification():
            return False
        return answer.resolve(self.choice.relation if self.choice else answer.relation) is not None


async def _prior(db: AsyncSession, turn: Intake, ref: UUID) -> _Prior | None:
    """One explicit, completed comparison, possibly with its own immediate reply.

    Do not follow an implicit chain or search older messages for a usable target.
    """
    tip = await _previous_turn(db, turn.branch, ref, turn.zone)
    if not tip or not tip.request_language:
        return None
    state = stored(tip.presentation_state)
    stamp = state.quantity_reply
    if not stamp or state.quantity_basis or state.memory_boundary or not state.summary_excluded:
        return None
    root = tip
    basis = stamp
    choice = clarification(tip.question)
    if choice:
        prompt_binding = await _prompt_binding(db, tip, stamp, turn.zone)
        if not prompt_binding:
            return None
        root, basis = prompt_binding
    if not root.request_language:
        return None
    source = prepare(
        root.question,
        request=root.request_ref,
        owner=turn.owner,
        branch=turn.branch,
        revision=1,
        accepted=root.created_at,
        zone=turn.zone,
        locale=root.request_language,
    )
    query = total_request(source, source.accepted.astimezone(ZoneInfo(source.zone)).date())
    if not query:
        return None
    return _Prior(
        source,
        query,
        root.turn_ref,
        basis,
        stamp,
        choice,
        root.answer,
        tip.request_language == "it",
    )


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
    binding = await _prompt_binding(db, head, stamp, ctx.effective_zone_id)
    if not binding:
        return recheck(it)
    parent, basis = binding
    return await _reread(db, ctx, parent, idle, basis, it, choice)


async def _prompt_binding(
    db: AsyncSession, head: Turn, stamp: UUID, zone: str
) -> tuple[Turn, UUID] | None:
    if not head.parent_ref:
        return None
    parent = await _previous_turn(db, head.chat_ref, head.parent_ref, zone)
    if not parent or not parent.request_language:
        return None
    display = stored(parent.presentation_state)
    if (
        not display.quantity_basis
        or display.quantity_reply
        or display.memory_boundary
        or not display.summary_excluded
        or reply_stamp(display.quantity_basis, parent.turn_ref, head.turn_ref, head.question)
        != stamp
    ):
        return None
    return parent, display.quantity_basis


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
    if not query and not continuing(turn):
        return recheck(it)
    scope = Scope(turn.owner, ctx.self_person_ref, generation, parent.turn_ref)
    answer = await clarify_total(db, ctx, turn, query, scope, idle, previous_ref=parent.parent_ref)
    if not isinstance(answer, Comparison) or answer.basis != basis:
        return recheck(it)
    if choice and (
        not answer.needs_clarification()
        or parent.answer != answer.question(parent.request_language == "it")
        or not choice.refers_to(answer, it)
    ):
        return recheck(it)
    return answer.display(choice.relation if choice else answer.relation, it)
