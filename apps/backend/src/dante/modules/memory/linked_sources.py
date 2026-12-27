"""Read existing native facts for authorized links. No command, inference or external sink."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.temporal.recording_evidence import recordings

from . import contributions as c
from . import health_constraints as protected
from .source_identity import Key, Kind


@dataclass(frozen=True, slots=True, repr=False)
class Assignment:
    scope: c.Scope
    program: UUID
    entry: UUID
    assigned_version: UUID
    execution: UUID
    activity: UUID
    session: UUID
    revision: UUID


@dataclass(frozen=True, slots=True, repr=False)
class Execution:
    assignment: Assignment
    recording: c.Duration


async def execution(
    db: AsyncSession,
    ctx: DanteContext,
    scope: c.Scope,
    link: Assignment,
    *,
    idle: int,
    current: Callable[[Assignment], bool],
) -> Execution | None:
    """The owner attests the version actually assigned, not the current template.

    Re-read even on replay. A correction changes native evidence, never the assignment.
    """
    async with c.authorized_scope(db, ctx, scope, idle=idle):
        if link.scope != scope or current(link) is not True:
            raise PermissionError("unavailable assignment")
        cut = await recordings(db, ctx, frozenset({link.activity}))
        rows = c.sessions(scope, cut, link.activity)
        if current(link) is not True:
            raise PermissionError("withdrawn assignment")
        for row in rows:
            if row.root == (link.session,) and row.stage is c.Stage.PERFORMED:
                return Execution(link, row)
        return None


@dataclass(frozen=True, slots=True, repr=False)
class Milestone:
    scope: c.Scope
    path: UUID
    step: UUID
    criterion: UUID
    evidence: UUID
    revision: UUID
    attained: bool
    when: datetime | None


@dataclass(frozen=True, slots=True, repr=False)
class Checkpoint:
    milestone: Milestone
    event: UUID | None
    participation: c.Participation | None


async def checkpoint(
    db: AsyncSession,
    ctx: DanteContext,
    scope: c.Scope,
    step: Milestone,
    *,
    idle: int,
    event: UUID | None,
    current: Callable[[Milestone, UUID | None], bool],
) -> Checkpoint:
    """An appointment may supply context, never a milestone, date or skill."""
    async with c.authorized_scope(db, ctx, scope, idle=idle):
        if step.scope != scope or current(step, event) is not True:
            raise PermissionError("unavailable checkpoint")
        context = await c.participation(db, ctx, scope, event, idle=idle) if event else None
        if current(step, event) is not True:
            raise PermissionError("withdrawn checkpoint")
        return Checkpoint(step, event, context)


@dataclass(frozen=True, slots=True, repr=False)
class PersonalPoint:
    """Producer attestation of a protected point observation. No clinical value."""

    scope: c.Scope
    subject: Key | None
    author: UUID
    field: c.Field
    key: c.SampleKey
    at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.key, c.SampleKey) or self.at.utcoffset() is None:
            raise ValueError("unresolved point")
        object.__setattr__(self, "at", self.at.astimezone(UTC))


async def protected_point(
    db: AsyncSession,
    ctx: DanteContext,
    scope: c.Scope,
    idle: int,
    proposal: protected.Proposal,
    point: PersonalPoint,
    *,
    owner: Key,
    grant: c.ToolGrant,
    expected: c.SampleKey,
    current: Callable[[c.ToolGrant, PersonalPoint], bool],
    purpose: str,
    recipient: str,
) -> protected.Result:
    """Only self observations with a qualified source may reach the local D5 boundary."""
    subject = point.subject
    if (
        not grant.active(c.Purpose.HEALTH_PROPOSAL)
        or point.scope != scope
        or grant.scope != scope
        or scope.account != ctx.principal.account_ref
        or scope.person != ctx.self_person_ref
        or subject is None
        or subject.kind is not Kind.PERSON
        or subject != owner
        or subject.native != scope.person
        or point.author != scope.person
        or point.field.stage is not c.Stage.OBSERVED
        or point.field not in grant.fields
        or point.key != expected
        or expected.revision != proposal.evidence_revision
    ):
        return "RESTRICTED"

    selected = False

    async def read(
        session: AsyncSession, context: DanteContext, request: protected.Proposal
    ) -> protected.Snapshot | None:
        async with c.authorized_scope(session, context, scope, idle=idle):
            nonlocal selected
            if (
                not grant.active(c.Purpose.HEALTH_PROPOSAL)
                or current(grant, point) is not True
                or not grant.active(c.Purpose.HEALTH_PROPOSAL)
            ):
                return None
            selected = True
            return protected.Snapshot(
                scope.account,
                scope.person,
                request,
                True,
                (protected.Episode("point", point.at, None, "unproven"),),
            )

    result = await protected.assess(
        db, ctx, idle, proposal, purpose=purpose, recipient=recipient, read=read
    )
    if selected and (
        not grant.active(c.Purpose.HEALTH_PROPOSAL)
        or current(grant, point) is not True
        or not grant.active(c.Purpose.HEALTH_PROPOSAL)
    ):
        return "STALE"
    return result
