"""Week requests belong to the authenticated chat. Temporal owns schedule validity."""

import asyncio
import re
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from hashlib import sha256
from time import monotonic
from typing import Literal, Never
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.change_intent import Change
from dante.modules.intelligence.application.criteria import Alternative, exact, order
from dante.modules.intelligence.application.turn_policy import memory_exclusion
from dante.modules.intelligence.application.week_intent import Request, option_ref, parse
from dante.modules.memory import targets
from dante.modules.memory.owner import current_knowledge, turn_memory_boundary
from dante.modules.memory.rules import BANDS, exclusions, segments
from dante.modules.temporal import application as cal
from dante.modules.temporal import availability, personal_plan
from dante.modules.temporal import week_solver as ws
from dante.modules.temporal.availability_guard import Root, lock_roots, read_root
from dante.modules.temporal.execution_window import recorded_sessions
from dante.modules.temporal.occurrence import OccurrenceApplication
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ActivityPreferenceRow, ChatTurnRow
from dante.platform.observability.phases import Axis
from dante.platform.observability.phases import observe as phase_signal
from dante.platform.time import local_day_utc_bounds, resolve_local_time
from dante.platform.titles import title_key

from . import changes, occurrence_move
from .access import require_interactive
from .change_basis import Bundle, Run, Step, require, unique
from .origin import CommandBasis, Operation, TurnAction
from .preferences import literal
from .timeline_checks import RefusalError, busy, validate_clock, window

CONFIRM = {"confermo piano 1": 0, "confirm plan 1": 0, "confermo piano 2": 1, "confirm plan 2": 1}


def preference(text: str) -> int | None:
    match = re.fullmatch(
        r"(?:(?:preferisco|preferirei|scelgo|direi|i prefer|i choose|keep) )?"
        r"(?:la|il|the) (prim[oa]|second[ao]|first|second)(?: proposta| piano| one| option)?",
        text,
    )
    if not match:
        return None
    return int(match[1].startswith("second"))


class SearchAgain(BaseModel):
    """One pending question about a new search, never a command to commit."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    state: Literal["search_again"] = "search_again"
    proposal: UUID
    revision: int


class OccupiedError(Exception):
    """A protected live occupation now intersects the selected slot."""


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    starts: tuple[int | None, ...]
    bundle: Bundle
    instance: occurrence_move.Offer | None = None


class Proposal(TurnAction):
    model_config = ConfigDict(extra="forbid", frozen=True)
    state: Literal["pending"] = "pending"
    stamp: str
    choices: tuple[Choice, ...]
    original: UUID | None = None
    origin_schedule: UUID | None = None
    equivalent: bool = False
    # Retain the original turn fingerprint for previews issued before comparison evidence.
    compared: bool | None = Field(default=None, strict=True, exclude_if=lambda value: value is None)
    # Optional on older turns. Never accepted by adoption or execution.
    explanation_basis: str | None = Field(
        default=None, pattern=r"^[0-9a-f]{64}$", exclude_if=lambda value: value is None
    )


@dataclass(frozen=True, slots=True)
class DisplayedOption:
    """One position resolved from a server-owned, acknowledged view."""

    turn: UUID
    revision: int
    event: UUID
    zone: str
    position: int
    option: UUID


@dataclass(frozen=True, slots=True)
class CivilClause:
    """Inputs from the authorized source, independent of the compiled Job."""

    position: int
    subject: UUID
    minutes: int | None
    forbidden: tuple[ws.Span, ...]
    preferred: tuple[ws.Span | None, ...]
    fields: tuple[str, ...]
    # Ephemeral linkage for repeated uses, never serialized into the plan.
    bands: tuple[UUID | None, ...] = field(default=(), repr=False)

    def fingerprint(self) -> str:
        # Keep the existing week/v2 wire identity, including list spellings.
        return repr(
            (self.position, self.subject, self.forbidden, list(self.preferred), list(self.fields))
        )


@dataclass(frozen=True)
class Snapshot:
    request: Request
    week: ws.Week
    stamp: str
    release: UUID | None
    root: Root | None = None
    instance: personal_plan.Source | None = None
    floor: int = 0
    inventory: tuple[tuple[UUID, UUID, int, int, int], ...] = ()
    civil: tuple[CivilClause, ...] = ()
    explanation_basis: str | None = field(default=None, repr=False)


def clock(n: int) -> str:
    return f"{n // 60:02d}:{n % 60:02d}"


def _duration_required() -> RefusalError:
    return RefusalError(
        "Non trovo una durata preferita univoca per il periodo richiesto. Indica la durata in minuti.",
        "I cannot verify a single preferred duration for the requested period. Specify the duration in minutes.",
    )


async def _civil_rules(
    run: Run,
    request: Request,
    sources: dict[int, UUID],
    instance: personal_plan.Source | None,
    bounds: list[tuple[datetime, datetime]],
) -> tuple[CivilClause, ...]:
    """Bind each move by identity. A new task can use only an unambiguous active title."""
    owner = await run.db.get(Owner, run.ctx.principal.account_ref, populate_existing=True)
    if owner is None or owner.self_person_ref != run.actor:
        raise personal_plan.ProtectedPlanError
    matches = await targets.planning_subjects(
        run.db,
        owner.account_ref,
        run.actor,
        {
            i: item.title
            for i, item in enumerate(request.items)
            if not item.event and i not in sources
        },
    )
    bound: dict[int, tuple[UUID, bool, bool]] = {}
    groups: dict[tuple[bool, bool], set[UUID]] = {}
    for i, item in enumerate(request.items):
        if item.event:
            continue
        subject, banned = matches.get(i, (sources.get(i), False))
        use_duration = not item.source and not item.minutes
        if use_duration and (subject is None or owner.memory_paused):
            raise _duration_required()
        if subject is None:
            if banned:
                raise RefusalError(
                    "Ci sono più attività con questo titolo. Specifica un\u2019attività univoca.",
                    "Several activities have this title. Specify a unique activity.",
                )
            continue
        use_start = not item.prefer and not owner.memory_paused
        bound[i] = subject, use_duration, use_start
        groups.setdefault((use_duration, use_start), set()).add(subject)

    if bound and not await current_knowledge(run.db, owner, run.now):
        raise personal_plan.ProtectedPlanError
    # A repeated subject can be requested with different open dimensions.
    # Batch only equal permissions. Explicit choices must never inherit fields.
    inputs: dict[tuple[bool, bool], dict[targets.Key, list[ActivityPreferenceRow]]] = {}
    for (duration, start_open), refs in groups.items():
        inputs[duration, start_open] = targets.by_subject(
            await targets.activity_fields(
                run.db,
                owner.account_ref,
                run.actor,
                refs,
                run.now,
                open_duration=duration,
                open_start=start_open,
                planning=True,
            )
        )
    evidence: list[CivilClause] = []
    # Reuse only within this snapshot, after the common authorized read.
    # An occurrence must resolve its own governing series separately.
    shared: dict[tuple[UUID, bool, bool, int | None, ws.Span], CivilClause] = {}
    for i, (subject, use_duration, use_start) in bound.items():
        item = request.items[i]
        key = subject, use_duration, use_start, item.due, item.only
        if not item.single_instance and key in shared:
            evidence.append(replace(shared[key], position=i))
            continue
        rules = inputs[use_duration, use_start].get((subject, None), [])
        minutes: int | None = None
        if use_duration:
            # One job has one duration. A horizon with different applicable
            # values cannot be resolved by sampling just its first morning.
            durations: set[int | None] = set()
            lo = max(request.window[0], item.only[0])
            hi = min(request.window[1], item.only[1])
            for d in range(request.days if item.due is None else item.due + 1):
                start, _ = bounds[d]
                left = max(run.now, start + timedelta(minutes=lo))
                right = start + timedelta(minutes=hi)
                if left < right:
                    durations.update(
                        r.values[0] for _, _, r in segments(rules, left, right, run.now)
                    )
            if len(durations) != 1 or not (minutes := durations.pop()) or minutes >= ws.DAY:
                raise _duration_required()
        series_rules = []
        if item.single_instance and not item.prefer and not owner.memory_paused:
            if not instance or not instance.occurrence or sources.get(i) != instance.activity:
                raise personal_plan.ProtectedPlanError
            # Only a materialized routine has an Activity instance. Resolve its
            # actual parent instead of treating a title as a series identity.
            native = await OccurrenceApplication(run.factory).get(
                self_person_ref=run.actor, occurrence_ref=instance.occurrence
            )
            if native.governing_recurrence_state_ref and not native.skipped:
                series_rules = await targets.proposal_fields(
                    run.db,
                    owner,
                    "routine",
                    native.source_native_ref,
                    native.governing_recurrence_state_ref,
                    run.now,
                    open_duration=False,
                    open_start=True,
                )
        if not rules and not series_rules:
            continue
        forbidden = tuple(sorted(BANDS[key] for key in exclusions(rules, run.now, run.now)))
        preferred: list[ws.Span | None] = []
        bands: list[UUID | None] = []
        if use_start:
            periods = [r for r in rules if r.dimension == "period"]
            for start, end in bounds:
                left = max(run.now, start)
                windows = segments(periods, left, end, run.now)
                # A decision (including a mask) on the instance wins. A
                # change within a day cannot be reduced to a day-wide score.
                if series_rules and len(windows) == 1 and windows[0][2].period is None:
                    windows = segments(series_rules, left, end, run.now)
                period = windows[0][2].period if len(windows) == 1 else None
                bands.append(period.field_ref if period and period.period else None)
                preferred.append(
                    next(
                        (span for key, span in BANDS.items() if period and period.period == key),
                        None,
                    )
                )
        if forbidden or any(preferred) or use_duration:
            evidence.append(
                CivilClause(
                    i,
                    subject,
                    minutes,
                    forbidden,
                    tuple(preferred),
                    tuple(
                        sorted(
                            str(r.field_ref)
                            for r in (*rules, *series_rules)
                            if use_duration or r.dimension != "minutes"
                        )
                    ),
                    tuple(bands),
                )
            )
            if not item.single_instance:
                shared[key] = evidence[-1]
    return tuple(evidence)


async def snapshot(run: Run, request: Request) -> Snapshot:
    zone = ZoneInfo(run.zone)
    now = run.now.astimezone(zone)
    days = []
    bounds = []
    root = await read_root(run.db, run.actor)
    evidence = []
    release = None
    origin = None
    sources: dict[int, UUID] = {}
    inventory: list[tuple[UUID, UUID, int, int, int]] = []
    instance = None
    duration = 0
    for d in range(request.days):
        day = request.first + timedelta(days=d)
        left, right = local_day_utc_bounds(day, run.zone)
        bounds.append((left, right))
        if right - left != timedelta(days=1):
            raise RefusalError(
                "La finestra include un cambio d'ora. Scegli un intervallo senza cambio d'ora.",
                "Choose a range without a clock change.",
            )
        if day == now.date() and any(
            s.ended_at is None for _, s in await recorded_sessions(run.db, run.ctx, left, right)
        ):
            raise RefusalError(
                "Una sessione è ancora in corso. Non posso stabilire la disponibilità di oggi.",
                "An active session makes today's availability uncertain.",
            )
        rows = await window(run.db, run.ctx, day)
        evidence.append(sorted(repr(x) for x in rows))
        skip = None
        for index, item in enumerate(request.items):
            if item.source != day:
                continue
            row = unique(
                [
                    x
                    for x in rows
                    if hasattr(x, "activity_ref") and title_key(x.title) == title_key(item.title)
                ]
            )
            if not isinstance(
                row, (cal.TimelineNamedZoneLocalActivityItem, cal.TimelineFloatingLocalActivityItem)
            ):
                raise personal_plan.ProtectedPlanError
            require(
                getattr(row, "zone_id", run.zone) == run.zone
                and not getattr(row, "end_zone_id", None)
            )
            if item.single_instance:
                require(item.if_needed and row.title == item.title)
                source = instance = await personal_plan.inspect_materialized_source(
                    run.db, run.ctx, row.activity_ref, row.title
                )
            else:
                source = await personal_plan.inspect_source(
                    run.db, run.ctx, row.activity_ref, row.title
                )
            require(
                source.schedule == row.schedule_ref
                and source.state == row.placement_material_state_ref
                and source.start.date() == day
            )
            validate_clock(source.start, source.end, run.zone, run.now)
            sources[index] = row.activity_ref
            skip = release = source.schedule
            origin = d * ws.DAY + source.start.hour * 60 + source.start.minute
            duration = int((source.end - source.start).total_seconds() // 60)
            evidence.append([source.revision])
        intervals = []
        for entry in rows:
            (span,) = busy([entry], day, run.zone, None)
            if isinstance(entry, cal.TimelineExpectedOccurrenceItem):
                raise personal_plan.ProtectedPlanError
            inventory.append((entry.schedule_ref, entry.placement_material_state_ref, d, *span))
            if entry.schedule_ref != skip:
                intervals.append(span)
        occupied = tuple(sorted(intervals))
        if sum(b - a for a, b in ws.union(occupied)) > request.limit:
            raise RefusalError(
                f"Il {day} supera già il limite giornaliero. Verifica gli impegni esistenti.",
                f"Existing commitments already exceed the daily limit on {day}.",
            )
        days.append(ws.Day(request.window, occupied))
    jobs = [
        ws.Job(
            duration if item.source else item.minutes,
            priority=item.optional,
            prefer=item.prefer,
            only=item.only,
            original=origin if item.source else None,
            after=item.after,
            focused=item.focused,
            recovery=title_key(item.title) if item.recovery else "",
            allowed=(
                ((item.source - request.first).days,)
                if item.single_instance and item.source
                else tuple(range(item.due + 1))
                if item.due is not None
                else None
            ),
        )
        for item in request.items
    ]
    civil = await _civil_rules(run, request, sources, instance, bounds)
    if civil:
        evidence.append([rule.fingerprint() for rule in civil])
    for rule in civil:
        job = jobs[rule.position]
        jobs[rule.position] = replace(
            job,
            minutes=rule.minutes or job.minutes,
            forbidden=rule.forbidden,
            preferred_starts=rule.preferred,
        )
    week = ws.Week(
        tuple(days),
        tuple(jobs),
        gap=request.gap,
        rest=request.rest,
        limit=request.limit,
        focus_limit=request.focus,
        free_days=request.free,
    )
    ws.validate(week)
    require(root == await read_root(run.db, run.actor))
    stamp = sha256(repr(("week/v2", root, request, week, evidence)).encode()).hexdigest()
    floor = 0
    if request.first == now.date():
        floor = now.hour * 60 + now.minute + 1
        lo, hi = request.window
        if floor >= hi:
            raise RefusalError(
                "La fascia di oggi è già terminata. Scegli un nuovo inizio.",
                "Today's window is over. Choose a new start.",
            )
        if floor > lo:
            week = replace(week, days=(replace(days[0], window=(floor, hi)), *days[1:]))
    if request.protected_move is not None:
        # Include the target AND the effective window (including today's cut).
        conditional = ("week/conditional-v1", request.protected_move, stamp, week, release)
        basis = ("week/instance-v1", conditional, instance) if instance else conditional
        stamp = sha256(repr(basis).encode()).hexdigest()
    placements = tuple(sorted(inventory))
    explanation_basis = None
    if civil and request.protected_move is None:
        # A profile edit advances the shared availability root, even for
        # fields the request explicitly supplied. Bind the read-only review
        # to the observed inputs, across the complete window and all jobs.
        # Both issuance and review still require a stable *current* root.
        material = (
            "week/explanation-v1",
            root.person,
            root.membership,
            root.epoch,
            request,
            week,
            release,
            placements,
            evidence,
            tuple(c.bands for c in civil),
        )
        explanation_basis = sha256(repr(material).encode()).hexdigest()
    snap = Snapshot(
        request, week, stamp, release, root, instance, floor, placements, civil, explanation_basis
    )
    require(_clauses(snap))
    return snap


def _clauses(snap: Snapshot) -> bool:
    """Compare solver inputs to the original typed request, before interpreting a result.

    Work identities are positional within the immutable proposal. Only the
    first day's elapsed prefix may narrow the user's global window.
    """
    request, week = snap.request, snap.week
    if (
        week.requires_simulation
        or len(week.jobs) != len(request.items)
        or len(week.days) != request.days
        or (week.gap, week.limit, week.rest, week.focus_limit, week.free_days)
        != (request.gap, request.limit, request.rest, request.focus, request.free)
    ):
        return False
    occupied: list[list[ws.Span]] = [[] for _ in week.days]
    original: tuple[int, int] | None = None
    for schedule, _, offset, left, right in snap.inventory:
        if not 0 <= offset < request.days:
            return False
        if schedule != snap.release:
            occupied[offset].append((left, right))
        elif original is not None:
            return False
        else:
            original = offset * ws.DAY + left, right - left
    if (original is None) != (snap.release is None) or sum(
        item.source is not None for item in request.items
    ) != int(original is not None):
        return False
    for d, day in enumerate(week.days):
        if tuple(sorted(occupied[d])) != day.occupied:
            return False
        lo, hi = request.window
        if d == 0:
            lo = max(lo, snap.floor)
        if day.window != (lo, hi) or day.focus_used:
            return False
    civil = {rule.position: rule for rule in snap.civil}
    if len(civil) != len(snap.civil) or any(
        type(i) is not int or not 0 <= i < len(week.jobs) for i in civil
    ):
        return False
    for i, (item, job) in enumerate(zip(request.items, week.jobs, strict=True)):
        rule = civil.get(i)
        if (
            (
                rule is not None
                and (
                    item.event
                    or not rule.fields
                    or (
                        item.single_instance
                        and (snap.instance is None or rule.subject != snap.instance.activity)
                    )
                )
            )
            or job.forbidden != (rule.forbidden if rule else ())
            or job.preferred_starts != (rule.preferred if rule else ())
            or (rule.minutes if rule else None)
            != (job.minutes if not item.minutes and not item.source else None)
        ):
            return False
        if (
            item.optional != job.priority
            or item.only != job.only
            or item.prefer != job.prefer
            or item.after != job.after
            or item.focused != job.focused
            or job.recovery != (title_key(item.title) if item.recovery else "")
            or (item.minutes and job.minutes != item.minutes)
            or (item.source is None) != (job.original is None)
        ):
            return False
        if item.source is not None and (
            job.original is None
            or original != (job.original, job.minutes)
            or request.first + timedelta(days=job.original // ws.DAY) != item.source
        ):
            return False
        if item.single_instance:
            if job.original is None or job.allowed != (job.original // ws.DAY,):
                return False
        elif item.due is not None:
            if job.allowed != tuple(range(item.due + 1)):
                return False
        elif job.allowed is not None:
            return False
    return True


async def protect_space(run: Run, snap: Snapshot) -> availability.Basis:
    """Match every schedule and placement revision, even on unselected days."""
    proof = await availability.personal_period(
        run.db, run.ctx, snap.request.first, snap.request.days
    )
    if proof is None or proof.roots != (snap.root,):
        raise personal_plan.ProtectedPlanError
    minute = timedelta(minutes=1)
    start, stop = proof.request.span.start, proof.request.span.end
    require(stop - start == timedelta(days=snap.request.days))
    seen: set[UUID] = set()
    actual: list[tuple[UUID, UUID, int, int, int]] = []
    for block in proof.occupied:
        require(block.schedule not in seen)
        seen.add(block.schedule)
        left = max(block.interval.start, start) - start
        right = min(block.interval.end, stop) - start
        if snap.request.protected_move is not None:
            require(not left % minute and not right % minute)
        first = left // minute
        last = -(-right // minute)
        if block.schedule == snap.release:
            index, job = unique(
                [(i, j) for i, j in enumerate(snap.week.jobs) if j.original is not None]
            )
            require(
                all(rule.subject == block.subject for rule in snap.civil if rule.position == index)
            )
            require(
                first == job.original
                and last - first == job.minutes
                and block.interval.start == start + first * minute
                and block.interval.end == start + last * minute
                and block.origin == block.destination == run.zone
            )
            if snap.instance:
                require(
                    block.occurrence == snap.instance.occurrence
                    and block.state == snap.instance.state
                    and block.subject == snap.instance.activity
                )
            else:
                require(block.occurrence is None)
        actual.extend(
            (
                block.schedule,
                block.state,
                day,
                max(0, first - day * ws.DAY),
                min(ws.DAY, last - day * ws.DAY),
            )
            for day in range(first // ws.DAY, (last - 1) // ws.DAY + 1)
        )
    require(
        (snap.release is None or snap.release in seen) and tuple(sorted(actual)) == snap.inventory
    )
    return proof


async def _verify_effects(
    run: Run,
    snap: Snapshot,
    before: availability.Basis,
    bundle: Bundle,
    turn: UUID,
    *,
    reviewed: Bundle,
    moved: Step | None = None,
) -> None:
    """Inside the Home savepoint, require the exact delta on the full horizon."""
    require(
        bundle.state == "applied"
        and bundle.steps == reviewed.steps
        and bundle.revision == reviewed.revision + 1
        and bundle.owner == reviewed.owner
        and bundle.actor == reviewed.actor
        and bundle.session == reviewed.session
        and bundle.zone == reviewed.zone
        and changes.complete_effects(bundle, turn)
    )
    after = await availability.personal_period(
        run.db, run.ctx, snap.request.first, snap.request.days
    )
    if after is None:
        raise personal_plan.ProtectedPlanError
    require(
        after.request == before.request
        and after.access_revision == before.access_revision
        and after.roots[0].epoch == before.roots[0].epoch
    )
    old = {b.schedule: b for b in before.occupied}
    current = {b.schedule: b for b in after.occupied}
    require(len(current) == len(after.occupied) and old.keys() <= current.keys())
    subjects = [
        (step, effect.subject) for step, effect in zip(bundle.steps, bundle.effects, strict=True)
    ]
    if moved:
        if not moved.subject:
            raise personal_plan.ProtectedPlanError
        subjects.insert(0, (moved, moved.subject))
    additions = {b.subject: b for key, b in current.items() if key not in old}
    require(len(additions) == len(current) - len(old))
    for step, subject in subjects:
        if step.slot is None:
            raise personal_plan.ProtectedPlanError
        left, right = step.slot
        expected = availability.Window(
            resolve_local_time(left, run.zone), resolve_local_time(right, run.zone)
        )
        if step.change.kind == "move":
            if step.schedule is None or step.schedule != snap.release or step.schedule not in old:
                raise personal_plan.ProtectedPlanError
            prior = old.pop(step.schedule)
            block = current[step.schedule]
            require(
                prior.subject == subject
                and prior.occurrence == block.occurrence
                and prior.state != block.state
            )
        else:
            require(step.change.kind == "create" and subject in additions)
            block = additions.pop(subject)
            require(block.occurrence is None)
        require(
            block.subject == subject
            and block.interval == expected
            and block.origin == block.destination == run.zone
        )
    require(not additions and all(current[key] == value for key, value in old.items()))
    run.check_transaction()


def commands(snap: Snapshot, option: ws.Option) -> tuple[Change, ...]:
    # The current Home receipt cannot bind site, capacity or preparation revisions.
    require(_clauses(snap))
    result: list[Change] = []
    for item, job, start in zip(snap.request.items, snap.week.jobs, option.starts, strict=True):
        if start is None or start == job.original:
            continue
        d, minute = divmod(start, ws.DAY)
        day = snap.request.first + timedelta(days=d)
        if item.source:
            result.insert(
                0, Change(kind="move", title=item.title, day=item.source, target=day, minute=minute)
            )
        else:
            result.append(
                Change(
                    kind="create",
                    title=item.title,
                    event=item.event,
                    day=day,
                    minute=minute,
                    minutes=job.minutes,
                )
            )
    return tuple(result)


def describe(run: Run, snap: Snapshot, option: ws.Option, index: int) -> str:
    say = run.say
    first = snap.request.first
    whole = sum(
        n == day.window[1] - day.window[0]
        for n, day in zip(option.free, snap.week.days, strict=True)
    )
    lines = [say(f"**Piano {index}**", f"**Plan {index}**")]
    for item, job, start in zip(snap.request.items, snap.week.jobs, option.starts, strict=True):
        title = literal(item.title)
        if start is None:
            lines.append(say(f"- Facoltativo escluso · {title}", f"- Optional omitted · {title}"))
            continue
        d, minute = divmod(start, ws.DAY)
        verb = (
            say("Crea evento", "Create event")
            if item.event
            else say("Crea attività", "Create activity")
        )
        if job.original is not None:
            previous = job.original % ws.DAY
            verb = (
                say("Invariata", "Unchanged")
                if start == job.original
                else say("Sposta da ", "Move from ") + f"{item.source} {clock(previous)}"
            )
            if item.single_instance and start != job.original:
                verb = (
                    say("Sposta solo da ", "Move only from ")
                    + f"{item.source} {clock(previous)}-{clock(previous + job.minutes)}"
                )
        lines.append(
            f"- {first + timedelta(days=d)} · {clock(minute)}-{clock(minute + job.minutes)} · {verb} {title}"
        )
    peak = max(option.loads)
    rest = min(option.free)
    lines.append(
        say(
            f"Picco giornaliero {peak} min · fasce interamente libere {whole} · almeno {rest} min liberi consecutivi per fascia · spostamenti {option.moves} ({option.shift} min) · preferenze orarie non soddisfatte {option.missed}.",
            f"Daily peak {peak} min · whole windows free {whole} · at least {rest} consecutive free minutes per window · moves {option.moves} ({option.shift} min) · missed time preferences {option.missed}.",
        )
    )
    return "\n".join(lines)


def equivalent_pair(snap: Snapshot, first: ws.Option) -> tuple[ws.Option, ...]:
    """The only other destination with equal displacement is the mirror slot."""
    if snap.request.protected_move is not None or snap.request.simulate or first.moves != 1:
        return (first,)
    for i, job in enumerate(snap.week.jobs):
        start = first.starts[i]
        if job.original is None or start is None or job.original == start:
            continue
        alternate = 2 * job.original - start
        if alternate // ws.DAY != start // ws.DAY:
            break
        bounds = (start % ws.DAY, alternate % ws.DAY)
        if min(bounds) < 360 or bounds[0] // 360 == bounds[1] // 360:
            break
        starts = (*first.starts[:i], alternate, *first.starts[i + 1 :])
        try:
            second = ws.audit(snap.week, starts)
        except ValueError:
            break
        # Compare every metric, including the longest remaining free block.
        if replace(second, starts=first.starts) == first:
            # Stable, independent of the chosen time and of any past preference.
            return tuple(
                sorted(
                    (first, second),
                    key=lambda o: sha256(repr((snap.request.first, o.starts)).encode()).digest(),
                )
            )
        break
    return (first,)


def verified_options(
    snap: Snapshot, options: tuple[ws.Option, ...], session: UUID, revision: int
) -> tuple[ws.Option, ...]:
    """Bind the owner order to this preview and verify its stated consequences.

    Current solver variants trade off different costs. No equivalence or
    display acknowledgement is inferred from a solver index or a confirmation.
    """
    if snap.week.requires_simulation or not options or len(options) > 2 or revision < 1:
        raise ValueError("invalid preview")
    if not _clauses(snap):
        raise ValueError("unverified planning clause")
    checked = tuple(ws.audit(snap.week, option.starts) for option in options)
    if checked != options:
        raise ValueError("inconsistent plan")
    return _rank(snap.week, snap.stamp, checked, session, revision)


def _costs(week: ws.Week, option: ws.Option) -> tuple[int, ...]:
    empty = sum(
        free == day.window[1] - day.window[0]
        for free, day in zip(option.free, week.days, strict=True)
    )
    return option.moves, option.shift, option.missed, max(option.loads), -empty


def _rank(
    week: ws.Week, stamp: str, options: tuple[ws.Option, ...], session: UUID, revision: int
) -> tuple[ws.Option, ...]:
    by_ref = {}
    candidates = []
    for position, checked in enumerate(options):
        if checked.covered != options[0].covered:
            raise ValueError("inconsistent plan")
        key = option_ref(session, stamp, revision, checked.starts)
        by_ref[key] = checked
        costs = tuple(exact(n) for n in _costs(week, checked))
        candidates.append(Alternative(key, None, costs, position))
    menu = order(tuple(candidates))
    return tuple(by_ref[item.ref] for item in menu.verified)


async def instance_step(
    run: Run,
    snap: Snapshot,
    change: Change,
    conversation: UUID,
    proposal: UUID,
    revision: int,
) -> tuple[occurrence_move.Offer, Step]:
    source = snap.instance
    if not source or change.minute is None or change.target != source.start.date():
        raise personal_plan.ProtectedPlanError
    start = datetime.combine(source.start.date(), time.min) + timedelta(minutes=change.minute)
    plan = await occurrence_move.preview(
        run.db,
        run.ctx,
        title=change.title,
        start=start,
        now=run.now,
        conversation=conversation,
        proposal=proposal,
        revision=revision,
        notify=False,
    )
    require(plan.source == source and plan.end - start == source.end - source.start)
    step = run.check(
        change,
        source.activity,
        (snap.stamp, plan.proof),
        f"{literal(plan.title)} · {plan.start.date()} · {plan.start:%H:%M}-{plan.end:%H:%M}",
        (start, plan.end),
        source.schedule,
        (source.start, source.end),
    )
    return plan, step


async def permits_learning(db: AsyncSession, parent: ChatTurnRow, proposal: Proposal) -> bool:
    source = await db.get(ChatTurnRow, proposal.original) if proposal.original else parent
    return bool(
        source
        and source.chat_ref == parent.chat_ref
        and source.status == "completed"
        and source.question
        and memory_exclusion(source.question) is None
        and not await db.scalar(
            select(ChatTurnRow.turn_ref)
            .where(
                ChatTurnRow.chat_ref == parent.chat_ref,
                ChatTurnRow.turn_ref.in_({parent.turn_ref, source.turn_ref}),
                turn_memory_boundary().is_not(None),
            )
            .limit(1)
        )
    )


async def original_request(run: Run, parent: ChatTurnRow, proposal: Proposal) -> tuple[UUID, str]:
    """Never reinterpret yesterday's 'tomorrow' relative to a later reply."""
    source = parent
    if proposal.original:
        original = await run.db.get(ChatTurnRow, proposal.original, populate_existing=True)
        if (
            not original
            or original.chat_ref != parent.chat_ref
            or original.status != "completed"
            or not original.timeline_action
        ):
            raise personal_plan.ProtectedPlanError
        source = original
    if not source.timeline_action or not source.question:
        raise personal_plan.ProtectedPlanError
    first = Proposal.model_validate_json(source.timeline_action)
    require(first.matches(source) and first.original is None and bool(first.choices))
    verify_owner(run, first.choices[0].bundle)
    zone = ZoneInfo(run.zone)
    residual = memory_exclusion(source.question)
    question = source.question if residual is None else residual
    then = parse(question, source.created_at.astimezone(zone).date())
    now = parse(question, run.now.astimezone(zone).date())
    require(then == now and not now.simulate)
    return source.turn_ref, question


def verify_owner(run: Run, bundle: Bundle) -> None:
    require(
        bundle.owner == run.ctx.principal.account_ref
        and bundle.actor == run.actor
        and bundle.session == run.ctx.principal.auth_session_ref
        and bundle.zone == run.zone
        and bundle.state == "pending"
    )


async def _reject_changed(run: Run, choice: Choice, root: Root | None) -> Never:
    phase_signal(Axis.REVISION, "stale")
    # A revision change alone cannot establish unavailability. Check the
    # actual selected intervals, excluding only the reviewed release.
    first = choice.bundle.steps[0] if choice.bundle.steps else None
    release = first.schedule if first and first.change.kind == "move" else None
    days: dict[date, availability.Basis | None] = {}
    for step in choice.bundle.steps:
        if not step.slot:
            continue
        start, end = step.slot
        day = start.date()
        if day not in days:
            days[day] = await availability.personal_day(run.db, run.ctx, day)
        proof = days[day]
        if root is None or proof is None or proof.roots != (root,):
            continue
        left = resolve_local_time(start, run.zone)
        right = resolve_local_time(end, run.zone)
        if any(
            block.schedule != release and left < block.interval.end and right > block.interval.start
            for block in proof.occupied
        ):
            require(await read_root(run.db, run.actor) == root)
            raise OccupiedError
    raise RefusalError(
        "Il calendario è cambiato. Chiedi una nuova anteprima.",
        "The calendar changed. Request a fresh preview.",
    )


def unverified_order(run: Run) -> str:
    return run.say(
        "Non posso verificare quale proposta intendi. Ricontrollo le opzioni.",
        "I can\u2019t verify which option you mean. I\u2019ll check the options again.",
    )


async def preview(
    run: Run,
    text: str,
    revision: int,
    *,
    conversation: UUID,
    turn: UUID,
    original: UUID | None = None,
    reviewing: tuple[Proposal, int] | None = None,
) -> tuple[str, Proposal | None]:
    try:
        req = parse(text, run.now.astimezone(ZoneInfo(run.zone)).date())
    except ValueError:
        return run.say(
            "Indica giorno iniziale, fascia e durate. Esempio: «Organizza da domani per 5 giorni dalle 9 alle 12: Inglese 45 minuti, Palestra 60 minuti». Nessuna modifica.",
            "Specify a start day, window and durations. Example: “Plan from tomorrow for 5 days from 9 to 12: English 45 minutes, Gym 60 minutes”. No changes.",
        ), None
    deadline = monotonic() + 8
    snap = await snapshot(run, req)
    if original is not None:
        source = await run.db.get(ChatTurnRow, original)
        if not source or source.chat_ref != conversation or not source.timeline_action:
            raise personal_plan.ProtectedPlanError
        original_plan = Proposal.model_validate_json(source.timeline_action)
        # Re-resolving a title must never substitute a different activity.
        require(original_plan.matches(source) and original_plan.origin_schedule == snap.release)
    if reviewing:
        previous, index = reviewing
        if previous.stamp != snap.stamp:
            await _reject_changed(run, previous.choices[index], snap.root)

    # Bound both comparisons together, including time queued for a worker.
    def calculate() -> ws.Result:
        remaining = deadline - monotonic()
        if remaining <= 0:
            return ws.Result("timeout")
        if req.protected_move is not None:
            return ws.solve_if_needed(snap.week, req.protected_move, seconds=min(1.5, remaining))
        return ws.solve(snap.week, seconds=min(1.5, remaining))

    phase_signal(
        Axis.DECISION, "review" if reviewing else "simulation" if req.simulate else "preview"
    )
    result = await asyncio.to_thread(calculate)
    phase_signal(Axis.SOLVER, result.status)
    phase_signal(
        Axis.COMPARISON,
        "conditional"
        if req.protected_move is not None
        else "compared"
        if result.compared
        else "not_compared",
    )
    # A writer may have committed while search ran without a lock.
    # Discard even a negative answer if the optimistic basis has changed.
    current_revision = await read_root(run.db, run.actor) == snap.root
    phase_signal(Axis.REVISION, "current" if current_revision else "stale")
    require(current_revision)
    preview_calendar = None
    if result.status in {"optimal", "impossible"}:
        require(_clauses(snap))
        preview_calendar = await protect_space(run, snap)
        if monotonic() >= deadline:
            return run.say(
                "Tempo di verifica esaurito. Nessuna modifica.",
                "Verification timed out. No changes.",
            ), None
    if result.status == "impossible":
        needed = sum(j.minutes for j in snap.week.jobs if j.priority is None)
        available = sum(
            day.window[1]
            - day.window[0]
            - sum(
                max(0, min(day.window[1], b) - max(day.window[0], a))
                for a, b in ws.union(day.occupied)
            )
            for day in snap.week.days
        )
        return run.say(
            f"Nessun piano compatibile con questi vincoli. Durate obbligatorie {needed} min, tempo disponibile nelle fasce prima delle pause {available} min. Prova a cambiare la fascia o la durata. Nessuna modifica.",
            f"No feasible plan within these constraints. Required duration {needed} min, available time before breaks {available} min. Try another window or duration. No changes.",
        ), None
    if result.status != "optimal":
        return run.say(
            "Calcolo interrotto. Non so se esista un piano. Nessuna modifica.",
            "Search incomplete. Feasibility unknown. No changes.",
        ), None
    parts = [
        run.say("Simulazione", "Simulation") if req.simulate else run.say("Anteprima", "Preview")
    ]
    parts[0] += (
        f" · {req.first} → {req.first + timedelta(days=req.days - 1)} · {clock(req.window[0])}-{clock(req.window[1])} · {run.zone}"
    )
    choices = []
    prompts = []
    options = result.options
    equivalent = False
    # Recompute the same eligible set even if a different device cannot
    # attest the earlier order. A missing display isn't a narrower request.
    if len(options) == 1 and result.compared:
        options = equivalent_pair(snap, options[0])
        equivalent = len(options) == 2
        if equivalent:
            phase_signal(Axis.COMPARISON, "equivalent")
    options = verified_options(snap, options, run.ctx.principal.auth_session_ref, revision)
    if reviewing:
        previous, index = reviewing
        # Do not silently substitute a fresh solver order for an earlier list.
        same_order = tuple(o.starts for o in options) == tuple(c.starts for c in previous.choices)
        parts.insert(
            0,
            run.say(
                f"Hai indicato il piano {index + 1}. Non ho modificato l\u2019agenda.",
                f"You indicated plan {index + 1}. I haven\u2019t changed your calendar.",
            )
            if same_order
            else unverified_order(run),
        )
    for n, opt in enumerate(options, 1):
        steps = commands(snap, opt)
        parts.append(describe(run, snap, opt, n))
        release = snap.release if steps and steps[0].kind == "move" else None
        instance = None
        reviewed = None
        remaining = steps
        if release is not None and snap.instance is not None:
            instance, reviewed = await instance_step(
                run, snap, steps[0], conversation, turn, revision
            )
            remaining = steps[1:]
        bundle = await changes.preview(
            replace(run, releasing=release),
            remaining,
            revision,
            reviewed_move=reviewed,
            preview_calendar=preview_calendar,
        )
        choices.append(Choice(starts=opt.starts, bundle=bundle, instance=instance))
        if steps and not req.simulate:
            prompts.append(run.say(f"«Confermo piano {n}»", f"“Confirm plan {n}”"))
    current_revision = await read_root(run.db, run.actor) == snap.root
    phase_signal(Axis.REVISION, "current" if current_revision else "stale")
    require(current_revision)
    if monotonic() >= deadline:
        return run.say(
            "Tempo di verifica esaurito. Nessuna modifica.", "Verification timed out. No changes."
        ), None
    if len(options) == 2:
        first, other = options
        if max(first.loads) != max(other.loads):
            lower = 1 if max(first.loads) < max(other.loads) else 2
            diff = abs(max(first.loads) - max(other.loads))
            parts.append(
                run.say(
                    f"Il piano {lower} riduce di {diff} min il carico della giornata più piena rispetto all'altro.",
                    f"Plan {lower} reduces peak daily load by {diff} min compared with the other plan.",
                )
            )
        elif first.missed != other.missed:
            parts.append(
                run.say(
                    "Il primo piano tutela gli orari già fissati. Il secondo soddisfa più preferenze orarie.",
                    "The first plan protects existing times. The second meets more time preferences.",
                )
            )
    if not result.compared:
        parts.append(
            run.say("Confronto delle alternative incompleto.", "Alternative comparison incomplete.")
        )
    if req.focus != 10:
        parts.append(
            run.say(
                "Il limite di concentrazione considera solo i blocchi indicati nella richiesta.",
                "The focus limit covers only blocks explicitly marked in your request.",
            )
        )
    if not prompts:
        parts.append(run.say("Nessuna modifica.", "No changes."))
        return "\n\n".join(parts), None
    parts.append(
        run.say(
            "Scrivi "
            + " oppure ".join(prompts)
            + " per applicare tutto il piano scelto. «No» scarta la proposta.",
            "Reply "
            + " or ".join(prompts)
            + " to apply the entire selected plan. “No” discards the proposal.",
        )
    )
    return "\n\n".join(parts), Proposal(
        stamp=snap.stamp,
        choices=tuple(choices),
        original=original,
        origin_schedule=snap.release,
        equivalent=equivalent,
        compared=result.compared,
        explanation_basis=snap.explanation_basis,
    )


def review_choices(snap: Snapshot, proposal: Proposal, revision: int) -> tuple[ws.Option, ...]:
    """Action path: the complete root-bound stamp must still match."""
    require(proposal.stamp == snap.stamp)
    return _audit_menu(snap, proposal, revision)


def _audit_menu(snap: Snapshot, proposal: Proposal, revision: int) -> tuple[ws.Option, ...]:
    """Reconstruct the acknowledged menu without searching for substitutes."""
    choices = proposal.choices
    require(1 <= len(choices) <= 2 and revision >= 1 and _clauses(snap))
    first = choices[0].bundle
    reviewed = []
    for choice in choices:
        bundle = choice.bundle
        require(
            bundle.state == "pending"
            and bundle.revision == revision
            and (bundle.owner, bundle.actor, bundle.session, bundle.zone)
            == (first.owner, first.actor, first.session, first.zone)
        )
        try:
            option = ws.audit(snap.week, choice.starts)
        except ValueError as exc:
            raise personal_plan.ProtectedPlanError from exc
        expected = commands(snap, option)
        require(len(expected) == len(bundle.steps))
        for command, step in zip(expected, bundle.steps, strict=True):
            require(
                title_key(command.title) == title_key(step.change.title)
                and command.model_copy(update={"title": step.change.title}) == step.change
            )
        reviewed.append(option)
    options = tuple(reviewed)
    try:
        require(_rank(snap.week, proposal.stamp, options, first.session, revision) == options)
    except ValueError as exc:
        raise personal_plan.ProtectedPlanError from exc
    return options


@dataclass(frozen=True, slots=True, repr=False)
class PersonalUse:
    """Job positions in a single shown option. No subject, title or rule identifiers."""

    duration: tuple[int, ...]
    band: tuple[int, ...]


def personal_use(
    snap: Snapshot, options: tuple[ws.Option, ...], *, compared: bool | None
) -> tuple[PersonalUse, ...]:
    """Explain only audited options. Neither presentation order nor a tie proves causality."""
    uses = tuple(
        PersonalUse(
            tuple(
                c.position
                for c in snap.civil
                if c.minutes and option.starts[c.position] is not None
            ),
            (),
        )
        for option in options
    )
    if compared is not True or len(options) != 2 or not snap.civil:
        return uses
    primary, alternative = options
    # Compare the same work, including omissions. Never credit a preference
    # for dropping a task or changing the number of moves.
    if any(
        (a is None) != (b is None) for a, b in zip(primary.starts, alternative.starts, strict=True)
    ):
        return uses
    left, right = _costs(snap.week, primary), _costs(snap.week, alternative)
    if left[:2] != right[:2] or primary.missed >= alternative.missed:
        return uses
    # Neutralize all uses of the same version together, including repeated
    # subjects. Opposing contributions cancel. Do not equate equal clock
    # bands with the same rule across days, subjects or weekly exceptions.
    deltas: dict[UUID, int] = {}
    hits: list[tuple[int, UUID]] = []
    for clause in snap.civil:
        i = clause.position
        first, second = primary.starts[i], alternative.starts[i]
        if first is None or second is None or not clause.bands:
            continue
        d, start = divmod(first, ws.DAY)
        other_day, other_start = divmod(second, ws.DAY)
        key = clause.bands[d]
        band = clause.preferred[d]
        other = clause.preferred[other_day]
        other_key = clause.bands[other_day]
        if key and band and not band[0] <= start < band[1]:
            deltas[key] = deltas.get(key, 0) - 1
        if other_key and other and not other[0] <= other_start < other[1]:
            deltas[other_key] = deltas.get(other_key, 0) + 1
            if key == other_key and band and band[0] <= start < band[1]:
                hits.append((i, key))
    # Only a strict reversal between these two audited plans is proof.
    # No claims about unseen solutions or neutral ties.
    decisive = tuple(i for i, key in hits if (left[2] + deltas[key], *left[3:]) > right[2:])
    return replace(uses[0], band=decisive), uses[1]


@dataclass(frozen=True, slots=True, repr=False)
class PlanEvidence:
    """Only constraints and outcomes of the displayed choices, in their original order."""

    revision: int
    first: date
    zone: str
    windows: tuple[ws.Span, ...]
    compared: bool | None
    equivalent: bool
    conditional_move: bool
    gap: int
    rest: int
    daily_limit: int
    free_days: int
    focus_limit: int
    jobs: tuple[ws.Job, ...]
    options: tuple[ws.Option, ...]
    personal: tuple[PersonalUse, ...]


async def explain_choices(run: Run, parent: ChatTurnRow, revision: int) -> PlanEvidence:
    """Called under the acknowledged page lock. Never optimize again to explain a past choice."""
    if not parent.timeline_action:
        raise personal_plan.ProtectedPlanError
    proposal = Proposal.model_validate_json(parent.timeline_action)
    require(proposal.matches(parent))
    _, text = await original_request(run, parent, proposal)
    request = parse(text, run.now.astimezone(ZoneInfo(run.zone)).date())
    await lock_roots(run.db, run.actor)
    snap = await snapshot(run, request)
    require(snap.release == proposal.origin_schedule)
    if proposal.explanation_basis is None:
        options = review_choices(snap, proposal, revision)
    else:
        require(proposal.explanation_basis == snap.explanation_basis)
        options = _audit_menu(snap, proposal, revision)
    if proposal.equivalent:
        pair = equivalent_pair(snap, options[0])
        # A previous tie breaker can change the order, never the displayed identities.
        require(len(pair) == 2 and (pair == options or pair[::-1] == options))
    require(proposal.compared is not False or len(options) == 1)
    await protect_space(run, snap)
    week = snap.week
    return PlanEvidence(
        revision,
        request.first,
        run.zone,
        tuple(day.window for day in week.days),
        proposal.compared,
        proposal.equivalent,
        request.protected_move is not None,
        week.gap,
        week.rest,
        week.limit,
        week.free_days,
        week.focus_limit,
        tuple(
            replace(job, preferred_starts=()) if job.preferred_starts else job for job in week.jobs
        ),
        options,
        personal_use(snap, options, compared=proposal.compared),
    )


async def confirm(
    run: Run,
    proposal: Proposal,
    parent: ChatTurnRow,
    index: int,
    revision: int,
    basis: CommandBasis,
    idle: int,
    client: UUID,
    display: DisplayedOption,
) -> tuple[str, Bundle | occurrence_move.Applied]:
    run.check_transaction()
    require(basis.permits(Operation.ACCEPT, parent) and proposal.matches(parent))
    if (
        not parent.timeline_action
        or Proposal.model_validate_json(parent.timeline_action) != proposal
    ):
        raise personal_plan.ProtectedPlanError
    turn = basis.turn
    _, question = await original_request(run, parent, proposal)
    require(0 <= index < len(proposal.choices))
    choice = proposal.choices[index]
    bundle = choice.bundle
    verify_owner(run, bundle)
    require(
        bool(bundle.steps)
        and bundle.revision == revision - 1
        and display.turn == parent.turn_ref
        and display.revision == bundle.revision
        and display.zone == run.zone
        and display.position == index
        and display.option
        == option_ref(bundle.session, proposal.stamp, bundle.revision, choice.starts)
    )
    req = parse(question, run.now.astimezone(ZoneInfo(run.zone)).date())
    require(not req.simulate)
    target = req.protected_move
    if target is not None:
        # Never run CP-SAT under the availability lock. Reprove the condition
        # before locking, then compare the entire protected basis below.
        candidate = await snapshot(run, req)
        if candidate.stamp != proposal.stamp:
            await _reject_changed(run, choice, candidate.root)
        witness = ws.audit(candidate.week, choice.starts)
        if witness.starts[target] != candidate.week.jobs[target].original:
            deadline = monotonic() + 1.5

            def recheck() -> bool:
                remaining = deadline - monotonic()
                if remaining <= 0:
                    return False
                return (
                    ws.necessity(candidate.week, witness, target, complete=True, seconds=remaining)
                    == "necessary"
                )

            require(await asyncio.to_thread(recheck))
    await require_interactive(run.db, run.ctx, idle, lock=True)
    await lock_roots(run.db, run.actor)
    snap = await snapshot(run, req)
    if proposal.stamp != snap.stamp:
        await _reject_changed(run, choice, snap.root)
    before = await protect_space(run, snap)
    option = review_choices(snap, proposal, bundle.revision)[index]
    if proposal.equivalent:
        # Reprove both alternatives under the same root lock as the write.
        pair = equivalent_pair(snap, option)
        require(
            len(pair) == 2
            and tuple(p.starts for p in pair) == tuple(c.starts for c in proposal.choices)
        )
    selected = tuple(step.change for step in bundle.steps)
    if snap.instance is not None and selected[0].kind == "move":
        plan, expected = await instance_step(
            run, snap, selected[0], parent.chat_ref, parent.turn_ref, bundle.revision
        )
        if choice.instance is None:
            raise personal_plan.ProtectedPlanError
        require(
            plan.for_reader(2) == choice.instance.for_reader(2)
            and expected == bundle.steps[0]
            and len(selected) > 1
            and all(c.kind == "create" for c in selected[1:])
        )
        # The enclosing Home savepoint includes the receipt and every creation.
        # The generic editor must never execute the reviewed occurrence step.
        accepted = await occurrence_move.apply_reviewed(
            run.db,
            run.ctx,
            choice.instance,
            basis=basis,
            parent=parent,
            idle=idle,
            client=client,
            choice_index=index,
        )
        tail = bundle.model_copy(update={"steps": bundle.steps[1:]})
        creations = await changes.commit(run, tail, turn)
        require(accepted.operation == f"chat:{turn}")
        await _verify_effects(run, snap, before, creations, turn, reviewed=tail, moved=expected)
        await require_interactive(run.db, run.ctx, idle, lock=True)
        return (
            run.say(
                f"Timeline aggiornata · Piano {index + 1}", f"Timeline updated · Plan {index + 1}"
            )
            + "\n\n"
            + changes.details(bundle),
            occurrence_move.Applied(
                placement=accepted.result, operation=accepted.operation, creations=creations
            ),
        )
    require(choice.instance is None)
    result = await changes.commit(run, bundle, turn)
    await _verify_effects(run, snap, before, result, turn, reviewed=bundle)
    await require_interactive(run.db, run.ctx, idle, lock=True)
    return run.say(
        f"Timeline aggiornata · Piano {index + 1}", f"Timeline updated · Plan {index + 1}"
    ) + "\n\n" + changes.details(result), result
