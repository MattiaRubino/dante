"""Internal Home intake for protected self declarations.

Only a qualified server caller can supply a purpose-bound cut, vocabulary
and keys. The ordinary HTTP contract has none of these. No public activation.
"""

import hmac
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.memory import health_permission, health_store
from dante.modules.memory.owner import MemoryConflictError, turn_memory_boundary
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from . import protected_content
from .access import private_read, require_interactive
from .ask import Ask, ask_day, parse_ask
from .contracts import ChatSend, problem

type Outcome = Literal["recorded", "clarify", "excluded", "permission_required", "stale", "busy"]


@dataclass(frozen=True, slots=True, repr=False)
class Term:
    """Trusted local vocabulary. A term never conveys authority or a diagnosis."""

    predicate: Literal["be", "have", "suffer_from"]
    phrase: str
    dimension: UUID
    scope: UUID
    value: UUID


@dataclass(frozen=True, slots=True, repr=False)
class Channel:
    account: UUID
    person: UUID
    permission: UUID
    expected: UUID | None
    conversation_revision: int | None
    keys: health_store.Keys
    vocabulary: tuple[Term, ...]


@dataclass(frozen=True, slots=True, repr=False)
class Result:
    outcome: Outcome
    receipt: UUID | None = None
    agenda: str | None = None


async def serialize(db: AsyncSession, account: UUID) -> None:
    # Same lock even for a first message where no conversation exists.
    await db.execute(
        text("SELECT pg_advisory_xact_lock(126582,hashtext(:owner))"), {"owner": str(account)}
    )


async def _branch(
    db: AsyncSession, account: UUID, q: ChatSend, expected: int | None
) -> Literal["current", "busy", "stale", "excluded"]:
    await serialize(db, account)
    # Lock the header before the tip. Never fetch a prior message as a declaration.
    row = (
        await db.execute(
            select(
                Conversation.chat_ref,
                Conversation.revision,
                Conversation.head_ref,
                Conversation.archived,
                Conversation.deleted,
            )
            .where(Conversation.account_ref == account, Conversation.client_ref == q.id)
            .with_for_update(skip_locked=True)
        )
    ).one_or_none()
    if row is None:
        # A skipped lock must never look like a new chat. The advisory
        # admission lock excludes a concurrent create for the same owner.
        if (
            await db.scalar(
                select(Conversation.chat_ref).where(
                    Conversation.account_ref == account, Conversation.client_ref == q.id
                )
            )
            is not None
        ):
            return "busy"
        return "current" if expected is None and q.head is None else "stale"
    if row.deleted or row.archived or row.revision != expected or row.head_ref != q.head:
        return "stale"
    if (
        await db.scalar(
            select(Turn.turn_ref).where(
                Turn.chat_ref == row.chat_ref, Turn.request_ref == q.request
            )
        )
        is not None
    ):
        return "stale"
    if q.head is not None:
        # Only status and the source restriction are needed. No medical information is
        # reconstructed from an earlier message, even on a retry.
        state = (
            await db.execute(
                select(
                    Turn.status,
                    turn_memory_boundary().label("memory_boundary"),
                )
                .where(Turn.chat_ref == row.chat_ref, Turn.turn_ref == q.head)
                .with_for_update(skip_locked=True)
            )
        ).one_or_none()
        if state is None:
            return "busy"
        if state.status != "completed":
            return "stale"
        if state.memory_boundary == "next":
            return "excluded"
    return "current"


# Each vocabulary entry is bound to the exact kind of self-report.
# A matching object with a different predicate cannot establish the same fact.
_DIRECT = re.compile(
    r"(?:(?P<be>(?:io )?sono|i am|i'm)|(?P<have>(?:io )?ho|i have|i've got)|"
    r"(?P<suffer_from>(?:io )?soffro di|i suffer from)) (?P<phrase>.+)"
)
_UNCERTAIN = re.compile(
    r"(?:non sono|non ho|forse sono|forse ho|penso di |credo di |potrei |"
    r"i am not|i'm not|i might |i may |i think |i don't |i do not |i no longer )"
)
_REFUSAL = re.compile(
    r"\b(?:non (?:salvar|memorizzar|ricordar)\w*|(?:do not|don't|never) (?:save|store|remember))\b"
)
_REPORTED = re.compile(
    r"(?:esempio\b|per esempio\b|se |mia |mio |lui |lei |example\b|for example\b|"
    r"if |my |he |she |[«\"“])"
)


def _resolve(statement: str, terms: tuple[Term, ...]) -> Term | Literal["clarify", "excluded"]:
    # A refusal match is never sufficient for promotion. Require the entire
    # self assertion, with a unique, positive local lexical interpretation.
    if _REPORTED.match(statement) or _REFUSAL.search(statement):
        return "excluded"
    if _UNCERTAIN.match(statement) or statement.endswith("?"):
        return "clarify"
    direct = _DIRECT.fullmatch(statement.removesuffix(".").removesuffix("!"))
    if not direct:
        return "excluded"
    matches = {
        term
        for term in terms
        if direct[term.predicate] is not None and term.phrase == direct["phrase"]
    }
    if len(matches) != 1:
        return "clarify"
    return matches.pop()


def _parts(
    question: str, now: datetime, zone: str, *, terms: tuple[Term, ...] = ()
) -> tuple[str, Ask | None]:
    # Only a separate, complete native read may run. Never send the remainder
    # to dialogue, use a previous date, resolve a command or infer a target.
    # Preserve line boundaries before folding whitespace. Never split inside a time or date.
    value = protected_content.normalized(question)
    sections = [
        protected_content.normalized(part)
        for part in re.split(r"(?<=[.!?])\s+|[;\r\n]+", question.strip())
    ]
    if len(sections) == 2:
        for i in (0, 1):
            statement, query = sections[i], sections[1 - i]
            # A local exclusion signal alone cannot prove that the rest of the
            # clause is unrelated to the read. Require complete coverage.
            if not protected_content.standalone_report(statement) and not (
                terms and isinstance(_resolve(statement, terms), Term)
            ):
                continue
            if protected_content.excluded(query):
                continue
            ask = parse_ask(query, now.astimezone(ZoneInfo(zone)).date(), None, prior_kind=None)
            if ask and ask.day and ask.kind != "follow" and not ask.preferences:
                return statement, ask
    return value, None


async def _agenda(
    db: AsyncSession, ctx: DanteContext, idle: int, q: ChatSend, now: datetime, reading: Ask | None
) -> str | None:
    if reading is None:
        return None
    async with private_read(db, ctx, idle, uuid7(), reading.operation) as access:
        answer, _ = await ask_day(
            db, ctx, reading, access, now, q.language == "it", ctx.effective_zone_id
        )
    return answer


async def submit(
    db: AsyncSession, ctx: DanteContext, idle: int, q: ChatSend, channel: Channel
) -> Result:
    """Direct voluntary submission only. Never replay a transcript or create a turn."""
    await require_interactive(db, ctx, idle)
    protected_content.require_noncredential(q.question, q.excerpt)
    if (channel.account, channel.person) != (ctx.principal.account_ref, ctx.self_person_ref):
        raise problem("session", 403)
    if (
        q.source
        or q.quote
        or q.excerpt
        or q.presentation_ref
        or q.parent != q.head
        or q.view_zone_id not in {None, ctx.effective_zone_id}
    ):
        return Result("excluded")
    if not protected_content.excluded(q.question):
        return Result("excluded")
    branch = await _branch(db, channel.account, q, channel.conversation_revision)
    if branch == "excluded":
        return Result("excluded")
    current = await health_permission.state(db, ctx)
    if not current.granted or current.revision != channel.permission:
        # No positive interpretation, source tag, receipt lookup or protected read.
        # Only an independently authorized, fully specified day query may proceed.
        if branch != "current":
            return Result("permission_required")
        now = datetime.now(UTC)
        _, independent = _parts(q.question, now, ctx.effective_zone_id)
        return Result(
            "permission_required", agenda=await _agenda(db, ctx, idle, q, now, independent)
        )
    # Bind the original full command, including both clauses and the branch.
    # No question, excerpt or conversation reference goes to the store.
    tag = hmac.digest(
        channel.keys.authentication,
        f"home:self:v1:{channel.conversation_revision}:".encode() + q.model_dump_json().encode(),
        "sha256",
    )
    try:
        prior = await health_store.direct_receipt(
            db,
            ctx,
            idle,
            channel.keys,
            request=q.request,
            permission=channel.permission,
            expected=channel.expected,
            source_tag=tag,
        )
    except MemoryConflictError:
        return Result("stale")
    if prior is not None:
        return Result("recorded", prior)
    if branch == "busy":
        return Result("busy")
    if branch != "current":
        raise problem("conflict")
    now = datetime.now(UTC)
    statement, reading = _parts(q.question, now, ctx.effective_zone_id, terms=channel.vocabulary)
    resolved = _resolve(statement, channel.vocabulary)
    agenda = await _agenda(db, ctx, idle, q, now, reading)
    await health_permission.require_grant(db, ctx, channel.permission)
    await require_interactive(db, ctx, idle, lock=True)
    if not isinstance(resolved, Term):
        return Result(resolved, agenda=agenda)
    declaration = health_store.Declaration(
        dimension=resolved.dimension,
        scope=resolved.scope,
        value=resolved.value,
        declared_at=now,
        mode="unknown_end",
        start=now,
        end=None,
    )
    command = health_store.Change(
        permission=channel.permission,
        request=q.request,
        expected=channel.expected,
        target=None,
        declaration=declaration,
        confirm_erasure=False,
    )
    try:
        version = await health_store.declare(db, ctx, idle, command, channel.keys, source_tag=tag)
    except MemoryConflictError:
        return Result("stale", agenda=agenda)
    return Result("recorded", version, agenda)
