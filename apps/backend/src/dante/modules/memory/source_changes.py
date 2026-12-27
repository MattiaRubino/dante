"""Private producer protocol. The source owns storage, cursors and corrections.

Only revision references survive between reads. Never replay a cell from a
previous result, infer admission from the column, or write through a view.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import StrEnum
from typing import Self
from uuid import UUID

from .contributions import Family, Purpose, ToolGrant, Treatment
from .open_fields import (
    Attempt,
    Column,
    Meaning,
    Qualification,
    Record,
    Relation,
    Status,
    Use,
    Value,
    project,
)


class Producer(StrEnum):
    REGISTER = "register"
    MEASUREMENT = "measurement"
    COLLECTION = "collection"
    CHECKLIST = "checklist"
    EXECUTION = "execution"
    MOVEMENT = "movement"
    PROGRAM = "program"
    PATH = "path"
    OBJECTIVE = "objective"


@dataclass(frozen=True, slots=True, repr=False)
class Configuration:
    producer: Producer
    owner: UUID
    definition: UUID
    column: Column
    mapping: Meaning
    family: Family
    treatment: Treatment
    purpose: UUID
    use: Use
    relation: Relation
    status: Status
    revision: UUID
    retention: UUID
    occurrence: UUID
    repetition: UUID
    coverage: UUID
    reset: UUID

    def __post_init__(self) -> None:
        if (
            not all(
                isinstance(x, UUID)
                for x in (
                    self.owner,
                    self.definition,
                    self.purpose,
                    self.revision,
                    self.retention,
                    self.occurrence,
                    self.repetition,
                    self.coverage,
                    self.reset,
                )
            )
            or not isinstance(self.producer, Producer)
            or not isinstance(self.column, Column)
            or not isinstance(self.mapping, Meaning)
            or not isinstance(self.family, Family)
            or not isinstance(self.status, Status)
            or not isinstance(self.treatment, Treatment)
            or not isinstance(self.relation, Relation)
            or not isinstance(self.use, Use)
            or self.column.field in self.mapping.dependencies
        ):
            raise ValueError("invalid source configuration")

    def qualify(self, grant: ToolGrant) -> Qualification:
        """A policy can narrow a configured use. It cannot change field meaning."""
        if (
            not grant.active(Purpose.PROJECTION)
            or grant.policy.definition != self
            or self.status is not Status.QUALIFIED
            or self.treatment is not Treatment.LOCAL
            or self.revision != grant.policy.version
            or not any(
                i.field == self.column.field
                and i.family is self.family
                and i.treatment is self.treatment
                for i in grant.policy.inputs
            )
        ):
            raise PermissionError("unavailable source definition")
        q = Qualification(
            grant,
            self.column,
            self.purpose,
            self.mapping,
            frozenset(),
            self.status,
            self.relation,
            self.use,
        )
        if not q.permits(self.column, self.purpose, self.use):
            raise PermissionError("ineligible source use")
        return q

    def transition(self, after: Configuration) -> None:
        """An edit to semantics needs a new field version, a policy edit a new decision."""
        if (
            self.owner,
            self.producer,
            self.definition,
            self.column.field.tool,
            self.column.field.field,
            self.purpose,
            self.use,
        ) != (
            after.owner,
            after.producer,
            after.definition,
            after.column.field.tool,
            after.column.field.field,
            after.purpose,
            after.use,
        ):
            raise ValueError("different source")
        if self == after:
            return
        if after.revision == self.revision or (
            self.column.field.version == after.column.field.version
            and (
                self.status is Status.RETIRED
                or replace(after, revision=self.revision, status=self.status) != self
            )
        ):
            raise ValueError("new definition required")


@dataclass(frozen=True, slots=True, repr=False)
class Material:
    row: UUID
    revision: UUID
    attempt: Attempt
    author: UUID
    captured_by: UUID
    observed: datetime
    recorded: datetime
    accepted: datetime
    begin: datetime
    end: datetime | None
    parents: frozenset[tuple[UUID, UUID]]

    def __post_init__(self) -> None:
        if (
            not all(
                isinstance(x, UUID)
                for x in (self.row, self.revision, self.author, self.captured_by)
            )
            or not isinstance(self.attempt, Attempt)
            or not isinstance(self.parents, frozenset)
            or any(
                not isinstance(ref, UUID) or not isinstance(rev, UUID) for ref, rev in self.parents
            )
            or len(dict(self.parents)) != len(self.parents)
            or any(
                not isinstance(t, datetime) or t.utcoffset() is None
                for t in (self.observed, self.recorded, self.accepted, self.begin)
            )
            or self.recorded.astimezone(UTC) > self.accepted.astimezone(UTC)
            or (
                self.end is not None
                and (
                    self.end.utcoffset() is None
                    or self.end.astimezone(UTC) <= self.begin.astimezone(UTC)
                )
            )
        ):
            raise ValueError("invalid material basis")


@dataclass(frozen=True, slots=True, repr=False)
class Change:
    previous: Material | None
    current: Material | None


@dataclass(frozen=True, slots=True, repr=False)
class Batch:
    definition: Configuration
    grant: ToolGrant
    start: UUID
    end: UUID
    complete: bool
    changes: tuple[Change, ...]


@dataclass(frozen=True, slots=True, repr=False)
class Population:
    definition: Configuration
    permission: Qualification
    cursor: UUID
    basis: frozenset[Material]

    def __post_init__(self) -> None:
        q = self.permission
        if (
            not isinstance(self.cursor, UUID)
            or not isinstance(self.basis, frozenset)
            or len(self.basis) != len(q.admitted)
            or q.attempts != frozenset((r.row, r.revision, r.attempt) for r in self.basis)
            or replace(q, admitted=frozenset(), attempts=frozenset())
            != self.definition.qualify(q.grant)
        ):
            raise ValueError("unbound source population")

    @classmethod
    def empty(cls, definition: Configuration, grant: ToolGrant, cursor: UUID) -> Self:
        if not isinstance(cursor, UUID):
            raise ValueError("missing cursor")
        return cls(definition, definition.qualify(grant), cursor, frozenset())

    def advance(self, batch: Batch, *, limit: int, authorized: Callable[[Batch], bool]) -> Self:
        """The producer attests complete changes, including removals and window moves.

        Scope, definition or grant changes require an independently admitted
        new population. A delta can never be used to grandfather old rows.
        """
        if (
            type(limit) is not int
            or limit < 1
            or type(batch.changes) is not tuple
            or len(batch.changes) > limit
            or len(self.basis) > limit
        ):
            raise ValueError("source budget")
        grant = self.permission.grant
        if (
            batch.definition != self.definition
            or batch.grant != grant
            or batch.complete is not True
            or not isinstance(batch.end, UUID)
            or not isinstance(batch.start, UUID)
            or batch.start == batch.end
            or not grant.active(Purpose.PROJECTION)
            or authorized(batch) is not True
        ):
            raise PermissionError("incomplete or stale source")
        if batch.end == self.cursor and grant.active(Purpose.PROJECTION):
            # An attested repeated delivery never reopens removed evidence.
            return self
        if batch.start != self.cursor:
            raise PermissionError("missing source interval")
        base = {r.row: r for r in self.basis}
        if len(base) != len(self.basis):
            raise ValueError("ambiguous basis")
        cost = len(batch.changes)
        retired: set[UUID] = set()
        for change in batch.changes:
            before, after = change.previous, change.current
            if (not before and not after) or (
                before is not None and base.get(before.row) != before
            ):
                raise ValueError("unverified prior material")
            if before:
                del base[before.row]
                if after is None:
                    retired.add(before.row)
            if after:
                cost += len(after.parents)
                if cost > limit:
                    raise ValueError("source budget")
                if (
                    after.row in retired
                    or after.row in base
                    or (
                        before
                        and (
                            after.row != before.row
                            or after.attempt != before.attempt
                            or after.revision == before.revision
                            or after.accepted.astimezone(UTC) < before.accepted.astimezone(UTC)
                        )
                    )
                    or bool(after.parents) != bool(self.definition.mapping.dependencies)
                ):
                    raise ValueError("inconsistent source change")
                base[after.row] = after
            if len(base) > limit:
                raise ValueError("source budget")
        basis = frozenset(base.values())
        q = replace(
            self.permission,
            admitted=frozenset((r.row, r.revision) for r in basis),
            attempts=frozenset((r.row, r.revision, r.attempt) for r in basis),
        )
        if authorized(batch) is not True or not grant.active(Purpose.PROJECTION):
            raise PermissionError("withdrawn source")
        return replace(self, permission=q, cursor=batch.end, basis=basis)

    def read(
        self,
        material: Material,
        *,
        resolve: Callable[[Configuration, Material], Record | None],
        current: Callable[[Population, Material], bool],
    ) -> Value | None:
        """Historical lookup must resolve the actual version, never today's definition."""
        q = self.permission
        if (
            material not in self.basis
            or not q.grant.active(Purpose.PROJECTION)
            or current(self, material) is not True
            or not q.grant.active(Purpose.PROJECTION)
        ):
            return None
        row = resolve(self.definition, material)
        if not row or (row.row, row.revision, row.attempt) != (
            material.row,
            material.revision,
            material.attempt,
        ):
            return None
        return project(
            row,
            q.column,
            q.purpose,
            qualified=q,
            current=lambda _: current(self, material),
            use=q.use,
        )

    def correction_owner(
        self, material: Material, *, current: Callable[[Population, Material], bool]
    ) -> UUID | None:
        if (
            material in self.basis
            and self.permission.grant.active(Purpose.PROJECTION)
            and current(self, material) is True
            and self.permission.grant.active(Purpose.PROJECTION)
        ):
            return self.definition.owner
        return None
