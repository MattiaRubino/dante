"""One-off appointments, independent activities, placement and reminder edits."""

from datetime import datetime, time, timedelta
from uuid import UUID

from dante.modules.intelligence.application.change_intent import Change
from dante.modules.temporal import application as cal
from dante.modules.temporal import personal_changes as native
from dante.modules.temporal import personal_plan, schedule
from dante.modules.temporal.activity import TemporalActivityApplication
from dante.modules.temporal.authoring import TemporalAuthoringApplication
from dante.modules.temporal.availability import Basis
from dante.modules.temporal.event import TemporalEventApplication
from dante.modules.temporal.placement_lock import PlacementLockApplication
from dante.modules.temporal.schedule_reminder import ScheduleReminderApplication
from dante.platform.titles import title_key

from .change_basis import Run, Step, require, unique
from .preferences import literal
from .timeline_checks import (
    RefusalError,
    busy,
    check_coverage,
    protect_slot,
    validate_clock,
    window,
)


def interval(start: datetime, end: datetime) -> str:
    return f"{start:%Y-%m-%d %H:%M}-{end:%H:%M}"


async def check_free(
    run: Run, start: datetime, end: datetime, skip: UUID | None = None
) -> schedule.NamedZoneLocalIntervalPlacement:
    slot = validate_clock(start, end, run.zone, run.now)
    rows = await window(run.db, run.ctx, start.date())
    for lo, hi in busy(rows, start.date(), run.zone, skip):
        if lo < end.hour * 60 + end.minute and hi > start.hour * 60 + start.minute:
            raise RefusalError("Questo orario è occupato.", "That time is occupied.")
    await protect_slot(run.db, run.ctx, start, end, skip)
    return slot


async def verify(run: Run, ref: UUID, title: str, start: datetime, end: datetime) -> None:
    rows = await window(run.db, run.ctx, start.date())
    found = unique(
        [
            x
            for x in rows
            if getattr(x, "event_ref", None) == ref or getattr(x, "activity_ref", None) == ref
        ]
    )
    require(
        (
            found.title,
            getattr(found, "starts_local_at", None),
            getattr(found, "ends_local_at", None),
        )
        == (title, start, end)
    )


async def place(run: Run, c: Change, *, preview_calendar: Basis | None = None) -> Step:
    activity = TemporalActivityApplication(run.factory)
    events = TemporalEventApplication(run.factory)
    actor = run.actor
    label = (
        (run.say("Evento", "Event") if c.event else run.say("Attività", "Activity"))
        + " "
        + literal(c.title)
    )
    op = run.operation
    if c.kind == "intention":
        step = run.check(
            c, None, None, run.say("Crea senza orario", "Create unscheduled") + " · " + label
        )
        if op:
            result = await TemporalAuthoringApplication(run.factory).create_activity(
                self_person_ref=actor, operation_id=op, title=c.title
            )
            require(
                any(
                    a.activity_ref == result.item.subject_native_ref and a.title == c.title
                    for a in await activity.list_unplaced(self_person_ref=actor)
                )
            )
            return run.created(step, result.item.subject_native_ref)
        return step
    if not c.day or c.minute is None or not c.minutes:
        raise personal_plan.ProtectedPlanError
    start = datetime.combine(c.day, time.min) + timedelta(minutes=c.minute)
    end = start + timedelta(minutes=c.minutes)
    # Only a joint preview may rely on a preceding move. At commit the move must already exist.
    if preview_calendar is None:
        slot = await check_free(
            run, start, end, run.releasing if not op and c.kind == "create" else None
        )
    else:
        # The weekly owner has already reconciled every Timeline row under
        # this guard. Never carry the projection into native dispatch.
        require(c.kind == "create" and op is None and run.expected is None and run.dispatch is None)
        slot = validate_clock(start, end, run.zone, run.now)
        check_coverage(preview_calendar, run.ctx, start, end, run.releasing)
    ref = None
    basis: object = None
    correct_title = c.title
    postponed = None
    if c.kind == "schedule":
        if c.event:
            postponed = unique(
                [
                    x
                    for x in await events.list_postponed(self_person_ref=actor)
                    if title_key(x.title) == title_key(c.title)
                ]
            )
            ref = postponed.event_ref
            basis = postponed
            correct_title = postponed.title
        else:
            unplaced = unique(
                [
                    x
                    for x in await activity.list_unplaced(self_person_ref=actor)
                    if title_key(x.title) == title_key(c.title)
                ]
            )
            ref = unplaced.activity_ref
            basis = unplaced
            correct_title = unplaced.title
    step = run.check(
        c,
        ref,
        basis,
        (run.say("Colloca", "Schedule") if ref else run.say("Crea", "Create"))
        + " · "
        + label
        + " · "
        + interval(start, end),
        (start, end),
    )
    if op:
        if postponed:
            await events.replan_postponed_event(
                self_person_ref=actor,
                event_ref=postponed.event_ref,
                schedule_ref=postponed.schedule_ref,
                unschedule_operation_id=postponed.unschedule_operation_id,
                operation_id=op,
                placement=slot,
            )
        elif ref:
            await activity.schedule_existing_activity_with_placement(
                self_person_ref=actor, activity_ref=ref, operation_id=op, placement=slot
            )
        else:
            created = await personal_plan.create(
                run.db, run.ctx, c.title, slot, UUID(op.split(":")[1]), event=c.event
            )
            await verify(run, created, c.title, start, end)
            return run.created(step, created)
        if ref is None:
            raise personal_plan.ProtectedPlanError
        await verify(run, ref, correct_title, start, end)
    return step


async def entry(run: Run, c: Change) -> Step:
    if c.kind in ("intention", "schedule", "create"):
        return await place(run, c)
    day = c.day
    if not day:
        raise personal_plan.ProtectedPlanError
    db, ctx, actor, op = run.db, run.ctx, run.actor, run.operation
    rows = await window(db, ctx, day)
    item = unique(
        [
            x
            for x in rows
            if hasattr(x, "event_ref" if c.event else "activity_ref")
            and title_key(x.title) == title_key(c.title)
        ]
    )
    if not isinstance(
        item,
        (
            cal.TimelineNamedZoneLocalActivityItem,
            cal.TimelineFloatingLocalActivityItem,
            cal.TimelineNamedZoneLocalEventItem,
            cal.TimelineFloatingLocalEventItem,
        ),
    ):
        raise personal_plan.ProtectedPlanError
    # Bind the receipt and undo to the stored spelling, even with case-insensitive lookup.
    c = c.model_copy(update={"title": item.title})
    start, end = item.starts_local_at, item.ends_local_at
    require(
        start.date() == day
        and getattr(item, "zone_id", run.zone) == run.zone
        and not getattr(item, "end_zone_id", None)
    )
    require(not (start.second or start.microsecond or end.second or end.microsecond))
    validate_clock(start, end, run.zone, run.now)
    sid = item.schedule_ref
    lock = await PlacementLockApplication(run.factory).get(self_person_ref=actor, schedule_ref=sid)
    require(not lock.locked)
    reminders = ScheduleReminderApplication(run.factory)
    reminder = await reminders.get(self_person_ref=actor, schedule_ref=sid)
    active = reminder and reminder.enabled
    events = TemporalEventApplication(run.factory)
    source = None
    if isinstance(item, (cal.TimelineNamedZoneLocalEventItem, cal.TimelineFloatingLocalEventItem)):
        ref = item.event_ref
        await native.standalone_event(db, actor, ref, sid)
        event = await events.get_event(self_person_ref=actor, event_ref=ref)
        if not event or event.agenda_parts:
            raise personal_plan.ProtectedPlanError
        profile = native.Profile(
            event.title, event.profile_revision, event.description, event.location, event.color_code
        )
    else:
        ref = item.activity_ref
        source = await personal_plan.inspect_source(db, ctx, ref, item.title, allow_reminder=True)
        require(source.schedule == sid and source.state == item.placement_material_state_ref)
        profile = await native.profile(db, actor, ref)
    require(item.title == profile.title and len(item.title) <= 160)
    basis = (item, profile, source, lock, reminder)
    label = (
        (run.say("Evento", "Event") if c.event else run.say("Attività", "Activity"))
        + " "
        + literal(item.title)
        + " · "
        + interval(start, end)
    )
    if c.kind == "rename":
        require(c.value and c.value != item.title)
        step = run.check(
            c, ref, basis, run.say("Rinomina", "Rename") + " · " + label + " → " + literal(c.value)
        )
        if op:
            await native.rename(db, actor, ref, profile, c.value, op, event=c.event)
            await verify(run, ref, c.value, start, end)
        return step
    if c.kind in ("remind", "silence"):
        enabled = c.kind == "remind"
        lead = c.minutes if c.minutes is not None else (reminder.lead_minutes if reminder else 0)
        if enabled:
            require(not active or (reminder and reminder.lead_minutes != lead))
            slot = validate_clock(start, end, run.zone, run.now)
            require(
                slot.resolved_start_at
                and slot.resolved_start_at - timedelta(minutes=lead) > run.now
            )
        else:
            require(active)
        before = (
            str(reminder.lead_minutes) + " min"
            if reminder and active
            else run.say("disattivato", "off")
        )
        after = f"{lead} min" if enabled else run.say("disattivato", "off")
        step = run.check(
            c,
            ref,
            basis,
            label
            + run.say(" · Promemoria prima dell'inizio", " · Reminder before start")
            + f" · {before} → {after}",
        )
        if op:
            await reminders.configure(
                self_person_ref=actor,
                schedule_ref=sid,
                operation_id=op,
                expected_material_state_ref=reminder.material_state_ref if reminder else None,
                enabled=enabled,
                lead_minutes=lead,
                session=db,
            )
            new = await reminders.get(self_person_ref=actor, schedule_ref=sid)
            require(new and new.enabled == enabled and new.lead_minutes == lead)
        return step
    if active:
        raise RefusalError(
            "È presente un promemoria. Gestiscilo prima di procedere.",
            "Manage the active reminder first.",
        )
    if c.kind in ("remove", "delete"):
        hard = c.kind == "delete"
        fingerprint = await native.destruction(db, actor, ref, event=c.event) if hard else None
        note = (
            run.say(
                "Elimina definitivamente l'oggetto e i dati collegati. Non annullabile.",
                "Permanently delete the item and related data. Cannot be undone.",
            )
            if hard
            else run.say(
                "Togli solo dal calendario. Conserva l'oggetto.", "Unschedule only. Keep the item."
            )
        )
        step = run.check(c, ref, (basis, fingerprint), label + " · " + note, (start, end), sid)
        if op:
            if hard:
                require(fingerprint)
                await native.destruction(db, actor, ref, event=c.event, expected=fingerprint)
                if c.event:
                    require(await events.get_event(self_person_ref=actor, event_ref=ref) is None)
                else:
                    require(
                        await TemporalActivityApplication(run.factory).get_activity(
                            self_person_ref=actor, activity_ref=ref
                        )
                        is None
                    )
            else:
                await schedule.unschedule_schedule_in_session(
                    db,
                    self_person_ref=actor,
                    operation_id=op,
                    schedule_ref=sid,
                    expected_material_state_ref=item.placement_material_state_ref,
                )
            require(
                not any(getattr(x, "schedule_ref", None) == sid for x in await window(db, ctx, day))
            )
        return step
    require(c.kind in ("move", "resize"))
    target = (
        datetime.combine(c.target or day, time.min) + timedelta(minutes=c.minute)
        if c.minute is not None
        else start
    )
    finish = target + (timedelta(minutes=c.minutes) if c.minutes else end - start)
    require((target, finish) != (start, end))
    slot = await check_free(run, target, finish, sid)
    if source:
        await personal_plan.preflight(
            db,
            ctx,
            source,
            target,
            finish,
            ref,
        )
    step = run.check(
        c,
        ref,
        basis,
        run.say("Modifica", "Change") + " · " + label + " → " + interval(target, finish),
        (target, finish),
        sid,
        previous=(start, end),
    )
    if op:
        if source:
            await personal_plan.move(
                db, ctx, source, item.title, target, finish, UUID(op.split(":")[1])
            )
        else:
            placement: schedule.SchedulePlacement = slot
            if isinstance(item, cal.TimelineFloatingLocalEventItem):
                placement = schedule.FloatingLocalIntervalPlacement(target, finish)
            await schedule.revise_schedule_in_session(
                db,
                self_person_ref=actor,
                operation_id=op,
                schedule_ref=sid,
                expected_material_state_ref=item.placement_material_state_ref,
                placement=placement,
            )
        await verify(run, ref, item.title, target, finish)
    return step
