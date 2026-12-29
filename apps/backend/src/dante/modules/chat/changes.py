"""Plan, revalidate, then apply a whole group in the same PostgreSQL transaction."""

from dataclasses import replace
from uuid import UUID, uuid5

from dante.modules.intelligence.application.change_intent import Change
from dante.modules.memory import targets
from dante.modules.temporal.availability import Basis
from dante.modules.temporal.availability_guard import lock_roots
from dante.modules.temporal.personal_plan import ProtectedPlanError
from dante.modules.temporal.schedule import undo_schedule_unschedule_in_session
from dante.platform.database.references import ScopedRecordRef
from dante.platform.titles import title_key

from .calendar_changes import check_free, entry, interval, place, verify
from .change_basis import Bundle, Dispatch, Run, Step, basis_stamp, require
from .effect_catalog import Attempt, Effect, Producer, contract
from .plan_changes import dependency
from .preferences import literal
from .recording_changes import recording
from .series_changes import series
from .timeline_checks import RefusalError


def confirmation(bundle: Bundle, it: bool) -> str:
    if any(
        x.change.kind in ("delete", "erase", "delete_occurrence", "delete_series")
        for x in bundle.steps
    ):
        return "Confermo eliminazione" if it else "Confirm deletion"
    if len(bundle.steps) > 1:
        return "Confermo tutte le modifiche" if it else "Confirm all changes"
    kind = bundle.steps[0].change.kind
    if kind == "outcome":
        return "Confermo risultato" if it else "Confirm outcome"
    if kind in ("link", "unlink"):
        return "Confermo dipendenza" if it else "Confirm dependency"
    if kind in ("pause_series", "resume_series", "end_series", "routine"):
        return "Confermo serie" if it else "Confirm series"
    if kind in ("record", "correct", "missed", "reopen"):
        return "Confermo registrazione" if it else "Confirm recording"
    return "Confermo" if it else "Confirm"


def details(bundle: Bundle) -> str:
    return (
        "\n\n".join(f"{n}. {x.summary}" for n, x in enumerate(bundle.steps, 1))
        + " · "
        + bundle.zone
    )


async def process(run: Run, c: Change) -> Step:
    match contract(c).producer:
        case Producer.DEPENDENCY:
            return await dependency(run, c)
        case Producer.RECORDING:
            return await recording(run, c)
        case Producer.SERIES:
            return await series(run, c)
        case Producer.CALENDAR:
            return await entry(run, c)


async def _series_basis(run: Run, steps: tuple[Step, ...]) -> str | None:
    """Check all creation scopes before the first write, including empty inventories."""
    names = sorted(
        {(s.change.event, title_key(s.change.title)) for s in steps if s.change.kind == "routine"}
    )
    if not names:
        return None
    await lock_roots(run.db, run.actor)
    versions = []
    for event, title in names:
        refs = await targets.versions(
            run.db, run.actor, title, "event" if event else "routine", run.zone
        )
        versions.append((event, title, refs))
    return basis_stamp(tuple(versions))


async def preview(
    run: Run,
    items: tuple[Change, ...],
    revision: int,
    *,
    reviewed_move: Step | None = None,
    preview_calendar: Basis | None = None,
) -> Bundle:
    steps: list[Step] = []
    if reviewed_move is not None:
        require(
            run.releasing is not None
            and reviewed_move.change.kind == "move"
            and reviewed_move.schedule == run.releasing
            and reviewed_move.slot is not None
            and bool(items)
        )
        steps.append(reviewed_move)
    for item in items:
        if run.releasing is not None and steps:
            require(
                steps[0].change.kind == "move"
                and steps[0].schedule == run.releasing
                and item.kind == "create"
            )
        if preview_calendar is not None and item.kind == "create":
            require(run.releasing is None or bool(steps))
            current = await place(run, item, preview_calendar=preview_calendar)
        else:
            current = await process(run, item)
        for previous in steps:
            if current.change == previous.change or (
                current.subject and current.subject == previous.subject
            ):
                raise RefusalError(
                    "Per più modifiche allo stesso oggetto usa l'editor della Timeline.",
                    "Use the Timeline editor for multiple edits to the same item.",
                )
            if (
                previous.slot
                and current.slot
                and previous.change.kind not in ("remove", "delete")
                and current.change.kind not in ("remove", "delete")
            ):
                require(current.slot[0] >= previous.slot[1] or current.slot[1] <= previous.slot[0])
        steps.append(current)
    return Bundle(
        state="pending",
        owner=run.ctx.principal.account_ref,
        actor=run.actor,
        session=run.ctx.principal.auth_session_ref,
        revision=revision,
        zone=run.zone,
        steps=tuple(steps),
        series_basis=await _series_basis(run, tuple(steps)),
    )


def key(turn: UUID, index: int) -> str:
    return "chat:" + str(uuid5(turn, str(index)))


def _reconcile(expected: Step, result: Step, call: Dispatch) -> Effect:
    """Only creation may add a new target. All other fields belong to the preview."""
    attempt = call.attempt
    policy = contract(expected.change)
    require(isinstance(result, Step) and attempt.producer is policy.producer)
    subject = result.subject
    if not isinstance(subject, UUID):
        raise ProtectedPlanError
    if policy.creates_subject:
        require(call.created == result and expected.subject is None)
        require((expected.change.kind == "routine") == isinstance(result.recurrence_state, UUID))
    else:
        require(call.created is None and result == expected)
    return Effect(attempt=attempt, subject=subject)


def complete_effects(bundle: Bundle, turn: UUID) -> bool:
    """Pure read of a committed decision. No availability check or second write."""
    if bundle.applied_turn != turn or not bundle.steps or len(bundle.effects) != len(bundle.steps):
        return False
    seen: set[UUID] = set()
    for i, (step, effect) in enumerate(zip(bundle.steps, bundle.effects, strict=True)):
        attempt = effect.attempt
        policy = contract(step.change)
        if (
            not attempt.matches(step.change, key(turn, i))
            or attempt.dispatch in seen
            or (step.subject is not None and effect.subject != step.subject)
            or (step.subject is None and not policy.creates_subject)
            or (step.change.kind == "routine" and (not step.recurrence_state or not step.subject))
        ):
            return False
        seen.add(attempt.dispatch)
    return True


async def commit(run: Run, bundle: Bundle, turn: UUID) -> Bundle:
    run.check_transaction()
    require(
        bundle.state == "pending"
        and bundle.steps
        and not bundle.effects
        and not bundle.restoration
        and not bundle.applied_turn
        and not bundle.inverse
        and bundle.owner == run.ctx.principal.account_ref
        and bundle.actor == run.actor
        and bundle.session == run.ctx.principal.auth_session_ref
        and bundle.zone == run.zone
    )
    attempts = tuple(Attempt.prepare(s.change, key(turn, i)) for i, s in enumerate(bundle.steps))
    require(bundle.series_basis == await _series_basis(run, bundle.steps))
    applied = []
    effects = []
    for step, attempt in zip(bundle.steps, attempts, strict=True):
        call = Dispatch(attempt)
        result = await process(
            replace(run, expected=step, operation=attempt.operation, dispatch=call), step.change
        )
        run.check_transaction()
        effects.append(_reconcile(step, result, call))
        # The learning witness compares the exact steps that were displayed.
        # New targets live in effects. Series also need the native recurrence for PK123.
        applied.append(result if step.change.kind == "routine" else step)
    inverse = None
    first = bundle.steps[0]
    if len(bundle.steps) == 1 and first.previous and first.slot:
        old_start, old_end = first.previous
        reverse = Change(
            kind=first.change.kind,
            title=first.change.title,
            event=first.change.event,
            day=first.slot[0].date(),
            target=old_start.date(),
            minute=old_start.hour * 60 + old_start.minute,
            minutes=int((old_end - old_start).total_seconds() // 60),
        )
        try:
            candidate = await entry(run, reverse)
            if candidate.subject == first.subject and candidate.schedule == first.schedule:
                inverse = candidate
        except ValueError, RefusalError:
            # An existing overlap may prevent the inverse but not the requested move.
            inverse = None
    completed = bundle.model_copy(
        update={
            "state": "applied",
            "turn_basis": None,
            "effects": tuple(effects),
            "steps": tuple(applied),
            "inverse": inverse,
            "applied_turn": turn,
            "revision": bundle.revision + 1,
        }
    )
    require(complete_effects(completed, turn))
    return completed


async def restore(run: Run, bundle: Bundle, turn: UUID, *, move: bool) -> tuple[str, Bundle]:
    run.check_transaction()
    require(
        len(bundle.steps) == 1
        and bundle.state == "applied"
        and bundle.applied_turn
        and complete_effects(bundle, bundle.applied_turn)
    )
    step = bundle.steps[0]
    if move:
        if not bundle.inverse:
            raise RefusalError(
                "Nessuna modifica di orario da annullare.", "No time change to undo."
            )
        attempt = Attempt.prepare(bundle.inverse.change, key(turn, 0), inverse=True)
        result = await entry(
            replace(run, expected=bundle.inverse, operation=attempt.operation),
            bundle.inverse.change,
        )
        restoration = _reconcile(bundle.inverse, result, Dispatch(attempt))
        require(restoration.subject == step.subject)
        return run.say(
            "Orario ripristinato", "Time restored"
        ) + " · " + result.summary + " · " + run.zone, bundle.model_copy(
            update={
                "state": "restored",
                "restoration": restoration,
                "inverse": None,
                "revision": bundle.revision + 1,
            }
        )
    if not (
        bundle.applied_turn
        and step.schedule
        and step.subject
        and step.slot
        and step.change.kind == "remove"
    ):
        raise RefusalError("Nessuna rimozione da annullare.", "No removal to undo.")
    start, end = step.slot
    await check_free(run, start, end)
    attempt = Attempt.prepare(step.change, key(turn, 0), inverse=True)
    await undo_schedule_unschedule_in_session(
        run.db,
        self_person_ref=run.actor,
        operation_id=attempt.operation,
        schedule_ref=ScopedRecordRef(step.schedule),
        unschedule_operation_id=key(bundle.applied_turn, 0),
    )
    await verify(run, step.subject, step.change.title, start, end)
    return (
        run.say("Orario ripristinato", "Time restored")
        + " · "
        + literal(step.change.title)
        + " · "
        + interval(start, end)
        + " · "
        + run.zone,
        bundle.model_copy(
            update={
                "state": "restored",
                "restoration": Effect(attempt=attempt, subject=step.subject),
                "revision": bundle.revision + 1,
            }
        ),
    )
