"""Admission, external work, and publication have separate transaction lifetimes."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from time import monotonic
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.auth.contracts import Principal
from dante.context.contracts import DanteContext
from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.application.cancellation import ModelCancellationSignal
from dante.modules.intelligence.application.dialogue import Answer, Dialogue
from dante.modules.intelligence.application.dispatch import Resolution
from dante.modules.intelligence.application.intent import safe_answer
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.database.references import new_native_ref
from dante.platform.time import InvalidTimeZoneError, validate_iana_timezone

from .ask import ask_day, parse_ask
from .context import context, unchanged
from .contracts import ChatReceipt, ChatSend, problem
from .history import owned, path, tip_for
from .ledger import (
    Factory,
    Ledger,
    affordable,
    aggregate,
    attempts,
    authorized,
    lock_budget,
    locked_turn,
    recover,
    session_active,
)
from .ledger import Job as Job
from .planner import LIMITS, Plan, policy_for, prepare
from .preferences import Reply, preference


async def admit(
    db: AsyncSession,
    principal: Principal,
    q: ChatSend,
    idle: int,
    *,
    identity: DanteContext | None = None,
) -> tuple[ChatReceipt, Job | None]:
    account = principal.account_ref
    now = datetime.now(UTC)
    view = identity
    if identity:
        if identity.principal != principal:
            raise problem("session", 403)
        if q.view_zone_id:
            try:
                validate_iana_timezone(q.view_zone_id)
            except InvalidTimeZoneError as exc:
                raise problem("zone", 422) from exc
            view = replace(identity, effective_zone_id=q.view_zone_id)
    day = now.astimezone(ZoneInfo(view.effective_zone_id)).date() if view else now.date()
    if bool(q.quote) != bool(q.excerpt) or (q.quote and not q.parent):
        raise problem("quote")
    reading = (
        parse_ask(q.question, day, None, prior_kind="follow") if view and not q.quote else None
    )
    # Prepare a read-only candidate before the global monetary lock. The account,
    # revision, expected head and ancestry checks below remain authoritative.
    candidate = None
    snapshot = None
    if q.parent and q.head and not reading:
        snapshot = (
            await db.execute(
                select(Conversation.chat_ref, Conversation.revision).where(
                    Conversation.account_ref == account,
                    Conversation.client_ref == q.id,
                    Conversation.head_ref == q.head,
                    ~Conversation.deleted,
                    ~Conversation.archived,
                    ~select(Turn.turn_ref)
                    .where(Turn.chat_ref == Conversation.chat_ref, Turn.request_ref == q.request)
                    .exists(),
                )
            )
        ).one_or_none()
        if snapshot:
            candidate = await context(db, snapshot.chat_ref, q)
    # Serialize accounting across all UAT owners and workers. No provider I/O in this lock.
    # All admissions for the same owner serialize even on an empty chat. A
    # potentially expensive Timeline query never holds the global budget lock.
    await db.execute(
        text("SELECT pg_advisory_xact_lock(126582,hashtext(:owner))"), {"owner": str(account)}
    )
    if not reading:
        await lock_budget(db)
    await recover(db, account)
    c = await owned(db, account, q.id)
    if c and c.deleted:
        raise problem("missing", 404)
    if not c:
        if q.head or q.parent or q.source:
            raise problem("missing", 404)
        c = Conversation(
            chat_ref=new_native_ref(),
            account_ref=account,
            client_ref=q.id,
            title=" ".join(q.question.split())[:72],
            pinned=False,
            archived=False,
            deleted=False,
            revision=1,
            updated_at=datetime.now(UTC),
        )
        db.add(c)
        await db.flush()
    prior = await db.scalar(
        select(Turn).where(Turn.chat_ref == c.chat_ref, Turn.request_ref == q.request)
    )
    if prior:
        if (
            prior.question,
            prior.parent_ref,
            prior.source_ref,
            prior.quote_ref,
            prior.quotation,
            prior.request_language,
            prior.expected_head,
            prior.view_zone_id,
        ) != (
            q.question,
            q.parent,
            q.source,
            q.quote,
            q.excerpt,
            q.language,
            q.head,
            q.view_zone_id,
        ):
            raise problem("conflict")
        return ChatReceipt(id=q.id, turn=prior.turn_ref, state=prior.status), None
    if c.archived or c.head_ref != q.head:
        raise problem("conflict")
    if c.head_ref:
        current = await db.get(Turn, c.head_ref)
        if not current or current.status == "running":
            raise problem("busy")
        if q.source:
            source = await db.scalar(
                select(Turn).where(Turn.chat_ref == c.chat_ref, Turn.turn_ref == q.source)
            )
            if not source or source.parent_ref != q.parent:
                raise problem("conflict")
        elif not q.parent or await tip_for(db, c.chat_ref, q.parent) != q.parent:
            raise problem("conflict")
    turn = new_native_ref()
    reply: Reply | None = None
    resolved_day = None
    if view and identity:
        parent = (
            await db.scalar(
                select(Turn).where(
                    Turn.chat_ref == c.chat_ref,
                    Turn.turn_ref == q.parent,
                    Turn.status == "completed",
                )
            )
            if q.parent
            else None
        )
        owner = await db.scalar(
            select(Owner)
            .where(Owner.account_ref == account, Owner.self_person_ref == view.self_person_ref)
            .with_for_update()
        )
        if not owner:
            raise problem("session", 403)
        if reading:
            if parent and parent.timeline_day:
                kind = reading.kind
                if kind == "follow":
                    # Preserve the question, never the old answer. Do not silently
                    # broaden availability or sessions into a list of private titles.
                    for ancestor in await path(db, c.chat_ref, parent.turn_ref, limit=12):
                        if not ancestor.timeline_day or ancestor.status != "completed":
                            break
                        previous = parse_ask(
                            ancestor.question, day, ancestor.timeline_day, prior_kind="follow"
                        )
                        if not previous:
                            break
                        if previous.kind != "follow":
                            kind = previous.kind
                            break
                reading = (
                    parse_ask(q.question, day, parent.timeline_day, prior_kind=kind) or reading
                )
            if reading.kind == "follow":
                reading = replace(reading, day=None)
            answer, resolved_day = await ask_day(
                db, view, reading, turn, now, q.language == "it", identity.effective_zone_id
            )
            reply = Reply(answer)
        else:
            reply = await preference(db, view, q, parent, now, owner)
        if reply and not await session_active(db, principal, idle):
            raise problem("session", 403)
    if reply:
        plan: Plan | Resolution = Resolution("native", reply.text)
    elif candidate is not None and snapshot is not None:
        if (c.chat_ref, c.revision) != (snapshot.chat_ref, snapshot.revision):
            raise problem("conflict")
        plan = prepare(q, candidate, account, turn, now + timedelta(seconds=55))
    else:
        history = await context(db, c.chat_ref, q)
        plan = prepare(q, history, account, turn, now + timedelta(seconds=55))
    cost = 0
    if isinstance(plan, Plan):
        if not home.allowed(account):
            raise problem("disabled", 503)
        try:
            home.credential()
        except (ValueError, KeyError, OSError) as exc:
            raise problem("disabled", 503) from exc
        cost = plan.maximum
        if not await affordable(db, cost):
            raise problem("budget", 429)
        pending = await db.scalar(
            select(func.count())
            .select_from(Turn)
            .join(Conversation)
            .where(Conversation.account_ref == account, Turn.status == "running")
        )
        if pending and pending >= 2:
            raise problem("busy", 429)
    row = Turn(
        turn_ref=turn,
        request_language=q.language,
        expected_head=q.head,
        view_zone_id=q.view_zone_id,
        read_zone=view.effective_zone_id if view and reply else None,
        timeline_day=resolved_day,
        proposal_activity_ref=reply.proposed if reply else None,
        proposal_revision=reply.revision if reply else None,
        chat_ref=c.chat_ref,
        request_ref=q.request,
        parent_ref=q.parent,
        question=q.question,
        source_ref=q.source,
        quote_ref=q.quote,
        quotation=q.excerpt,
        created_at=now,
        status="running",
        model=plan.model if isinstance(plan, Plan) else "boundary",
        reserved=cost,
        charge=cost,
    )
    if c.head_ref is not None:
        c.revision += 1
    c.head_ref = row.turn_ref
    c.updated_at = now
    db.add(row)
    job = None
    if isinstance(plan, Plan):
        job = Job(principal, plan, idle)
    else:
        if not plan.text:
            raise problem("disabled", 503)
        row.answer = plan.text
        row.status = "completed"
        row.finished_at = now
    return ChatReceipt(id=q.id, turn=turn, state=row.status), job


async def active(factory: Factory, job: Job) -> bool:
    async with factory.begin() as db:
        return await db.scalar(
            select(Turn.status).where(Turn.turn_ref == job.turn)
        ) == "running" and await authorized(db, job)


async def execute(ledger: Ledger) -> Answer:
    plan = ledger.job.plan
    policy = policy_for(
        plan.question, plan.language, plan.quoted, ledger.claim, prior=plan.selection.routing
    )
    option = policy.options[0]
    dialogue = Dialogue(
        option.runtime,
        option.budget,
        LIMITS,
        lambda _: plan.access,
        lambda _, output: safe_answer(output),
        policy=policy,
        home_instructions=home.SYSTEM,
        settle=ledger.settle,
    )
    signal = ModelCancellationSignal()
    task = asyncio.create_task(dialogue.run_projected(plan.turn, plan.history, signal))
    try:
        while not task.done():
            done, _ = await asyncio.wait({task}, timeout=1)
            if not done and not await active(ledger.factory, ledger.job):
                signal.cancel()
                break
        return await task
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


async def complete(factory: Factory, job: Job) -> None:
    started = monotonic()
    ledger = Ledger(factory, job)
    answer = Answer("cancelled")
    if await active(factory, job):
        answer = await execute(ledger)
    async with factory.begin() as db:
        c, row = await locked_turn(db, job)
        entries = await attempts(db, row)
        # Another worker owns this turn. Never overwrite its receipt or publish twice.
        if (
            [a.attempt_ref for a in entries] != ledger.claimed
            or row.finished_at
            or row.status != "running"
        ):
            if not entries:
                aggregate(row, entries)
            return
        aggregate(row, entries)
        if c.deleted or c.head_ref != job.turn:
            return
        row.latency_ms = round((monotonic() - started) * 1000)
        row.finished_at = datetime.now(UTC)
        c.revision += 1
        if (
            not await authorized(db, job)
            or not await unchanged(db, c.chat_ref, job.plan.stamps)
            or answer.reason in {"cancelled", "access_changed"}
        ):
            row.status = "stopped"
        elif any(a.outcome in {"unknown", "dispatching", "conflict"} for a in entries):
            row.status = "unknown"
        elif (
            answer.text
            and answer.reason == "published"
            and entries
            and entries[-1].outcome == "completed"
            and entries[-1].attempt_ref == answer.attempt
            and row.finished_at < job.plan.access.expires
        ):
            row.status = "completed"
            row.answer = answer.text
        elif answer.reason in {"refused", "verification_failed", "repair_required"}:
            row.status = "refused"
        else:
            row.status = "failed"
