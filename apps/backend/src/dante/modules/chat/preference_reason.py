"""Recheck one decisive field of a direct preference read, only on request."""

import re
from datetime import UTC, datetime
from typing import override
from uuid import UUID, uuid5

from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.memory import targets
from dante.modules.memory.admission import normalized
from dante.modules.memory.owner import current_knowledge, locked
from dante.modules.memory.rules import Resolution, SeriesKind, resolve
from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule

from .series_reason import unavailable

_WORDS = {
    "morning": ("la mattina", "the morning"),
    "afternoon": ("il pomeriggio", "the afternoon"),
    "evening": ("la sera", "the evening"),
}
_QUESTION = re.compile(
    r"(?:perch[éeè]|come mai|per quale motivo|why)"
    r"(?: (?:proprio |exactly )?(?:(?P<number>\d{1,4}) (?:minut[io]|minutes?|min)"
    r"|(?P<duration>questa durata|this duration|that duration)"
    r"|(?P<period>(?:hai (?:scelto|proposto|suggerito) )?(?:proprio )?"
    r"(?:questa|quella|tale) fascia|(?:(?:did you (?:choose|suggest|pick|propose)|suggest|pick|choose) )?"
    r"(?:this|that) time (?:of day|band))"
    r"|(?P<name>(?:la )?(?:mattina|sera)|(?:il )?pomeriggio|(?:the )?(?:morning|afternoon|evening)s?)))?"
)


def requested(text: str) -> bool:
    return bool(_QUESTION.fullmatch(normalized(text)))


def asks_for_period(text: str) -> bool:
    """A specific field wins over the generic reason for a proposed time."""
    match = _QUESTION.fullmatch(normalized(text))
    return bool(match and match["period"])


class Proof(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    @override
    def __repr_args__(self) -> tuple[()]:
        return ()

    ref: UUID
    kind: SeriesKind | None
    state: UUID | None
    minutes: UUID | None
    period: UUID | None

    @staticmethod
    def capture(
        ctx: DanteContext,
        turn: UUID,
        ref: UUID,
        kind: SeriesKind | None,
        state: UUID | None,
        effective: Resolution,
        *,
        at: datetime | None = None,
    ) -> Proof | None:
        def seal(row: Rule | None) -> UUID | None:
            if row is None or row.disposition != "SET":
                return None
            key = (
                ctx.principal.account_ref,
                ctx.self_person_ref,
                ctx.principal.auth_session_ref,
                ctx.effective_zone_id,
                ref,
                kind,
                state,
                at.astimezone(UTC).isoformat() if at else None,
                row.dimension,
                row.field_ref,
                row.revision,
                row.generation,
            )
            return uuid5(turn, repr(("preference-reason/v1", key)))

        minutes, period = seal(effective.minutes), seal(effective.period)
        if not minutes and not period:
            return None
        return Proof(ref=ref, kind=kind, state=state, minutes=minutes, period=period)

    async def project(
        self,
        db: AsyncSession,
        ctx: DanteContext,
        turn: UUID,
        it: bool,
        question: str,
        *,
        at: datetime | None = None,
    ) -> str:
        missing = unavailable(it)
        q = _QUESTION.fullmatch(normalized(question))
        if not q:
            return missing
        duration = bool(q["number"] or q["duration"])
        period = bool(q["name"] or q["period"])
        if not (duration or period):
            duration, period = bool(self.minutes), bool(self.period)
        if duration == period or not (self.minutes if duration else self.period):
            return missing
        owner = await locked(db, ctx)
        if owner.memory_paused:
            return missing
        now = datetime.now(UTC)
        if not await current_knowledge(db, owner, now):
            return missing
        if self.kind:
            if not self.state:
                return missing
            rules = await targets.proposal_fields(
                db,
                owner,
                self.kind,
                self.ref,
                self.state,
                now,
                open_duration=duration,
                open_start=period,
            )
        else:
            rules = await targets.activity_fields(
                db,
                owner.account_ref,
                owner.self_person_ref,
                {self.ref},
                now,
                open_duration=duration,
                open_start=period,
                planning=False,
            )
        delivered = datetime.now(UTC)
        if delivered < now:
            return missing
        effective = resolve(rules, at or delivered, now)
        actual = Proof.capture(ctx, turn, self.ref, self.kind, self.state, effective, at=at)
        row = effective.minutes if duration else effective.period
        if not actual or not row or (row.ends_at and row.ends_at <= delivered):
            return missing
        if duration:
            if (
                actual.minutes != self.minutes
                or not row.minutes
                or (q["number"] and int(q["number"]) != row.minutes)
            ):
                return missing
            value = (
                f"{row.minutes} {'minuti' if it else 'minutes'}"
                if row.minutes != 1
                else ("1 minuto" if it else "1 minute")
            )
        else:
            if actual.period != self.period or not row.period or row.period not in _WORDS:
                return missing
            names = _WORDS[row.period]
            if q["name"] and q["name"].split()[-1].removesuffix("s") not in {
                n.split()[-1] for n in names
            }:
                return missing
            value = names[0 if it else 1]
        if it:
            return (
                ("Per questa settimana hai indicato " if row.weekly else "Hai indicato ")
                + value
                + "."
            )
        return f"You selected {value}" + (" for this week." if row.weekly else ".")
