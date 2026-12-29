"""Resolve explicit civil-band instructions against direct, live activity context."""

import re
from dataclasses import dataclass, replace
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.preference_language import indirect_subject
from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity
from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.database.mappings.chat import MemoryReceiptRow as Receipt
from dante.platform.database.titles import title_expression

from .admission import TARGET, YES, normalized, series_name
from .rules import Band, FieldChange

BAND_NAMES: dict[Band, tuple[str, str]] = {
    "morning": ("mattina", "morning"),
    "afternoon": ("pomeriggio", "afternoon"),
    "evening": ("sera", "evening"),
    "night": ("notte", "night"),
}
_WORDS: dict[str, Band] = {
    "la mattina": "morning",
    "al mattino": "morning",
    "di mattina": "morning",
    "in the morning": "morning",
    "mornings": "morning",
    "il pomeriggio": "afternoon",
    "nel pomeriggio": "afternoon",
    "in the afternoon": "afternoon",
    "afternoons": "afternoon",
    "la sera": "evening",
    "di sera": "evening",
    "in the evening": "evening",
    "evenings": "evening",
    "la notte": "night",
    "di notte": "night",
    "at night": "night",
}
_TITLE = r"[\w][\w '\u2019.-]{0,119}?"
_LIMIT = re.compile(
    rf"(?:(?:per|for) (?P<before>{_TITLE})[, ]+)?"
    r"(?P<verb>mai|non voglio mai(?: studiare| fare)?|non voglio studiare mai|never(?: study)?|i never want to study|preferisco studiare|i prefer studying|rimuovi il divieto per|remove the restriction for) "
    rf"(?P<time>{'|'.join(_WORDS)})(?: (?:per|for) (?P<after>{_TITLE}))?"
)
QUESTION = (
    "Per quale attività? Indicami il titolo esatto.",
    "Which activity? Give me its exact title.",
)


@dataclass(frozen=True, slots=True, repr=False)
class Directive:
    operation: Literal["exclude", "release", "prefer"]
    band: Band
    title: str | None = None
    reference: UUID | None = None

    def choice(self) -> FieldChange:
        if self.operation != "prefer" or self.band == "night":
            raise ValueError("not_a_start_preference")
        return FieldChange(weekly=False, dimension="period", operation="SET", period=self.band)


def parse(text: str) -> Directive | None:
    if "?" in text or "\n" in text or len(text) > 250:
        return None
    match = _LIMIT.fullmatch(normalized(text))
    if not match or (match["before"] and match["after"]):
        return None
    title = match["before"] or match["after"]
    band = _WORDS[match["time"]]
    if match["verb"].startswith(("preferisco", "i prefer")):
        return Directive("prefer", band, title) if band != "night" else None
    if match["verb"].startswith(("rimuovi", "remove")):
        return Directive("release", band, title)
    return Directive("exclude", band, title)


def direct_parent(parent: Turn | None, branch: UUID) -> bool:
    return bool(
        parent
        and parent.chat_ref == branch
        and parent.status == "completed"
        and parent.model == "boundary"
        and not (
            parent.quote_ref or parent.source_ref or parent.quotation or parent.timeline_action
        )
    )


async def contextual(
    db: AsyncSession, account: UUID, person: UUID, branch: UUID, text: str, parent: Turn | None
) -> Directive | None:
    instruction = parse(text)
    if not parent or not direct_parent(parent, branch) or (instruction and instruction.title):
        return instruction
    if not instruction:
        if parent.answer not in QUESTION or not (previous := parse(parent.question)):
            return None
        name = normalized(text)
        if (
            "?" in text
            or "\n" in text
            or not re.fullmatch(_TITLE, name)
            or name in YES | {"no", "annulla", "cancel", "non salvare questo"}
        ):
            return None
        return replace(previous, title=name)
    # A proposal on this very branch or its just-adopted receipt identifies
    # the subject. Neither a generated answer nor another chat may select it.
    if parent.proposal_activity_ref and parent.proposal_revision:
        return replace(instruction, reference=parent.proposal_activity_ref)
    receipt = (
        await db.execute(
            select(Receipt.chat_result, Receipt.generation, Receipt.revision).where(
                Receipt.account_ref == account,
                Receipt.self_person_ref == person,
                Receipt.request_ref == parent.turn_ref,
            )
        )
    ).one_or_none()
    if receipt and receipt.chat_result in {"adopted", "corrected"}:
        if parent.parent_ref and normalized(parent.question) in YES:
            previous_turn = await db.get(Turn, parent.parent_ref)
            if previous_turn and direct_parent(previous_turn, branch):
                return replace(instruction, reference=previous_turn.proposal_activity_ref)
        # A direct declaration has no proposal. Follow the committed identity,
        # never a reused title or a receipt whose personal fields were erased.
        targets = list(
            await db.scalars(
                select(Rule.target_ref)
                .where(
                    Rule.account_ref == account,
                    Rule.self_person_ref == person,
                    Rule.generation == receipt.generation,
                    Rule.revision == receipt.revision,
                    Rule.origin == "CHAT",
                )
                .distinct()
                .limit(2)
            )
        )
        if len(targets) == 1:
            return replace(instruction, reference=targets[0])
    if (match := TARGET.fullmatch(normalized(parent.question))) and match[1] not in {
        "dimentica",
        "forget",
    }:
        return replace(instruction, title=match[2])
    return instruction


async def subject(db: AsyncSession, person: UUID, request: Directive) -> Activity | None:
    if request.title and (series_name(request.title) or indirect_subject(request.title)):
        return None
    if not request.reference and not request.title:
        return None
    matches = list(
        await db.scalars(
            select(Activity)
            .where(
                Activity.self_person_ref == person,
                Activity.retired_at.is_(None),
                Activity.activity_ref == request.reference
                if request.reference
                else title_expression(Activity.title) == title_expression(request.title),
            )
            .limit(2)
        )
    )
    return matches[0] if len(matches) == 1 else None
