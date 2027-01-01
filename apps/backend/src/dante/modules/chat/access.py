"""Bind private Home reads to the live Access and application-context owners."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.auth.contracts import Principal
from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import (
    InteractiveAccess,
    PrivateRead,
    Projection,
    ReadDecision,
    ReadOperation,
    SourcePolicy,
    decide_read,
)
from dante.modules.intelligence.contracts.policy import PolicyBoundary, PolicyDecisionOutcome
from dante.platform.database.mappings.application_context import AccountApplicationContextRow
from dante.platform.database.mappings.auth import AccountRow, AuthSessionRow

from .contracts import problem
from .diagnostics import Signal, record, record_read

_LOG = logging.getLogger(__name__)


async def current_access(
    db: AsyncSession, principal: Principal, idle: int, *, publishing: bool
) -> InteractiveAccess | None:
    # Select columns, not potentially stale identity-map entities. Do not lock
    # the session across a Temporal read: a concurrent logout must be able to win.
    if publishing:
        # Memory writers lock the context before their final session check.
        # Use the same order, then read the current values in a new statement.
        await db.execute(
            select(AccountApplicationContextRow.self_person_ref)
            .where(AccountApplicationContextRow.account_ref == principal.account_ref)
            .with_for_update(read=True)
        )
    query = (
        select(
            AuthSessionRow.account_ref,
            AuthSessionRow.auth_session_ref,
            AccountApplicationContextRow.self_person_ref,
            AuthSessionRow.expires_at,
            AuthSessionRow.last_user_activity_at,
            AccountApplicationContextRow.preferences_revision,
            AccountApplicationContextRow.memory_revision,
        )
        .select_from(AuthSessionRow)
        .join(AccountRow, AccountRow.account_ref == AuthSessionRow.account_ref)
        .join(
            AccountApplicationContextRow,
            AccountApplicationContextRow.account_ref == AccountRow.account_ref,
        )
        .where(
            AuthSessionRow.auth_session_ref == principal.auth_session_ref,
            AuthSessionRow.account_ref == principal.account_ref,
            AuthSessionRow.revoked_at.is_(None),
            AccountRow.status_code == "active",
        )
    )
    if publishing:
        query = query.with_for_update(read=True, of=AuthSessionRow)
    row = (await db.execute(query)).one_or_none()
    if row is None:
        return None
    account, session, person, expires, last_activity, revision, memory = row
    return InteractiveAccess(
        account,
        session,
        person,
        min(expires, last_activity + timedelta(seconds=idle)),
        (
            SourcePolicy(
                1,
                frozenset(
                    {
                        Projection.OCCUPANCY,
                        Projection.DETAIL,
                        Projection.HISTORY,
                        Projection.EXCERPT,
                        Projection.RECEIPT,
                        Projection.CLARIFICATION,
                    }
                ),
                memory_revision=memory,
                preferences_revision=revision,
            ),
        ),
    )


async def require_interactive(
    db: AsyncSession, ctx: DanteContext, idle: int, *, lock: bool = False, stop: bool = False
) -> InteractiveAccess:
    """Check current identity before even looking up a user-supplied reference."""
    current = await current_access(db, ctx.principal, idle, publishing=lock)
    if (
        current is None
        or (not stop and not current.sources)
        or current.person != ctx.self_person_ref
        or current.valid_until <= datetime.now(UTC)
    ):
        record(Signal.REJECTED)
        raise problem("session", 403)
    return current


def _require(decision: ReadDecision) -> None:
    record_read(_LOG, decision)
    publishing = decision.boundary is PolicyBoundary.PUBLICATION
    if decision.outcome is not PolicyDecisionOutcome.ALLOW:
        record(Signal.WITHHELD if publishing else Signal.REJECTED)
        raise problem("session", 403)
    record(Signal.RELEASE if publishing else Signal.READ)


@asynccontextmanager
async def private_read(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    work: UUID,
    operation: ReadOperation,
    *,
    also: tuple[ReadOperation, ...] = (),
) -> AsyncIterator[ReadDecision]:
    request = PrivateRead(
        work=work,
        operation=operation,
        account=ctx.principal.account_ref,
        session=ctx.principal.auth_session_ref,
        subject=ctx.self_person_ref,
        recipient=ctx.self_person_ref,
    )
    # All required operations share this work and recipient. Each keeps its
    # own admission and must pass both boundaries. Only the primary grant
    # is exposed to the caller.
    access = await current_access(db, ctx.principal, idle, publishing=False)
    observed = datetime.now(UTC)
    admissions = [decide_read(request, PolicyBoundary.CONTEXT_EXPOSURE, access, observed)]
    _require(admissions[0])
    for extra in also:
        decision = decide_read(
            replace(request, operation=extra), PolicyBoundary.CONTEXT_EXPOSURE, access, observed
        )
        _require(decision)
        admissions.append(decision)
    try:
        yield admissions[0]
    except Exception:
        record(Signal.FAILED)
        raise
    record(Signal.USED)
    # Hold the final owner and session locks through the caller's short commit.
    current = await current_access(db, ctx.principal, idle, publishing=True)
    delivered = datetime.now(UTC)
    for admission in admissions:
        _require(
            decide_read(
                admission.request,
                PolicyBoundary.PUBLICATION,
                current,
                delivered,
                admission=admission,
            )
        )
