"""Private, turn-bound evidence of how a proposed start was selected.

No calendar contents, preference values, conversation text or reusable grants.
A later explanation checks the decisive versions under the memory owner lock.
"""

import re
from datetime import UTC, datetime
from typing import override
from uuid import UUID, uuid5

from pydantic import AwareDatetime, BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.memory import targets
from dante.modules.memory.admission import normalized
from dante.modules.memory.owner import current_knowledge, locked
from dante.modules.memory.rules import Resolution, SeriesKind, resolve


def requested(text: str) -> bool:
    # Only a self-contained question about the previous choice. No quoted,
    # compound, or differently qualified turn can inherit the private scope.
    return bool(
        re.fullmatch(
            r"(?:(?:perch[éeè]|come mai|per quale motivo)(?: (?:hai (?:scelto|proposto|suggerito) )?"
            r"(?:(?:proprio )?(?:quest[oa]|quell[oa]|quell'|quest'|tale) ?(?:orario|ora|fascia|proposta)))?"
            r"|why(?: (?:(?:did you (?:choose|suggest|pick|propose)|suggest|pick|choose) )?(?:that|this) (?:time|slot|time slot|time band|suggestion))?)",
            normalized(text),
        )
    )


def unavailable(it: bool) -> str:
    return (
        "Non posso più verificare il motivo di questa proposta."
        if it
        else "I can no longer verify the reason for this suggestion."
    )


class Proof(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    @override
    def __repr_args__(self) -> tuple[()]:
        return ()

    kind: SeriesKind
    ref: UUID
    start: AwareDatetime
    uses_duration: bool
    preferred: bool
    basis: UUID

    @staticmethod
    def capture(
        ctx: DanteContext,
        turn: UUID,
        kind: SeriesKind,
        ref: UUID,
        state: UUID,
        start: datetime,
        effective: Resolution,
        *,
        uses_duration: bool,
        preferred: bool,
    ) -> Proof:
        versions = []
        for required, row in ((uses_duration, effective.minutes), (preferred, effective.period)):
            if required and (row is None or row.disposition != "SET"):
                raise ValueError("unavailable selection basis")
            if required and row is not None:
                versions.append((row.field_ref, row.revision, row.generation))
        # A comparison token only. Access is independently checked on every projection.
        key = (
            ctx.principal.account_ref,
            ctx.self_person_ref,
            ctx.principal.auth_session_ref,
            ctx.effective_zone_id,
            kind,
            ref,
            state,
            start.isoformat(),
            uses_duration,
            preferred,
            versions,
        )
        return Proof(
            kind=kind,
            ref=ref,
            start=start,
            uses_duration=uses_duration,
            preferred=preferred,
            basis=uuid5(turn, repr(("slot-reason/v1", key))),
        )

    async def project(self, db: AsyncSession, ctx: DanteContext, turn: UUID, it: bool) -> str:
        missing = unavailable(it)
        owner = await locked(db, ctx)
        state = await targets.current(db, owner.self_person_ref, self.kind, self.ref)
        if state is None:
            return missing
        now = datetime.now(UTC)
        if (self.uses_duration or self.preferred) and not await current_knowledge(db, owner, now):
            return missing
        rules = await targets.proposal_fields(
            db,
            owner,
            self.kind,
            self.ref,
            state,
            now,
            open_duration=self.uses_duration,
            open_start=self.preferred,
        )
        try:
            effective = resolve(rules, self.start, now)
            actual = Proof.capture(
                ctx,
                turn,
                self.kind,
                self.ref,
                state,
                self.start,
                effective,
                uses_duration=self.uses_duration,
                preferred=self.preferred,
            )
        except ValueError:
            return missing
        delivered = datetime.now(UTC)
        if (
            delivered < now
            or actual != self
            or any(
                needed and row and row.ends_at and row.ends_at <= delivered
                for needed, row in (
                    (self.uses_duration, effective.minutes),
                    (self.preferred, effective.period),
                )
            )
        ):
            return missing
        if not self.preferred:
            return (
                "Era il primo spazio libero adatto."
                if it
                else "It was the first suitable free slot."
            )
        field = effective.period
        if not field or not field.period:
            return missing
        words = {
            "morning": ("la mattina", "the morning"),
            "afternoon": ("il pomeriggio", "the afternoon"),
            "evening": ("la sera", "the evening"),
        }
        if field.period not in words:
            return missing
        local, english = words[field.period]
        if it:
            when = " questa settimana" if field.weekly else ""
            return f"Ho scelto questo orario perché preferisci {local}{when}."
        when = " this week" if field.weekly else ""
        return f"I chose this time because you prefer {english}{when}."
