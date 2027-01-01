"""Shared Home admission. All decisions run under the transaction budget lock.

Amounts remain authoritative on chat_turn. Count a reservation OR its physical
attempts in a technical window, independently of monetary settlement and erasure.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import case, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.selectable import Exists, ScalarSelect

from dante.modules.intelligence import home_gateway as gateway
from dante.modules.intelligence.application.attempts import valid_nano_usd
from dante.modules.intelligence.application.gateway import Manifest
from dante.platform.database.mappings.billing import ChatBudgetControlRow as Control
from dante.platform.database.mappings.billing import ChatQuotaPolicyRow as Policy
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn


@dataclass(frozen=True, slots=True)
class Allocation:
    revision: int
    at: datetime
    ceiling: int
    tokens: int
    tariff: str
    generation: int


@dataclass(frozen=True, slots=True)
class Usage:
    project_calls: int
    account_calls: int
    project_tokens: int
    account_tokens: int

    def permits(self, rule: Policy, tokens: int) -> bool:
        return all(
            limit is None or used + extra <= limit
            for used, extra, limit in (
                (self.project_calls, 1, rule.project_calls),
                (self.account_calls, 1, rule.account_calls),
                (self.project_tokens, tokens, rule.project_tokens),
                (self.account_tokens, tokens, rule.account_tokens),
            )
        )


# Technical time is the instant of allocation, not receipt time. The trailing
# interval is open on the left. Retain future rows if the clock regresses.
# A legacy row with no trusted token bound must fail any applicable token gate.
_WINDOW = text("""
WITH consumption AS (
    SELECT t.chat_ref,
        CASE WHEN a.input_tokens IS NULL OR a.output_tokens IS NULL
                    OR a.outcome IN ('dispatching','unknown','conflict')
             THEN greatest(coalesce(a.quota_tokens,9223372036854775808),
                           a.input_tokens::bigint + a.output_tokens)
             ELSE a.input_tokens::bigint + a.output_tokens END AS tokens
      FROM dante.chat_attempt a
      JOIN dante.chat_turn t USING (turn_ref)
     WHERE a.outcome <> 'not_sent'
       AND (a.quota_at > :since OR (a.quota_at IS NULL AND a.created_at > :since))
    UNION ALL
    SELECT t.chat_ref,coalesce(t.quota_tokens,9223372036854775808) AS tokens
      FROM dante.chat_turn t
     WHERE t.charge > 0
       AND t.turn_ref IS DISTINCT FROM CAST(:transfer AS uuid)
       AND (t.quota_at > :since OR (t.quota_at IS NULL AND t.created_at > :since))
       AND NOT EXISTS (SELECT 1 FROM dante.chat_attempt a WHERE a.turn_ref=t.turn_ref)
)
SELECT count(*), count(*) FILTER (WHERE c.account_ref=:owner),
       coalesce(sum(tokens),0),coalesce(sum(tokens) FILTER (WHERE c.account_ref=:owner),0)
FROM consumption JOIN dante.chat_conversation c USING (chat_ref)
""")


async def _usage(db: AsyncSession, owner: UUID, since: datetime, transfer: UUID | None) -> Usage:
    row = (await db.execute(_WINDOW, {"owner": owner, "since": since, "transfer": transfer})).one()
    return Usage(*(int(n) for n in row))


def _total() -> ScalarSelect[Decimal]:
    return select(func.coalesce(func.sum(Turn.charge), 0)).where(Turn.charge > 0).scalar_subquery()


def _open_project() -> Exists:
    return (
        select(Control.scope).where(Control.scope == "HOME", Control.isolated.is_(False)).exists()
    )


async def project_margin(db: AsyncSession, extra: int) -> bool:
    """Recovery diagnostic only. This does not authorize an account or a call."""
    maximum = gateway.allowance()
    if not valid_nano_usd(extra) or not valid_nano_usd(maximum):
        return False
    snapshot = (
        await db.execute(
            select(Policy.project_nano, _total())
            .where(_open_project())
            .order_by(Policy.revision.desc())
            .limit(1)
        )
    ).first()
    if snapshot is None:
        return False
    configured, total = snapshot
    if configured is not None:
        maximum = min(maximum, configured)
    return int(total) + extra <= maximum


async def allocate(
    db: AsyncSession,
    owner: UUID,
    profile: Manifest,
    *,
    turn: Turn | None = None,
    review: bool = False,
) -> Allocation | None:
    """Check all dimensions before the caller inserts the turn or attempt.

    The first dispatch replaces its hold. A review is an additional allocation.
    A newer policy may constrain but never expand an already issued mandate.
    """
    latest = select(func.max(Policy.revision)).scalar_subquery()
    versions = Policy.revision == latest
    if turn is not None:
        if turn.quota_revision is None:
            return None
        versions = versions | (Policy.revision == turn.quota_revision)
    # Keep the common case independent of account history. PostgreSQL need
    # only run the second aggregate when an account amount limit is present.
    personal = (
        select(func.coalesce(func.sum(Turn.charge), 0))
        .join(Conversation, Turn.chat_ref == Conversation.chat_ref)
        .where(Turn.charge > 0, Conversation.account_ref == owner)
        .scalar_subquery()
    )
    rows = (
        await db.execute(
            select(
                Policy,
                func.statement_timestamp(),
                _total(),
                case((Policy.account_nano.is_not(None), personal), else_=0),
                Control.generation,
            )
            .join(Control, Control.scope == "HOME")
            .where(
                versions,
                Control.isolated.is_(False),
                func.current_setting("transaction_isolation") == "read committed",
            )
            .order_by(Policy.revision.desc())
            .execution_options(populate_existing=True)
        )
    ).all()
    if not rows:
        return None
    current, at, total, _, generation = rows[0]
    transfer = None
    ceiling = gateway.allowance()
    if not valid_nano_usd(ceiling):
        return None
    (harness,) = profile.route.document.harness_definitions
    tokens = profile.combined_tokens + harness.max_output_tokens
    maximum = profile.maximum
    extra = maximum
    if turn is not None:
        if (
            turn.quota_ceiling is None
            or turn.quota_at is None
            or rows[-1][0].revision != turn.quota_revision
            or at < turn.quota_at
        ):
            return None
        ceiling = min(ceiling, turn.quota_ceiling)
        if not review:
            if (
                turn.quota_tokens != tokens
                or turn.quota_tariff != profile.tariff.version
                or turn.reserved != maximum
                or turn.charge != maximum
            ):
                return None
            transfer = turn.turn_ref
            extra = 0
    windows: dict[int, Usage] = {}
    for rule, _, _, account_total, _ in rows:
        if rule.project_nano is not None:
            ceiling = min(ceiling, rule.project_nano)
        if int(total) + extra > ceiling or (
            rule.account_nano is not None and int(account_total) + extra > rule.account_nano
        ):
            return None
        seconds = rule.window_seconds
        if seconds is not None:
            if seconds not in windows:
                windows[seconds] = await _usage(
                    db, owner, at.astimezone(UTC) - timedelta(seconds=seconds), transfer
                )
            if not windows[seconds].permits(rule, tokens):
                return None
    return Allocation(current.revision, at, ceiling, tokens, profile.tariff.version, generation)
