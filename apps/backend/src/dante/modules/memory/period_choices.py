"""Review-only evidence. Never order plans, infer from an agenda, or adopt without consent."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule

from . import declarations
from .rules import BANDS, FieldChange, Period, exclusions, layers, upcoming

WINDOW = timedelta(days=90)


class PeriodSuggestion(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    basis: UUID
    target: UUID
    name: str
    period: Period
    count: int

    def change(self) -> FieldChange:
        return FieldChange(weekly=False, dimension="period", operation="SET", period=self.period)


@dataclass(frozen=True, slots=True)
class Decision:
    ref: UUID
    day: date
    at: datetime
    period: Period
    other: Period
    position: int


def band(minute: int) -> Period | None:
    for key in ("morning", "afternoon", "evening"):
        if BANDS[key][0] <= minute < BANDS[key][1]:
            return key
    return None


def review(
    target: UUID,
    name: str,
    decisions: list[Decision],
    now: datetime,
    zone: str,
) -> PeriodSuggestion | None:
    # Each placement date is at most one opportunity. A later choice for that
    # same date replaces the earlier selection rather than corroborating it.
    days: dict[date, Decision] = {}
    for d in sorted(decisions, key=lambda x: (x.at, x.ref)):
        if now - WINDOW < d.at <= now:
            days[d.day] = d
    votes = list(days.values())
    if len(votes) < 6 or len({v.period for v in votes}) != 1:
        return None
    local = ZoneInfo(zone)
    weeks = {v.at.astimezone(local).isocalendar()[:2] for v in votes}
    if len(weeks) < 3 or {v.position for v in votes} != {0, 1}:
        return None
    # At least one pair has to be witnessed in both orders. Seeing an
    # unrelated alternative only in the second position cannot prove this.
    if any(v.period == v.other for v in votes) or not any(
        {x.position for x in votes if x.other == other} == {0, 1}
        for other in {v.other for v in votes}
    ):
        return None
    token = uuid5(target, repr(("review-period/v1", name, zone, votes)))
    return PeriodSuggestion(
        basis=token, target=target, name=name, period=votes[0].period, count=len(votes)
    )


async def enabled(db: AsyncSession, owner: Owner) -> bool:
    if owner.memory_paused:
        return False
    controls = await declarations.load(db, owner)
    return not (controls.periods_rejected or controls.periods_blocked)


# Only committed, witnessed selections on the owner's live branch. No text
# or answer is read. A new review must reproduce the selected steps, not
# trust an ordinal detached from the display that authorized the decision.
_DECISIONS = text("""
WITH RECURSIVE path(chat_ref,turn_ref) AS (
 SELECT c.chat_ref,c.head_ref FROM dante.chat_conversation c
 WHERE c.account_ref=:account AND NOT c.deleted AND NOT c.archived AND c.head_ref IS NOT NULL
   AND EXISTS (SELECT FROM dante.chat_turn v WHERE v.chat_ref=c.chat_ref
               AND v.created_at>:since AND v.created_at<=:now AND v.status='completed'
               AND v.presentation_state IS NOT NULL
               AND CAST(v.presentation_state AS jsonb)->>'period_review' IS NOT NULL)
 UNION
 SELECT p.chat_ref,t.parent_ref FROM path p JOIN dante.chat_turn t USING(chat_ref,turn_ref)
 WHERE t.status<>'deleted' AND t.parent_ref IS NOT NULL
)
SELECT t.turn_ref,t.created_at,CAST(t.presentation_state AS jsonb)->>'period_review',
       chosen.i,chosen.step->'slot'->>0 AS slot, other.step->'slot'->>0 AS alternative
FROM path JOIN dante.chat_turn t USING(chat_ref,turn_ref)
JOIN dante.chat_turn p ON p.turn_ref=t.parent_ref AND p.chat_ref=t.chat_ref
CROSS JOIN LATERAL (SELECT CAST(t.timeline_action AS jsonb) AS result,
    CAST(p.timeline_action AS jsonb) AS offered, CAST(t.presentation_state AS jsonb) AS proof) j
CROSS JOIN LATERAL (VALUES (0),(1)) pos(i)
CROSS JOIN LATERAL (SELECT pos.i, offered->'choices'->pos.i->'bundle' AS bundle,
    offered->'choices'->pos.i->'bundle'->'steps'->0 AS step) chosen
CROSS JOIN LATERAL (SELECT offered->'choices'->(1-pos.i)->'bundle'->'steps'->0 AS step) other
WHERE t.status='completed' AND p.status='completed' AND t.model='boundary' AND p.model='boundary'
  AND t.created_at>:since AND t.created_at<=:now
  AND t.source_ref IS NULL AND t.quote_ref IS NULL AND p.source_ref IS NULL AND p.quote_ref IS NULL
  AND proof->>'period_review' IS NOT NULL AND offered->>'equivalent'='true'
  AND result->>'state'='applied' AND result->>'zone'=:zone
  AND result->>'actor'=:actor AND result->>'owner'=:account_text
  AND result->>'applied_turn'=CAST(t.turn_ref AS text)
  AND chosen.bundle->>'owner'=:account_text AND chosen.bundle->>'actor'=:actor
  AND chosen.bundle->>'session'=result->>'session' AND chosen.bundle->>'zone'=:zone
  AND result->'steps'=chosen.bundle->'steps'
  AND chosen.step->>'subject'=proof->>'period_review'
  AND other.step->>'subject'=proof->>'period_review'
  AND chosen.step->'change'->>'kind'='move' AND other.step->'change'->>'kind'='move'
  AND EXISTS (SELECT FROM jsonb_array_elements(CAST(p.presentation_state AS jsonb)->'events') e
              WHERE e->>'event_ref'=proof->>'reply_to' AND e->>'turn'=CAST(p.turn_ref AS text)
              AND jsonb_array_length(e->'ordered_options')=2)
  AND NOT EXISTS (SELECT FROM dante.chat_turn u WHERE u.chat_ref=t.chat_ref AND u.parent_ref=t.turn_ref
                  AND u.status='completed' AND CAST(u.timeline_action AS jsonb)->>'state'='restored')
""")


async def suggestions(
    db: AsyncSession, owner: Owner, now: datetime, zone: str
) -> list[PeriodSuggestion]:
    if owner.memory_paused:
        return []
    controls = await declarations.load(db, owner)
    if controls.periods_blocked or controls.periods_rejected:
        return []
    since = max(now - WINDOW, controls.periods_since or now - WINDOW)
    records = await db.stream(
        _DECISIONS,
        {
            "account": owner.account_ref,
            "account_text": str(owner.account_ref),
            "actor": str(owner.self_person_ref),
            "zone": zone,
            "since": since,
            "now": now,
        },
    )
    groups: dict[UUID, list[Decision]] = defaultdict(list)
    async for ref, at, target, i, start, alternative in records:
        a, b = datetime.fromisoformat(start), datetime.fromisoformat(alternative)
        left = band(a.hour * 60 + a.minute)
        right = band(b.hour * 60 + b.minute)
        if left and right and left != right and a.date() == b.date():
            groups[UUID(target)].append(Decision(ref, a.date(), at, left, right, i))
    if not groups:
        return []
    names = await db.execute(
        select(Activity.activity_ref, Activity.title)
        .where(
            Activity.self_person_ref == owner.self_person_ref,
            Activity.retired_at.is_(None),
            Activity.activity_ref.in_(groups.keys()),
        )
        .order_by(Activity.activity_ref)
    )
    eligible = [
        suggestion
        for key, name in names
        if (suggestion := review(key, name, groups[key], now, zone)) is not None
    ]
    if not eligible:
        return []
    rules: dict[UUID, list[Rule]] = defaultdict(list)
    for rule in await db.scalars(
        select(Rule).where(
            Rule.account_ref == owner.account_ref,
            Rule.self_person_ref == owner.self_person_ref,
            Rule.target_ref.in_([item.target for item in eligible]),
        )
    ):
        rules[rule.target_ref].append(rule)
    result = []
    for suggestion in eligible:
        rows = rules[suggestion.target]
        if any(field == "period" for _, field in layers(rows, now, now)) or any(
            row.dimension == "period" for row in upcoming(rows, now)
        ):
            continue
        if suggestion.period not in exclusions(rows, now, now):
            result.append(suggestion)
    return result


async def clear(db: AsyncSession, owner: Owner, target: UUID | None) -> None:
    # Release the review link only. The original conversation, calendar,
    # presentation proof and the other groups keep their own lifecycles.
    await db.execute(
        text("""
        UPDATE dante.chat_turn t
        SET presentation_state=CAST(CAST(t.presentation_state AS jsonb)-'period_review' AS text)
        FROM dante.chat_conversation c
        WHERE c.chat_ref=t.chat_ref AND c.account_ref=:owner
          AND CAST(t.presentation_state AS jsonb)->>'period_review' IS NOT NULL
          AND (CAST(:target AS text) IS NULL OR CAST(t.presentation_state AS jsonb)->>'period_review'=:target)
    """),
        {"owner": owner.account_ref, "target": str(target) if target else None},
    )
