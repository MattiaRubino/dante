"""Synthetic edition owner for integration with native plans and recorded sessions."""

from dataclasses import replace
from datetime import datetime
from uuid import uuid7

from dante.modules.chat.plan_method import MethodEvidence, Purpose
from dante.modules.intelligence.application.evidence import (
    Adoption,
    Effect,
    MethodClause,
    Need,
    Predicate,
    Reading,
    SourceSlice,
)
from dante.modules.intelligence.application.source_pages import Change, Origin, Page, Scope, scan
from dante.modules.intelligence.contracts.context import InformationGuarantee as Guarantee
from dante.modules.temporal.course_plan import Problem


def adopted_method(
    problem: Problem,
    purpose: Purpose,
    known: datetime,
    *,
    minimum: int,
    maximum: int,
    preparation: int,
    count: int | None = None,
) -> MethodEvidence:
    source = uuid7()
    start = min(s.start for s in problem.slots)
    stop = max(s.end for s in problem.slots)
    clause = MethodClause(
        uuid7(), uuid7(), Effect.METHOD, start, known, minimum=20, maximum=120, preparation=0
    )
    note = replace(
        clause,
        ref=uuid7(),
        replaces=frozenset({clause.ref}),
        minimum=minimum,
        maximum=maximum,
        preparation=preparation,
        exact_count=count,
    )
    adoption = Adoption(source, uuid7(), uuid7(), start, stop, known, frozenset({note.ref}))
    need = Need(
        uuid7(),
        problem.owner,
        problem.method,
        purpose,
        frozenset({source}),
        start,
        known,
        Predicate.METHOD,
        (adoption,),
    )
    cut = SourceSlice(
        source, b"owner-snapshot", Guarantee.EXACT, Guarantee.EXACT, True, edition=adoption.edition
    )
    scope = Scope(
        need,
        uuid7(),
        source,
        1,
        1,
        cut.revision,
        guarantee=Guarantee.EXACT,
        edition=adoption.edition,
    )
    pages = {
        None: Page(scope, None, "note", (Change(clause, Origin.INDEPENDENT, 1),)),
        "note": Page(scope, "note", None, (Change(note, Origin.INDEPENDENT, 1),)),
    }
    chosen = scan(scope, pages.get, lambda: scope, max_pages=2, max_changes=2).reading
    assert chosen.source == cut
    latest = Reading(need, replace(cut, edition=uuid7()), (clause,))
    return MethodEvidence(problem.revision, need, (latest, chosen))
