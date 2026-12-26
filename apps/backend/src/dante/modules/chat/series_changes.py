"""Distinguish a source, its generating rule, and a single occurrence."""

from typing import Literal
from zoneinfo import ZoneInfo

from sqlalchemy import text

from dante.modules.intelligence.application.change_intent import Change
from dante.modules.temporal.application import TimelineExpectedOccurrenceItem
from dante.modules.temporal.occurrence import CalendarCoordinate, OccurrenceApplication
from dante.modules.temporal.personal_changes import destruction
from dante.modules.temporal.personal_plan import ProtectedPlanError
from dante.modules.temporal.recurrence import CalendarRecurrence, RecurrenceApplication
from dante.modules.temporal.recurring_authoring import RecurringAuthoringApplication
from dante.modules.temporal.routine import RoutineApplication, RoutineMutationKind
from dante.platform.titles import title_key

from . import series_windows
from .change_basis import Run, Step, require, unique
from .preferences import literal
from .timeline_checks import window


async def series(run: Run, c: Change) -> Step:
    source = RoutineApplication(run.factory)
    rules = RecurrenceApplication(run.factory)
    occurrences = OccurrenceApplication(run.factory)
    op = run.operation
    actor = run.actor
    if c.kind in ("skip", "delete_occurrence", "delete_series"):
        if not c.day or c.day < run.now.astimezone(ZoneInfo(run.zone)).date():
            raise ProtectedPlanError
        rows = await window(run.db, run.ctx, c.day)
        item = unique(
            [
                x
                for x in rows
                if isinstance(x, TimelineExpectedOccurrenceItem)
                and title_key(x.title) == title_key(c.title)
            ]
        )
        occurrence = await occurrences.get(
            self_person_ref=actor, occurrence_ref=item.occurrence_ref
        )
        rule = await rules.get(
            owner=item.source_kind, self_person_ref=actor, owner_ref=item.source_native_ref
        )
        require(
            not occurrence.skipped
            and rule
            and occurrence.governing_recurrence_state_ref == rule.material_state_ref
        )
        if c.kind != "skip":
            if (
                item.source_kind != "event"
                or not rule
                or not isinstance(rule.recurrence, CalendarRecurrence)
            ):
                raise ProtectedPlanError
            entire = c.kind == "delete_series"
            scope: Literal["event_series", "event_instance"] = (
                "event_series" if entire else "event_instance"
            )
            selected = list(
                (
                    await run.db.execute(
                        text(
                            "SELECT * FROM dante.list_self_event_deletion_occurrences(:actor,:event) ORDER BY occurrence_ref"
                        ),
                        {"actor": actor, "event": item.source_native_ref},
                    )
                ).mappings()
            )
            require(any(x["occurrence_ref"] == item.occurrence_ref for x in selected))
            require(
                not entire
                or (
                    rule.recurrence.range_kind == "expected_count"
                    and rule.recurrence.effective_from
                    > run.now.astimezone(ZoneInfo(run.zone)).date()
                    and len(selected) <= 100
                )
            )
            affected = (
                selected
                if entire
                else [x for x in selected if x["occurrence_ref"] == item.occurrence_ref]
            )
            dates = []
            for row in affected:
                require(row["schedule_ref"] is None)
                record = await occurrences.get(
                    self_person_ref=actor, occurrence_ref=row["occurrence_ref"]
                )
                if (
                    not isinstance(record.coordinate, CalendarCoordinate)
                    or not record.coordinate.resolved_at
                    or record.coordinate.resolved_at <= run.now
                ):
                    raise ProtectedPlanError
                dates.append(
                    record.coordinate.resolved_at.astimezone(ZoneInfo(run.zone)).strftime(
                        "%Y-%m-%d %H:%M"
                    )
                )
            fingerprint = await destruction(
                run.db, actor, item.occurrence_ref, event=True, scope=scope
            )
            summary = (
                (
                    run.say(
                        "Elimina la serie e tutte le sue occorrenze",
                        "Delete the series and every occurrence",
                    )
                    if entire
                    else run.say("Elimina solo questa occorrenza", "Delete only this occurrence")
                )
                + " · "
                + literal(item.title)
                + " · "
                + ", ".join(sorted(dates))
                + run.say(
                    ". Dati collegati inclusi. Non annullabile.",
                    ". Includes linked data. Cannot be undone.",
                )
            )
            step = run.check(c, item.source_native_ref, (selected, rule, fingerprint), summary)
            if op:
                await destruction(
                    run.db,
                    actor,
                    item.occurrence_ref,
                    event=True,
                    scope=scope,
                    expected=fingerprint,
                )
                require(
                    not any(
                        getattr(x, "occurrence_ref", None) == item.occurrence_ref
                        for x in await window(run.db, run.ctx, c.day)
                    )
                )
                if not entire:
                    require(
                        await rules.get(
                            owner="event", self_person_ref=actor, owner_ref=item.source_native_ref
                        )
                        == rule
                    )
            return step
        step = run.check(
            c,
            item.occurrence_ref,
            (item, occurrence, rule),
            run.say(
                "Salta solo questa occorrenza. La serie continua.",
                "Skip this occurrence only. The series continues.",
            )
            + f" · {literal(item.title)} · {c.day} · {getattr(item.coordinate, 'generated_wall_time', None) or ''}",
        )
        if op:
            await occurrences.skip(
                self_person_ref=actor,
                occurrence_ref=item.occurrence_ref,
                operation_id=op,
                reason=None,
            )
            require(
                (
                    await occurrences.get(self_person_ref=actor, occurrence_ref=item.occurrence_ref)
                ).skipped
            )
            require(
                await rules.get(
                    owner=item.source_kind, self_person_ref=actor, owner_ref=item.source_native_ref
                )
                == rule
            )
        return step
    if c.kind == "routine":
        spec = series_windows.rule(c, run.zone)
        until = spec.effective_until
        windows = series_windows.preview(spec, run.now, run.zone)
        series_dates = [coordinate.generated_date for w in windows for coordinate in w.coordinates]
        require(until or len(series_dates) == c.occurrence_count)
        boundary = run.say(f" · Fine esclusa {until}", f" · Exclusive end {until}") if until else ""
        summary = (
            (
                run.say("Crea serie evento", "Create event series")
                if c.event
                else run.say("Crea routine", "Create routine")
            )
            + f" · {literal(c.title)} · {c.value} x {len(series_dates)} · {series_dates[0]} → {series_dates[-1]} · {spec.wall_times[0]:%H:%M}{boundary}"
            + run.say(
                " · Nessuna durata prenotata. Al cambio d'ora salta gli orari inesistenti e usa la prima ora ripetuta.",
                " · No duration reserved. Skip missing times and use the first repeated time.",
            )
        )
        step = run.check(c, None, (spec, windows), summary)
        if op:
            create = RecurringAuthoringApplication(run.factory)
            result = await (create.create_event if c.event else create.create_routine)(
                self_person_ref=actor,
                operation_id=op,
                title=c.title,
                life_area_intent=None,
                recurrence=spec,
            )
            stored = await rules.get(
                owner=result.owner_kind, self_person_ref=actor, owner_ref=result.source_ref
            )
            require(
                result.owner_kind == ("event" if c.event else "routine")
                and stored
                and stored.recurrence == spec
                and stored.material_state_ref == result.recurrence_material_state_ref
            )
            await series_windows.materialize(run, op, result, windows)
            return step.model_copy(
                update={
                    "subject": result.source_ref,
                    "recurrence_state": result.recurrence_material_state_ref,
                }
            )
        return step
    matches = [
        x
        for x in await source.list(self_person_ref=actor)
        if title_key(x.title) == title_key(c.title)
    ]
    routine = unique(matches)
    rule = await rules.get(owner="routine", self_person_ref=actor, owner_ref=routine.routine_ref)
    kind: RoutineMutationKind
    if c.kind == "pause_series":
        kind = "pause"
        require(routine.lifecycle_state == "active")
    elif c.kind == "resume_series":
        kind = "resume"
        require(routine.lifecycle_state == "paused")
    elif c.kind == "end_series":
        kind = "end"
        require(routine.lifecycle_state != "ended")
    else:
        raise ProtectedPlanError
    action = {
        "pause": run.say("Sospendi", "Pause"),
        "resume": run.say("Riprendi", "Resume"),
        "end": run.say("Termina definitivamente", "Permanently end"),
    }[kind]
    step = run.check(
        c,
        routine.routine_ref,
        (routine, rule),
        action
        + run.say(" tutta la routine ", " the entire routine ")
        + literal(routine.title)
        + run.say(". Conserva lo storico.", ". Preserve history."),
    )
    if op:
        result_state = await source.mutate(
            self_person_ref=actor,
            operation_id=op,
            routine_ref=routine.routine_ref,
            expected_source_revision=routine.source_revision,
            kind=kind,
        )
        updated = unique(
            [
                r
                for r in await source.list(self_person_ref=actor)
                if r.routine_ref == routine.routine_ref
            ]
        )
        require(
            updated.lifecycle_state
            == result_state.lifecycle_state
            == {"pause": "paused", "resume": "active", "end": "ended"}[kind]
        )
    return step
