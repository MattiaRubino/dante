"""Confirmed choices only. Never infer a grant from chat history or a session."""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.time import local_day_utc_bounds

from .contracts import ChatSend
from .origin import CommandBasis, Operation

_PERIOD = {
    "al mattino": "morning",
    "la mattina": "morning",
    "di mattina": "morning",
    "nel pomeriggio": "afternoon",
    "al pomeriggio": "afternoon",
    "la sera": "evening",
    "di sera": "evening",
    "in the morning": "morning",
    "in the afternoon": "afternoon",
    "in the evening": "evening",
    "mornings": "morning",
    "evenings": "evening",
}
_TITLE = r"([^\n,;!?]{1,160}?)"
_DECLARATION = re.compile(
    r"(?:(?:ricorda(?: che)?|correggi|remember(?: that)?|update)[: ,]+)?"
    r"(?:(questa settimana|this week)[, ]+)?(?:per |for )"
    + _TITLE
    + r"[, ]+(?:preferisco|i prefer|i always prefer|vorrei) (?:sempre )?(?:blocchi da |blocks of )?"
    r"(?:(\d{1,4}) (?:minuti|min|minutes)|(" + r"mezz'ora|half an hour|un'ora|an hour" + r"))?"
    r" ?(" + "|".join(_PERIOD) + r")?(?: (questa settimana|this week))?"
)
_CONTROL = {
    "disattiva la memoria": "pause",
    "sospendi la memoria": "pause",
    "disable memory": "pause",
    "pause memory": "pause",
    "riattiva la memoria": "resume",
    "attiva la memoria": "resume",
    "enable memory": "resume",
    "resume memory": "resume",
    "cosa ricordi": "inspect",
    "che preferenze hai salvato": "inspect",
    "preferenze salvate": "inspect",
    "che cosa ricordi": "inspect",
    "cosa ricordi di me": "inspect",
    "le mie preferenze": "inspect",
    "what do you remember": "inspect",
    "what do you remember about me": "inspect",
    "my preferences": "inspect",
}
_YES = {
    "sì",
    "si",
    "sì grazie",
    "sì, salva",
    "si salva",
    "salva",
    "yes",
    "yes, save it",
    "save it",
    "confermo",
    "confirm",
}
_NO = {"no", "non salvare", "no grazie", "no, grazie", "don't save", "do not save", "annulla"}
_TARGET = re.compile(
    r"(dimentica|forget|cosa ricordi (?:di|per)|che cosa ricordi (?:di|per)|(?:quali sono le mie )?preferenze per|quanto tempo preferisco per|quanto tempo dedicare a|quando preferisco fare|quale preferenza vale per|how long do i prefer for|what do you remember (?:about|for)|preferences for|what do i prefer for) (?:la preferenza per |le preferenze per )?"
    + _TITLE
)


@dataclass(frozen=True)
class Choice:
    title: str
    minutes: int | None
    period: str | None
    weekly: bool


@dataclass(frozen=True)
class Reply:
    text: str
    proposed: UUID | None = None
    revision: UUID | None = None


def literal(title: str) -> str:
    # Render source data as inline code, never as a link or markup.
    return "\u0060" + " ".join(title.replace("\u0060", "'").split())[:160] + "\u0060"


def normalized(text: str) -> str:
    return " ".join(text.casefold().replace("\u2019", "'").split()).strip(" .!?")


def declaration(text: str) -> Choice | None:
    if len(text) > 350 or "\n" in text or text.rstrip().endswith("?"):
        return None
    m = _DECLARATION.fullmatch(normalized(text))
    if not m:
        return None
    week, title, duration, hour, period, last = m.groups()
    minutes = (
        int(duration)
        if duration
        else (30 if hour.startswith(("mezz", "half")) else 60)
        if hour
        else None
    )
    if (minutes is None and not period) or (minutes is not None and not 1 <= minutes <= 1440):
        return None
    return Choice(title.strip(), minutes, _PERIOD.get(period), bool(week or last))


def describe(minutes: int | None, period: str | None, it: bool) -> str:
    values = []
    if minutes:
        values.append(f"{minutes} min")
    if period:
        values.append(
            {"morning": "mattina", "afternoon": "pomeriggio", "evening": "sera"}[period]
            if it
            else period
        )
    return " · ".join(values)


def expiry(now: datetime, zone: str) -> datetime:
    local = now.astimezone(ZoneInfo(zone)).date()
    return local_day_utc_bounds(local + timedelta(days=7 - local.weekday()), zone)[0]


def requested_operation(q: ChatSend, parent: Turn | None) -> Operation | None:
    text = normalized(q.question)
    if parent and parent.proposal_revision and text in _YES | _NO:
        return Operation.SAVE if text in _YES else Operation.CONTROL
    choice = declaration(q.question)
    if choice:
        previous = declaration(parent.question) if parent and parent.proposal_revision else None
        if previous and (choice.title, choice.weekly) == (previous.title, previous.weekly):
            return Operation.CORRECT
        return Operation.PREFERENCE
    target = _TARGET.fullmatch(text)
    action = _CONTROL.get(text)
    if action in {"pause", "resume"} or (target and target[1] in {"dimentica", "forget"}):
        return Operation.CONTROL
    if target or action == "inspect":
        return Operation.READ
    return None


async def preference(
    db: AsyncSession,
    ctx: DanteContext,
    q: ChatSend,
    parent: Turn | None,
    now: datetime,
    owner: Owner,
    basis: CommandBasis,
) -> Reply | None:
    text = normalized(q.question)
    it = q.language == "it"

    def say(italian: str, english: str) -> Reply:
        return Reply(italian if it else english)

    action = _CONTROL.get(text)
    target = _TARGET.fullmatch(text)
    choice = declaration(q.question)
    pending = parent is not None and parent.proposal_revision is not None
    deciding = pending and text in _YES | _NO
    if not (choice or action or target or deciding):
        if re.match(
            r"^(?:ricorda |remember |(?:per|for) .{1,160} (?:preferisco|i prefer|i always prefer) )",
            text,
        ):
            return say(
                "Non ho salvato nulla. Indica una sola attività, la durata in minuti o la fascia oraria.",
                "Nothing saved. Specify one activity and a duration in minutes or time of day.",
            )
        return None
    forgetting = bool(target and target[1] in ("dimentica", "forget"))
    if (deciding or forgetting or action in {"pause", "resume"}) and "?" in q.question:
        return say("Non ho effettuato modifiche.", "No changes made.")
    if q.quote or q.source or "\n" in q.question:
        return say(
            "Per gestire le preferenze scrivimi un nuovo messaggio senza citazioni.",
            "Use a new message without quotes to manage preferences.",
        )
    if (forgetting or action in {"pause", "resume"}) and basis.operation is not Operation.CONTROL:
        raise ValueError("Invalid control basis")
    if action in {"pause", "resume"}:
        owner.memory_revision = uuid7()
        owner.memory_paused = action == "pause"
        if owner.memory_paused:
            return say(
                "Memoria sospesa. Le preferenze restano salvate ma non verranno usate.",
                "Memory paused. Saved preferences won't be used.",
            )
        return say("Memoria riattivata.", "Memory resumed.")
    if owner.memory_paused and not forgetting:
        return say("La memoria è sospesa.", "Memory is paused.")
    account = ctx.principal.account_ref
    actor = ctx.self_person_ref
    scope = (Rule.account_ref == account, Rule.self_person_ref == actor)
    await db.execute(delete(Rule).where(*scope, Rule.until_at <= now))
    if deciding:
        if parent is None:
            raise ValueError("Invalid local request state")
        if (
            not basis.permits(Operation.SAVE if text in _YES else Operation.CONTROL, parent)
            or parent.proposal_revision != owner.memory_revision
            or q.parent != q.head
            or not parent.proposal_activity_ref
        ):
            return say("Questa proposta non è più valida.", "This proposal is no longer valid.")
        owner.memory_revision = uuid7()
        if text in _NO:
            return say("Preferenza non salvata.", "Preference not saved.")
        choice = declaration(parent.question)
        if (
            not choice
            or parent.read_zone != ctx.effective_zone_id
            or (choice.weekly and expiry(parent.created_at, parent.read_zone) <= now)
        ):
            return say(
                "È cambiato il periodo o il fuso. Ripeti la preferenza.",
                "The period or time zone changed. Please repeat your preference.",
            )
    title = choice.title if choice else target[2] if target else None
    selected = None
    if title:
        matches = list(
            await db.scalars(
                select(Activity)
                .where(
                    Activity.self_person_ref == actor,
                    Activity.retired_at.is_(None),
                    func.lower(Activity.title) == func.lower(title),
                )
                .limit(2)
            )
        )
        if len(matches) != 1:
            return say(
                "Non trovo una sola attività con questo titolo. Indica il titolo esatto. Non ho modificato nulla.",
                "I need a unique activity title. Nothing changed.",
            )
        selected = matches[0]
    if choice and selected:
        label = literal(selected.title) + " · " + describe(choice.minutes, choice.period, it)
        until = expiry(now, ctx.effective_zone_id) if choice.weekly else None
        if until:
            label += (
                " · solo questa settimana" if it else " · this week only"
            ) + f" ({ctx.effective_zone_id})"
        if not deciding:
            if basis.operation is Operation.CORRECT and (
                not basis.permits(Operation.CORRECT, parent)
                or not parent
                or parent.proposal_activity_ref != selected.activity_ref
                or parent.proposal_revision != owner.memory_revision
            ):
                return say("Questa proposta non è più valida.", "This proposal is no longer valid.")
            existing_rule = await db.scalar(
                select(Rule).where(
                    *scope,
                    Rule.activity_ref == selected.activity_ref,
                    Rule.temporary == choice.weekly,
                )
            )
            if existing_rule and (
                existing_rule.minutes,
                existing_rule.period,
                existing_rule.until_at,
            ) == (choice.minutes, choice.period, until):
                return Reply(("Preferenza già salvata. " if it else "Already saved. ") + label)
            owner.memory_revision = uuid7()
            prompt = (
                "Salvo questa preferenza per le altre chat? Sostituirà quella dello stesso tipo per questa attività."
                if it
                else "Save this preference across chats? It replaces the existing preference of this type for this activity."
            )
            return Reply(label + "\n\n" + prompt, selected.activity_ref, owner.memory_revision)
        if parent is None:
            raise ValueError("Invalid local request state")
        if parent.proposal_activity_ref != selected.activity_ref:
            return say(
                "L'attività è cambiata. Non ho salvato nulla.",
                "The activity changed. Nothing saved.",
            )
        await db.execute(
            delete(Rule).where(
                *scope, Rule.activity_ref == selected.activity_ref, Rule.temporary == choice.weekly
            )
        )
        db.add(
            Rule(
                account_ref=account,
                self_person_ref=actor,
                activity_ref=selected.activity_ref,
                temporary=choice.weekly,
                period=choice.period,
                minutes=choice.minutes,
                zone_id=ctx.effective_zone_id,
                since_at=now,
                until_at=until,
                confirmed_at=now,
                revision=uuid7(),
            )
        )
        await db.flush()
        return Reply(("Preferenza salvata. " if it else "Preference saved. ") + label)
    if forgetting and selected:
        owner.memory_revision = uuid7()
        await db.execute(delete(Rule).where(*scope, Rule.activity_ref == selected.activity_ref))
        return say(
            "Non conserverò preferenze per questa attività. La cronologia resta invariata.",
            "No preferences retained for this activity. History is unchanged.",
        )
    query = (
        select(Rule, Activity.title)
        .join(Activity, Activity.activity_ref == Rule.activity_ref)
        .where(
            *scope,
            Activity.self_person_ref == actor,
            Activity.retired_at.is_(None),
            Rule.since_at <= now,
        )
    )
    if selected:
        query = query.where(Rule.activity_ref == selected.activity_ref)
    # Inspection lists the two independent records. An applicability question
    # resolves each dimension once, falling back only for unspecified fields.
    effective = bool(
        target
        and not target[1].startswith(("cosa ricordi", "che cosa ricordi", "what do you remember"))
    )
    rows = await db.execute(
        query.order_by(Activity.title, Rule.activity_ref, Rule.temporary.desc()).limit(101)
    )
    material = rows.all()
    if effective and material:
        first, name = material[0]
        base = material[-1][0]
        values = describe(first.minutes or base.minutes, first.period or base.period, it)
        suffix = ""
        if first.until_at:
            through = first.until_at.astimezone(ZoneInfo(first.zone_id)).date() - timedelta(days=1)
            suffix = f" · {'fino al' if it else 'through'} {through} ({first.zone_id})"
        return Reply(
            ("Preferenza attuale" if it else "Current preference")
            + f" · {literal(name)} · {values}{suffix}"
        )
    lines = []
    for rule, name in material:
        details = describe(rule.minutes, rule.period, it)
        if rule.until_at:
            through = rule.until_at.astimezone(ZoneInfo(rule.zone_id)).date() - timedelta(days=1)
            details += f" · {'fino al' if it else 'through'} {through} ({rule.zone_id})"
        else:
            details += " · base"
        lines.append(
            f"- {literal(name)} · {details} · {rule.confirmed_at.astimezone(ZoneInfo(rule.zone_id)):%Y-%m-%d}"
        )
    if not lines:
        return say(
            "Non ho preferenze salvate per questa richiesta.",
            "No saved preferences match this request.",
        )
    return Reply(
        ("Preferenze confermate in chat" if it else "Preferences confirmed in chat")
        + "\n\n"
        + "\n".join(lines[:100])
        + (" …" if len(lines) > 100 else "")
    )


async def applicable(
    db: AsyncSession, ctx: DanteContext, refs: set[UUID], day: date, now: datetime, it: bool
) -> dict[UUID, str]:
    """Only explicit combined requests, exact visible activity identities and present or future days."""
    if not refs:
        return {}
    start, end = local_day_utc_bounds(day, ctx.effective_zone_id)
    if end <= now:
        return {}
    instant = max(start, now)
    rows = await db.scalars(
        select(Rule)
        .join(Owner, Owner.account_ref == Rule.account_ref)
        .join(Activity, Activity.activity_ref == Rule.activity_ref)
        .where(
            Owner.account_ref == ctx.principal.account_ref,
            Owner.self_person_ref == ctx.self_person_ref,
            Owner.memory_paused.is_not(True),
            Rule.self_person_ref == ctx.self_person_ref,
            Rule.activity_ref.in_(refs),
            Activity.self_person_ref == ctx.self_person_ref,
            Activity.retired_at.is_(None),
            Rule.since_at <= instant,
            Rule.confirmed_at <= now,
            Rule.until_at.is_(None) | (Rule.until_at >= end),
        )
        .order_by(Rule.temporary)
    )
    values: dict[UUID, tuple[int | None, str | None]] = {}
    for rule in rows:
        minutes, period = values.get(rule.activity_ref, (None, None))
        values[rule.activity_ref] = (rule.minutes or minutes, rule.period or period)
    return {ref: describe(*pair, it) for ref, pair in values.items()}
