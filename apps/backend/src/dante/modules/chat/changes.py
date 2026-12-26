"""Plan, revalidate, then apply a whole group in the same PostgreSQL transaction."""

from dataclasses import replace
from uuid import UUID, uuid5

from dante.modules.intelligence.application.change_intent import Change
from dante.modules.memory import targets
from dante.modules.temporal.availability_guard import lock_roots
from dante.modules.temporal.schedule import undo_schedule_unschedule_in_session
from dante.platform.database.references import ScopedRecordRef
from dante.platform.titles import title_key

from .calendar_changes import check_free, entry, interval, verify
from .change_basis import Bundle, Run, Step, basis_stamp, require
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
    if c.kind in ("link", "unlink"):
        return await dependency(run, c)
    if c.kind in (
        "outcome",
        "start",
        "pause",
        "resume",
        "end",
        "record",
        "correct",
        "erase",
        "missed",
        "reopen",
    ):
        return await recording(run, c)
    if c.kind in (
        "routine",
        "pause_series",
        "resume_series",
        "end_series",
        "skip",
        "delete_occurrence",
        "delete_series",
    ):
        return await series(run, c)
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
    run: Run, items: tuple[Change, ...], revision: int, *, reviewed_move: Step | None = None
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


async def commit(run: Run, bundle: Bundle, turn: UUID) -> Bundle:
    run.check_transaction()
    require(bundle.series_basis == await _series_basis(run, bundle.steps))
    applied = []
    for index, step in enumerate(bundle.steps):
        result = await process(replace(run, expected=step, operation=key(turn, index)), step.change)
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
    return bundle.model_copy(
        update={
            "state": "applied",
            "steps": tuple(applied),
            "inverse": inverse,
            "applied_turn": turn,
            "revision": bundle.revision + 1,
        }
    )


async def restore(run: Run, bundle: Bundle, turn: UUID, *, move: bool) -> tuple[str, Bundle]:
    run.check_transaction()
    require(len(bundle.steps) == 1 and bundle.state == "applied")
    step = bundle.steps[0]
    if move:
        if not bundle.inverse:
            raise RefusalError(
                "Nessuna modifica di orario da annullare.", "No time change to undo."
            )
        result = await entry(
            replace(run, expected=bundle.inverse, operation=key(turn, 0)), bundle.inverse.change
        )
        return run.say(
            "Orario ripristinato", "Time restored"
        ) + " · " + result.summary + " · " + run.zone, bundle.model_copy(
            update={"state": "restored", "inverse": None, "revision": bundle.revision + 1}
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
    await undo_schedule_unschedule_in_session(
        run.db,
        self_person_ref=run.actor,
        operation_id=key(turn, 0),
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
        bundle.model_copy(update={"state": "restored", "revision": bundle.revision + 1}),
    )
