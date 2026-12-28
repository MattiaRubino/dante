"""Review-only evidence. Never order plans, infer from an agenda, or adopt without consent."""

import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.week_intent import option_ref
from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)

from . import declarations, targets
from .rules import BANDS, FieldChange, Period, exclusions, layers, upcoming

WINDOW = timedelta(days=90)
_MIN_CHOICES = 6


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


_PERIODS: tuple[Period, ...] = ("morning", "afternoon", "evening")


def band(minute: int) -> Period | None:
    for key in _PERIODS:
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
    votes = _qualify(decisions, now, zone)
    return _suggestion(target, name, zone, votes) if votes else None


def _qualify(decisions: list[Decision], now: datetime, zone: str) -> list[Decision] | None:
    if len(decisions) < _MIN_CHOICES:
        return None
    # Each placement date is at most one opportunity. A later choice for that
    # same date replaces the earlier selection rather than corroborating it.
    if now.utcoffset() is None:
        return None
    now = now.astimezone(UTC)
    seen: dict[UUID, Decision] = {}
    days: dict[date, Decision] = {}
    ambiguous: set[date] = set()
    for d in decisions:
        if d.at.utcoffset() is None:
            return None
        instant = d.at.astimezone(UTC)
        if not now - WINDOW < instant <= now:
            continue
        if (
            type(d.position) is not int
            or d.position not in (0, 1)
            or d.period not in _PERIODS
            or d.other not in _PERIODS
            or d.period == d.other
        ):
            return None
        d = Decision(d.ref, d.day, instant, d.period, d.other, d.position)
        if seen.setdefault(d.ref, d) != d:
            return None
        prior = days.get(d.day)
        if prior is None or d.at > prior.at:
            days[d.day] = d
            ambiguous.discard(d.day)
        elif d.at == prior.at and d != prior:
            ambiguous.add(d.day)
    if ambiguous:
        return None
    votes = sorted(days.values(), key=lambda x: (x.at, x.ref))
    if len(votes) < _MIN_CHOICES or len({v.period for v in votes}) != 1:
        return None
    local = ZoneInfo(zone)
    weeks = {v.at.astimezone(local).isocalendar()[:2] for v in votes}
    if len(weeks) < 3 or {v.position for v in votes} != {0, 1}:
        return None
    # At least one pair has to be witnessed in both orders. Seeing an
    # unrelated alternative only in the second position cannot prove this.
    if not any(
        {x.position for x in votes if x.other == other} == {0, 1}
        for other in {v.other for v in votes}
    ):
        return None
    return votes


def _suggestion(target: UUID, name: str, zone: str, votes: list[Decision]) -> PeriodSuggestion:
    token = uuid5(target, repr(("review-period/v1", name, zone, votes)))
    return PeriodSuggestion(
        basis=token, target=target, name=name, period=votes[0].period, count=len(votes)
    )


async def enabled(db: AsyncSession, owner: Owner) -> bool:
    if owner.memory_paused:
        return False
    controls = await declarations.load(db, owner)
    return controls.allows_period_inference


class _DisplayProof(BaseModel):
    """Narrow projection, without chat text or the rest of the agenda."""

    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")
    session: UUID
    stamp: str = Field(min_length=1)
    revision: int = Field(gt=0)
    options: tuple[UUID, UUID]
    starts: tuple[tuple[int | None, ...], tuple[int | None, ...]]

    view: UUID
    page: UUID
    event: UUID
    previous: tuple[datetime, datetime]
    slots: tuple[tuple[datetime, datetime], tuple[datetime, datetime]]

    def matches(self) -> bool:
        left, right = self.starts
        if (
            not left
            or len(left) != len(right)
            or uuid5(self.view, "whole-page/v1") != self.page
            or uuid5(self.page, "rendered/v1") != self.event
        ):
            return False
        # The weekly solver changes exactly one start to its mirror position.
        # Compare wall-clock minutes in the bundle's own verified calendar.
        changed = [(x, y) for x, y in zip(left, right, strict=True) if x != y]
        if len(changed) != 1:
            return False
        a, b = changed[0]
        if a is None or b is None or a < 0 or b < 0 or a // 1440 != b // 1440:
            return False
        original, end = self.previous
        for start, finish in (self.previous, *self.slots):
            if any(t.tzinfo is not None or t.second or t.microsecond for t in (start, finish)):
                return False
            if finish <= start or finish - start != end - original:
                return False
        first, second = self.slots[0][0], self.slots[1][0]
        if (
            first.date() != second.date()
            or first - original != original - second
            or first.hour * 60 + first.minute != a % 1440
            or second.hour * 60 + second.minute != b % 1440
        ):
            return False
        return self.options == tuple(
            option_ref(self.session, self.stamp, self.revision, plan) for plan in self.starts
        )


# Only committed, witnessed selections on the owner's live branch. No text
# or answer is read. A new review must reproduce the selected steps, not
# trust an ordinal detached from the display that authorized the decision.
# The policy was decoded before this statement. Its generation and the
# assignment must still be live in the snapshot that projects the witness.
_ROOT = """
WITH RECURSIVE path(chat_ref,turn_ref) AS (
 SELECT c.chat_ref,c.head_ref FROM dante.chat_conversation c
 JOIN dante.account_application_context a ON a.account_ref=c.account_ref
 WHERE c.account_ref=:account AND NOT c.deleted AND NOT c.archived AND c.head_ref IS NOT NULL
   AND a.self_person_ref=:person AND a.memory_generation=:generation AND a.memory_paused IS NOT TRUE
"""
_ELIGIBLE = """
   AND EXISTS (SELECT FROM dante.chat_turn v WHERE v.chat_ref=c.chat_ref
               AND v.created_at>:since AND v.created_at<=:now AND v.status='completed'
               AND v.presentation_state IS NOT NULL
               AND CAST(v.presentation_state AS jsonb)->>'period_review' IS NOT NULL
                AND (CAST(:subject AS text) IS NULL
                     OR CAST(v.presentation_state AS jsonb)->>'period_review'=:subject))
"""
_ASSIGNED = """
   AND c.chat_ref=:chat
   AND EXISTS (SELECT FROM dante.memory_period_work w
               WHERE w.turn_ref=:turn AND w.chat_ref=c.chat_ref AND w.account_ref=c.account_ref
                 AND w.self_person_ref=:person AND w.generation=:generation AND w.method=1
                 AND w.event_ref=:event AND w.created_at=:created AND w.lease_ref=:token
                 AND w.proof IS NULL AND w.due_at=:until AND w.due_at>clock_timestamp())
"""
_WALK = """
 UNION
 SELECT p.chat_ref,t.parent_ref FROM path p JOIN dante.chat_turn t USING(chat_ref,turn_ref)
 WHERE t.status<>'deleted' AND t.parent_ref IS NOT NULL
"""
_PROJECT = """
)
SELECT t.turn_ref,t.created_at,CAST(t.presentation_state AS jsonb)->>'period_review',
       chosen.i,
       CAST(jsonb_build_object(
           'session',result->'session','stamp',offered->'stamp','revision',display.item->'revision',
           'options',display.item->'ordered_options',
           'view',display.item->'view','page',display.item->'page_ref','event',display.item->'event_ref',
           'previous',chosen.step->'previous',
           'slots',jsonb_build_array(offered#>'{choices,0,bundle,steps,0,slot}',
                                     offered#>'{choices,1,bundle,steps,0,slot}'),
           'starts',jsonb_build_array(offered->'choices'->0->'starts',offered->'choices'->1->'starts')
       ) AS text) AS witness, proof->>'reply_to', result->>'zone',
       CASE WHEN :reuse THEN (
          SELECT w.proof FROM dante.memory_period_work w
          WHERE w.turn_ref=t.turn_ref AND w.chat_ref=t.chat_ref AND w.account_ref=c.account_ref
            AND w.self_person_ref=:person AND w.generation=:generation
            AND w.method=1 AND w.created_at=t.created_at AND w.expires_at>:now
            AND CAST(w.event_ref AS text)=j.proof->>'reply_to'
       ) END AS checked
FROM path JOIN dante.chat_turn t USING(chat_ref,turn_ref)
JOIN dante.chat_turn p ON p.turn_ref=t.parent_ref AND p.chat_ref=t.chat_ref
JOIN dante.chat_conversation c ON c.chat_ref=t.chat_ref
CROSS JOIN LATERAL (SELECT CAST(t.timeline_action AS jsonb) AS result,
    CAST(p.timeline_action AS jsonb) AS offered, CAST(t.presentation_state AS jsonb) AS proof) j
CROSS JOIN LATERAL (
    SELECT jsonb_agg(e)->0 AS item
    FROM jsonb_array_elements(CASE
        WHEN CAST(p.presentation_state AS jsonb)->>'period_witness' IS NOT NULL
        THEN CASE WHEN COALESCE(CAST(p.presentation_state AS jsonb)->'events','[]'::jsonb)='[]'::jsonb
                  THEN jsonb_build_array(CAST(p.presentation_state AS jsonb)->'period_witness')
                  ELSE '[]'::jsonb END
        WHEN jsonb_typeof(CAST(p.presentation_state AS jsonb)->'events')='array'
        THEN CAST(p.presentation_state AS jsonb)->'events' ELSE '[]' END) e
    WHERE e->>'event_ref'=proof->>'reply_to'
    HAVING count(*)=1
) display
CROSS JOIN LATERAL (VALUES (0),(1)) pos(i)
CROSS JOIN LATERAL (SELECT pos.i, offered->'choices'->pos.i->'bundle' AS bundle,
    offered->'choices'->pos.i->'bundle'->'steps'->0 AS step) chosen
CROSS JOIN LATERAL (SELECT offered->'choices'->(1-pos.i)->'bundle' AS bundle,
    offered->'choices'->(1-pos.i)->'bundle'->'steps'->0 AS step) other
WHERE t.status='completed' AND p.status='completed' AND t.model='boundary' AND p.model='boundary'
  AND t.created_at>:since AND t.created_at<=:now
  AND t.source_ref IS NULL AND t.quote_ref IS NULL AND p.source_ref IS NULL AND p.quote_ref IS NULL
  AND proof->>'period_review' IS NOT NULL AND offered->'equivalent'='true'::jsonb
  AND proof->>'memory_boundary' IS NULL
  AND CAST(p.presentation_state AS jsonb)->>'memory_boundary' IS NULL
  AND result->>'state'='applied' AND (CAST(:zone AS text) IS NULL OR result->>'zone'=:zone)
  AND result->>'actor'=:actor AND result->>'owner'=:account_text
  AND result->>'applied_turn'=CAST(t.turn_ref AS text)
  AND chosen.bundle->>'owner'=:account_text AND chosen.bundle->>'actor'=:actor
  AND chosen.bundle->>'session'=result->>'session' AND chosen.bundle->>'zone'=result->>'zone'
  AND result->'steps'=chosen.bundle->'steps'
  AND chosen.step->>'subject'=proof->>'period_review'
  AND other.step->>'subject'=proof->>'period_review'
  AND chosen.step->'change'->>'kind'='move' AND other.step->'change'->>'kind'='move'
  AND offered->>'state'='pending'
  AND CASE WHEN jsonb_typeof(offered->'choices')='array' THEN jsonb_array_length(offered->'choices')=2 ELSE false END
  AND display.item->>'id'=CAST(c.client_ref AS text)
  AND display.item->>'turn'=CAST(p.turn_ref AS text)
  AND display.item->'revision'=chosen.bundle->'revision'
  AND display.item->'revision'=other.bundle->'revision'
  AND chosen.bundle->>'state'='pending' AND other.bundle->>'state'='pending'
  AND other.bundle->>'owner'=:account_text AND other.bundle->>'actor'=:actor
  AND other.bundle->>'session'=result->>'session' AND other.bundle->>'zone'=result->>'zone'
  AND chosen.step->>'schedule'=other.step->>'schedule'
  AND chosen.step->'previous'=other.step->'previous'
  AND CASE WHEN jsonb_typeof(chosen.bundle->'steps')='array'
            AND jsonb_typeof(other.bundle->'steps')='array'
           THEN ((chosen.bundle->'steps') - 0)=((other.bundle->'steps') - 0)
           ELSE false END
  AND NOT EXISTS (SELECT FROM dante.chat_turn u WHERE u.chat_ref=t.chat_ref AND u.parent_ref=t.turn_ref
                  AND u.status='completed' AND CAST(u.timeline_action AS jsonb)->>'state'='restored')
"""

# The conversation can contain choices for several activities. Filter both
# the seed and the projected witness, without clipping any selected history.
_DECISIONS = text(
    _ROOT
    + _ELIGIBLE
    + _WALK
    + _PROJECT
    + " AND (CAST(:subject AS text) IS NULL OR proof->>'period_review'=:subject)"
)
# Keep the requested node itself for validation. A detached target still
# requires a negative membership proof. Timestamps cannot establish ancestry.
_ASSIGNED_DECISION = text(
    _ROOT + _ASSIGNED + _WALK + " AND p.turn_ref<>:turn" + _PROJECT + " AND t.turn_ref=:turn"
)


@dataclass(frozen=True, slots=True, repr=False)
class Witness:
    turn: UUID
    at: datetime
    target: str
    position: int
    display: str
    event: str
    zone: str
    checked: bytes | None

    def fingerprint(self) -> bytes:
        # The whole typed witness, not the ordinal, title or time taken alone.
        body = json.dumps(
            [
                "period-proof/v1",
                str(self.turn),
                self.at.astimezone(UTC).isoformat(),
                self.target,
                self.position,
                self.display,
                self.event,
                self.zone,
            ],
            separators=(",", ":"),
        )
        return sha256(body.encode()).digest()

    def decision(self, *, reuse: bool) -> tuple[UUID, Decision] | None:
        try:
            display = _DisplayProof.model_validate_json(self.display)
            verified = reuse and self.checked is not None and self.checked == self.fingerprint()
            if not verified and not display.matches():
                return None
            activity = UUID(self.target)
            a, b = display.slots[self.position][0], display.slots[1 - self.position][0]
        except ValueError, TypeError:
            return None
        left = band(a.hour * 60 + a.minute)
        right = band(b.hour * 60 + b.minute)
        if left and right and left != right and a.date() == b.date():
            return activity, Decision(self.turn, a.date(), self.at, left, right, self.position)
        return None


def _params(
    owner: Owner,
    now: datetime,
    since: datetime,
    *,
    zone: str | None = None,
    reuse: bool = False,
) -> dict[str, object]:
    return {
        "account": owner.account_ref,
        "account_text": str(owner.account_ref),
        "actor": str(owner.self_person_ref),
        "person": owner.self_person_ref,
        "generation": owner.memory_generation,
        "now": now,
        "since": since,
        "zone": zone,
        "reuse": reuse,
    }


async def witness(
    db: AsyncSession,
    owner: Owner,
    now: datetime,
    *,
    chat: UUID,
    turn: UUID,
    event: UUID,
    created: datetime,
    token: UUID,
    until: datetime,
) -> Witness | None:
    params = _params(owner, now, now - WINDOW)
    params.update(chat=chat, turn=turn, event=event, created=created, token=token, until=until)
    rows = (await db.execute(_ASSIGNED_DECISION, params)).all()
    return Witness(*rows[0]) if len(rows) == 1 else None


async def suggestions(
    db: AsyncSession,
    owner: Owner,
    now: datetime,
    zone: str,
    *,
    reuse: bool = True,
    target: UUID | None = None,
) -> list[PeriodSuggestion]:
    if owner.memory_paused:
        return []
    controls = await declarations.load(db, owner)
    if not controls.allows_period_inference:
        return []
    since = max(now - WINDOW, controls.periods_since or now - WINDOW)
    params = _params(owner, now, since, zone=zone, reuse=reuse)
    params["subject"] = str(target) if target is not None else None
    records = await db.stream(_DECISIONS, params)
    groups: dict[UUID, list[Decision]] = defaultdict(list)
    async for row in records:
        vote = Witness(*row).decision(reuse=reuse)
        if vote:
            groups[vote[0]].append(vote[1])
    # Resolve titles only after the full voting rule, including withdrawals.
    qualified = {
        key: votes for key, choices in groups.items() if (votes := _qualify(choices, now, zone))
    }
    if not qualified:
        return []
    names = await db.execute(
        select(Activity.activity_ref, Activity.title)
        .where(
            Activity.self_person_ref == owner.self_person_ref,
            Activity.retired_at.is_(None),
            Activity.activity_ref.in_(qualified.keys()),
        )
        .order_by(Activity.activity_ref)
    )
    eligible = [_suggestion(key, name, zone, qualified[key]) for key, name in names]
    if not eligible:
        return []
    rules = targets.by_subject(
        await targets.activity_periods(db, owner, {item.target for item in eligible}, now)
    )
    result = []
    for suggestion in eligible:
        rows = rules.get((suggestion.target, None), [])
        if any(field == "period" for _, field in layers(rows, now, now)) or any(
            row.dimension == "period" for row in upcoming(rows, now)
        ):
            continue
        if suggestion.period not in exclusions(rows, now, now):
            result.append(suggestion)
    return result


async def retire_checks(
    db: AsyncSession, account: UUID, *, chat: UUID | None = None, target: UUID | None = None
) -> None:
    # A busy receipt cannot hold up a privacy control. Every consumer also
    # checks membership, owner generation and authority in the live branch.
    await db.execute(
        text("""
        DELETE FROM dante.memory_period_work WHERE turn_ref IN (
            SELECT w.turn_ref FROM dante.memory_period_work w
            WHERE w.account_ref=:owner
              AND (CAST(:chat AS uuid) IS NULL OR w.chat_ref=:chat)
              AND (CAST(:target AS text) IS NULL OR EXISTS (
                  SELECT FROM dante.chat_turn t WHERE w.turn_ref=t.turn_ref
                    AND CAST(t.presentation_state AS jsonb)->>'period_review'=:target
              ))
            FOR UPDATE OF w SKIP LOCKED
        )"""),
        {"owner": account, "chat": chat, "target": str(target) if target else None},
    )


async def clear(db: AsyncSession, owner: Owner, target: UUID | None) -> None:
    await retire_checks(db, owner.account_ref, target=target)
    # Release the review link only. The original conversation, calendar,
    # and other groups remain. Removing this link immediately prevents
    # reuse. The next presentation sweep also drops the detached witness.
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
