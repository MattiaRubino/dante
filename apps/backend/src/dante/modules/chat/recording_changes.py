"""Session timing is a fact. Scheduled time never substitutes for an actual interval."""

from datetime import timedelta
from zoneinfo import ZoneInfo

from dante.modules.intelligence.application.change_intent import Change
from dante.modules.temporal import application as cal
from dante.modules.temporal.activity_replan_api import _read
from dante.modules.temporal.actual_runtime import (
    ActualApplication,
    ActualNotFoundError,
    ActualSessionBasis,
)
from dante.modules.temporal.outcome_runtime import OutcomeApplication, OutcomeNotFoundError
from dante.modules.temporal.personal_changes import impact
from dante.modules.temporal.personal_plan import ProtectedPlanError
from dante.modules.temporal.reality_objective_api import validate_session_sources
from dante.modules.temporal.session_recording_deletion import SessionRecordingDeletions
from dante.modules.temporal.session_runtime import SessionApplication, SessionView
from dante.platform.time import local_day_utc_bounds
from dante.platform.titles import title_key

from .change_basis import Run, Step, require, unique
from .preferences import literal
from .timeline_checks import RefusalError, window


def times(row: SessionView, zone: ZoneInfo) -> str:
    return (
        row.started_at.astimezone(zone).strftime("%Y-%m-%d %H:%M:%S")
        + " → "
        + (row.ended_at.astimezone(zone).strftime("%Y-%m-%d %H:%M:%S") if row.ended_at else "…")
    )


async def recording(run: Run, c: Change) -> Step:
    if not c.day:
        raise ProtectedPlanError
    zone = ZoneInfo(run.zone)
    actor, op = run.actor, run.operation
    rows = await window(run.db, run.ctx, c.day)
    match = unique(
        [
            x
            for x in rows
            if isinstance(
                x,
                (
                    cal.TimelineNamedZoneLocalActivityItem,
                    cal.TimelineFloatingLocalActivityItem,
                    cal.TimelineDateSpanActivityItem,
                    cal.TimelineAbsoluteActivityItem,
                    cal.TimelineCoarseLocalPeriodActivityItem,
                ),
            )
            and title_key(x.title) == title_key(c.title)
        ]
    )
    ref = match.activity_ref
    snap = await _read(run.db, actor, ref)
    require(len(snap.schedules) == 1 and snap.schedules[0].role_code == "envelope")
    sessions = SessionApplication(run.factory)
    all_rows = await sessions.list_for_subject(self_person_ref=actor, subject_native_ref=ref)
    mode = snap.execution_policy.mode_code
    stamp = await impact(run.db, actor, ref)
    basis = (
        match,
        snap.model_dump_json(),
        stamp,
        sorted(
            (str(x.session_ref), x.timing_material_state_ref, x.paused, x.ended_at)
            for x in all_rows
        ),
    )
    label = literal(match.title) + f" · {c.day} · "
    actuals = ActualApplication(run.factory)
    try:
        fact = await actuals.get_for_subject(
            self_person_ref=actor, subject_kind="activity", subject_native_ref=ref
        )
    except ActualNotFoundError:
        fact = None
    if c.kind == "outcome":
        require(not snap.not_performed and snap.reality_policy.mode_code != "auto_confirm_outcome")
        completed = unique(
            [x for x in all_rows if not x.open and x.started_at.astimezone(zone).date() == c.day]
        )
        require(len(all_rows) == 1 and not completed.planned_schedule_ref)
        bases = (ActualSessionBasis(completed.session_ref, completed.timing_material_state_ref),)
        previous = None
        outcomes = OutcomeApplication(run.factory)
        if fact:
            require(fact.realization_occurred and fact.session_bases == bases)
            try:
                previous = await outcomes.get_for_actual(
                    self_person_ref=actor, actual_ref=fact.actual_ref
                )
            except OutcomeNotFoundError:
                previous = None
        code = (
            "work.completed"
            if c.value.casefold() in ("completato", "completed")
            else "work.partial"
        )
        require(
            not previous
            or (
                previous.disposition_code != code
                and previous.actual_realization_material_state_ref == fact.material_state_ref
                if fact
                else False
            )
        )
        note = (
            run.say(
                "Registra lo svolgimento dalla sessione e il risultato",
                "Record performance from the session and the outcome",
            )
            if not fact
            else run.say("Aggiorna risultato", "Update outcome")
        )
        summary = (
            label
            + times(completed, zone)
            + " · "
            + note
            + " · "
            + ((literal(previous.disposition_code) + " → ") if previous else "")
            + literal(code)
        )
        step = run.check(c, ref, (basis, fact, previous), summary)
        if op:
            if not fact:
                fact = await actuals.record(
                    self_person_ref=actor,
                    operation_id=op + ":fact",
                    subject_kind="activity",
                    subject_native_ref=ref,
                    realization_occurred=True,
                    expected_material_state_ref=None,
                    session_bases=bases,
                )
            result_outcome = await outcomes.record(
                self_person_ref=actor,
                operation_id=op,
                actual_ref=fact.actual_ref,
                actual_realization_material_state_ref=fact.material_state_ref,
                expected_material_state_ref=previous.material_state_ref if previous else None,
                disposition_code=code,
            )
            saved = await outcomes.get_for_actual(self_person_ref=actor, actual_ref=fact.actual_ref)
            require(
                saved.disposition_code == code
                and saved.material_state_ref == result_outcome.material_state_ref
            )
        return step
    if fact and c.kind in ("erase", "correct", "missed", "record"):
        raise RefusalError(
            "Esiste già uno svolgimento registrato. Controlla i risultati nella Timeline.",
            "Performance is already recorded. Check the results in the Timeline.",
        )
    if c.kind in ("start", "pause", "resume", "end"):
        if mode not in ("live", "record_and_live") or snap.not_performed:
            raise RefusalError(
                "Controlla nella Timeline se questa attività consente sessioni in diretta.",
                "Check live session settings for this activity.",
            )
        live = [x for x in all_rows if x.open]
        if c.kind == "start":
            require(not live)
            step = run.check(
                c,
                ref,
                basis,
                label
                + run.say("Avvia una sessione alla conferma", "Start a session on confirmation"),
            )
            if op:
                started = await sessions.start(
                    self_person_ref=actor,
                    operation_id=op,
                    subject_kind="activity",
                    subject_native_ref=ref,
                )
                actual = await sessions.get(self_person_ref=actor, session_ref=started.session_ref)
                require(actual.subject_native_ref == ref and actual.open and not actual.paused)
            return step
        current = unique(live)
        require(not current.planned_schedule_ref)
        require(c.kind == "end" or current.paused == (c.kind == "resume"))
        action = {
            "pause": run.say("Pausa", "Pause"),
            "resume": run.say("Ripresa", "Resume"),
            "end": run.say("Termine", "End"),
        }[c.kind]
        step = run.check(c, ref, basis, label + action + " · " + times(current, zone))
        if op:
            transition = {"pause": sessions.pause, "resume": sessions.resume, "end": sessions.end}[
                c.kind
            ]
            await transition(
                self_person_ref=actor,
                operation_id=op,
                session_ref=current.session_ref,
                expected_material_state_ref=current.timing_material_state_ref,
            )
            actual = await sessions.get(self_person_ref=actor, session_ref=current.session_ref)
            require(
                actual.subject_native_ref == ref
                and actual.open == (c.kind != "end")
                and (not actual.open or actual.paused == (c.kind == "pause"))
            )
            await validate_session_sources(run.db, actor, ref)
        return step
    if c.kind in ("missed", "reopen"):
        miss = c.kind == "missed"
        require(not all_rows and (not snap.not_performed if miss else snap.not_performed == [None]))
        require(not miss or c.day <= run.now.astimezone(zone).date())
        step = run.check(
            c,
            ref,
            basis,
            label
            + run.say(
                "Segna come non svolta" if miss else "Riapri attività",
                "Mark not performed" if miss else "Reopen activity",
            ),
        )
        if op:
            await sessions.write_editor_batch(
                self_person_ref=actor,
                activity_ref=ref,
                commands=(),
                not_performed=(None,) if miss else (),
                reopen_not_performed=() if miss else (None,),
                outcome_operation_id=op,
                joined_serializable=True,
            )
            after = await _read(run.db, actor, ref)
            require(after.not_performed == ([None] if miss else []))
            await validate_session_sources(run.db, actor, ref)
        return step
    selected = (
        unique(
            [x for x in all_rows if not x.open and x.started_at.astimezone(zone).date() == c.day]
        )
        if c.kind in ("correct", "erase")
        else None
    )
    if selected:
        require(not selected.planned_schedule_ref)
        label += times(selected, zone) + " · "
    if selected and c.kind == "erase":
        step = run.check(
            c,
            ref,
            basis,
            label
            + run.say(
                "Elimina solo la registrazione. Non annullabile.",
                "Delete only the recording. Cannot be undone.",
            ),
        )
        if op:
            await sessions.write_editor_batch(
                self_person_ref=actor,
                activity_ref=ref,
                commands=(),
                deletions=SessionRecordingDeletions(
                    session_refs=[selected.session_ref], expected_fingerprint=stamp
                ),
                outcome_operation_id=op,
                joined_serializable=True,
            )
            remaining = await sessions.list_for_subject(
                self_person_ref=actor, subject_native_ref=ref
            )
            require(
                {x.session_ref for x in remaining}
                == {x.session_ref for x in all_rows} - {selected.session_ref}
            )
            await validate_session_sources(run.db, actor, ref)
        return step
    if (
        c.minute is None
        or not c.minutes
        or mode not in ("record", "record_and_live")
        or snap.not_performed
    ):
        raise ProtectedPlanError
    left, right = local_day_utc_bounds(c.day, run.zone)
    require(right - left == timedelta(days=1))
    start = left + timedelta(minutes=c.minute)
    end = start + timedelta(minutes=c.minutes)
    require(end <= min(run.now, right))
    require(
        not selected
        or (
            not selected.paused_seconds and (selected.started_at, selected.ended_at) != (start, end)
        )
    )
    require(
        all(
            x == selected or (x.ended_at and (x.ended_at <= start or x.started_at >= end))
            for x in all_rows
        )
    )
    summary = (
        label
        + (run.say("Correggi", "Correct") if selected else run.say("Registra", "Record"))
        + f" · {start.astimezone(zone):%H:%M}-{end.astimezone(zone):%H:%M} · {c.minutes} min"
    )
    step = run.check(c, ref, basis, summary)
    if op:
        result = await sessions.write_editor(
            self_person_ref=actor,
            operation_id=op,
            activity_ref=ref,
            planned_schedule_ref=None,
            session_ref=selected.session_ref if selected else None,
            expected_material_state_ref=selected.timing_material_state_ref if selected else None,
            started_at=start,
            ended_at=end,
            pause_ranges=(),
        )
        actual = await sessions.get(self_person_ref=actor, session_ref=result.session_ref)
        require(
            (actual.subject_native_ref, actual.started_at, actual.ended_at) == (ref, start, end)
        )
        require(not selected or actual.session_ref == selected.session_ref)
        await validate_session_sources(run.db, actor, ref)
    return step
