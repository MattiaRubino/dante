"""Compile owner-provided, edition-bound method evidence for read-only plans."""

from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid5

from dante.modules.intelligence.application.evidence import (
    MethodClause,
    Need,
    Predicate,
    Reading,
    resolve_facts,
)
from dante.modules.temporal.course_plan import Problem

type Purpose = Literal["simulate_only", "private_panel"]


@dataclass(frozen=True, slots=True, repr=False)
class MethodEvidence:
    """Host input for this problem revision only. Neither a grant nor a command."""

    problem: UUID
    need: Need
    readings: tuple[Reading, ...] = field(repr=False)
    coherent: bool = False

    def bind(self, problem: Problem, purpose: Purpose, now: datetime) -> Problem | None:
        need = self.need
        start = min(slot.start for slot in problem.slots)
        stop = max(slot.end for slot in problem.slots)
        if (
            not isinstance(need.ref, UUID)
            or not isinstance(need.sources, frozenset)
            or not isinstance(self.readings, tuple)
            or type(self.coherent) is not bool
            or self.problem != problem.revision
            or need.owner != problem.owner
            or need.subject != problem.method
            or need.purpose != purpose
            or need.predicate is not Predicate.METHOD
            or not need.adoptions
            or len(need.adoptions) != len(need.sources)
            or need.at != start
            or now.utcoffset() is None
            or need.known > now
            or any(a.until is not None and a.until < stop for a in need.adoptions)
        ):
            return None
        proof, facts = resolve_facts(need, self.readings, coherent=self.coherent, through=stop)
        if not facts or not isinstance(facts[0], MethodClause):
            return None
        # The evidence reader rejects disagreements before any consumer sees terms.
        minimum, maximum, preparation, count = facts[0].limits
        if count is not None and problem.exact_count not in (None, count):
            return None
        # The independent constraints of the requested problem still bind.
        # Include the adoption even when two editions produce the same times.
        revision = uuid5(
            problem.revision,
            repr(
                (
                    "adopted-method/v1",
                    need.ref,
                    need.owner,
                    need.subject,
                    purpose,
                    sorted(
                        (
                            a.source,
                            a.edition,
                            a.decision,
                            a.starts,
                            a.until,
                            a.recorded,
                            sorted(a.required),
                        )
                        for a in need.adoptions
                    ),
                    sorted((s.source, s.revision) for s in proof.sources),
                    sorted(proof.required),
                    sorted((f.ref, f.root) for f in facts),
                    minimum,
                    maximum,
                    preparation,
                    count,
                )
            ),
        )
        try:
            return replace(
                problem,
                revision=revision,
                minimum=max(problem.minimum, minimum),
                maximum=min(problem.maximum, maximum),
                preparation=max(problem.preparation, preparation),
                exact_count=problem.exact_count or count,
            )
        except ValueError:
            # Empty intersection or a protected sitting incompatible with the method.
            return None
