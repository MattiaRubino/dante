"""Week requests belong to the authenticated chat. Temporal owns schedule validity."""

import asyncio
from dataclasses import dataclass, replace
from datetime import timedelta
from hashlib import sha256
from time import monotonic
from typing import Literal
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict

from dante.modules.intelligence.application.change_intent import Change
from dante.modules.intelligence.application.criteria import Alternative, exact, order
from dante.modules.intelligence.application.week_intent import Request, parse
from dante.modules.temporal import application as cal
from dante.modules.temporal import availability, personal_plan
from dante.modules.temporal import week_solver as ws
from dante.modules.temporal.availability_guard import Root, lock_roots, read_root
from dante.modules.temporal.execution_window import recorded_sessions
from dante.platform.time import local_day_utc_bounds

from . import changes
from .change_basis import Bundle, Run, require, unique
from .preferences import literal
from .timeline_checks import RefusalError, busy, validate_clock, window

CONFIRM = {"confermo piano 1": 0, "confirm plan 1": 0, "confermo piano 2": 1, "confirm plan 2": 1}


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    starts: tuple[int | None, ...]
    bundle: Bundle


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    state: Literal["pending"] = "pending"
    stamp: str
    choices: tuple[Choice, ...]


@dataclass(frozen=True)
class Snapshot:
    request: Request
    week: ws.Week
    stamp: str
    release: UUID | None
    root: Root | None = None


def clock(n: int) -> str:
    return f"{n // 60:02d}:{n % 60:02d}"


async def snapshot(run: Run, request: Request) -> Snapshot:
    zone = ZoneInfo(run.zone)
    now = run.now.astimezone(zone)
    days = []
    root = await read_root(run.db, run.actor)
    evidence = []
    release = None
    origin = None
    duration = 0
    for d in range(request.days):
        day = request.first + timedelta(days=d)
        left, right = local_day_utc_bounds(day, run.zone)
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
        for item in request.items:
            if item.source != day:
                continue
            row = unique(
                [
                    x
                    for x in rows
                    if hasattr(x, "activity_ref") and x.title.casefold() == item.title.casefold()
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
            source = await personal_plan.inspect_source(
                run.db, run.ctx, row.activity_ref, row.title
            )
            require(
                source.schedule == row.schedule_ref
                and source.state == row.placement_material_state_ref
                and source.start.date() == day
            )
            validate_clock(source.start, source.end, run.zone, run.now)
            skip = release = source.schedule
            origin = d * ws.DAY + source.start.hour * 60 + source.start.minute
            duration = int((source.end - source.start).total_seconds() // 60)
            evidence.append([source.revision])
        occupied = tuple(busy(rows, day, run.zone, skip))
        if sum(b - a for a, b in ws.union(occupied)) > request.limit:
            raise RefusalError(
                f"Il {day} supera già il limite giornaliero. Verifica gli impegni esistenti.",
                f"Existing commitments already exceed the daily limit on {day}.",
            )
        days.append(ws.Day(request.window, occupied))
    jobs = [
        ws.Job(
            item.minutes or duration,
            priority=item.optional,
            prefer=item.prefer,
            only=item.only,
            original=origin if item.source else None,
            after=item.after,
            focused=item.focused,
            recovery=item.title.casefold() if item.recovery else "",
            allowed=tuple(range(item.due + 1)) if item.due is not None else None,
        )
        for item in request.items
    ]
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
        basis = ("week/conditional-v1", request.protected_move, stamp, week, release)
        stamp = sha256(repr(basis).encode()).hexdigest()
    return Snapshot(request, week, stamp, release, root)


async def protect_conditional_space(run: Run, snap: Snapshot) -> None:
    """Verify all days, including alternatives outside the selected destination.

    The optimizer uses the Home projection. The protected calendar must agree
    before its negative fixed-target result can be used to authorize a move.
    """
    target = snap.request.protected_move
    if target is None:
        return
    job = snap.week.jobs[target]
    if job.original is None or snap.release is None:
        raise personal_plan.ProtectedPlanError
    minute = timedelta(minutes=1)
    original_seen = False
    for offset, day in enumerate(snap.week.days):
        date = snap.request.first + timedelta(days=offset)
        proof = await availability.personal_day(run.db, run.ctx, date)
        if proof is None or proof.roots != (snap.root,):
            raise personal_plan.ProtectedPlanError
        left, right = local_day_utc_bounds(date, run.zone)
        occupied = []
        for block in proof.occupied:
            start = max(block.interval.start, left) - left
            end = min(block.interval.end, right) - left
            require(not start % minute and not end % minute)
            a, b = start // minute, end // minute
            if block.schedule == snap.release:
                require(
                    not original_seen
                    and offset * ws.DAY + a == job.original
                    and b - a == job.minutes
                )
                original_seen = True
            else:
                occupied.append((a, b))
        require(ws.union(tuple(occupied)) == ws.union(day.occupied))
    require(original_seen)


def commands(snap: Snapshot, option: ws.Option) -> tuple[Change, ...]:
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
                    minutes=item.minutes,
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


def verified_options(
    snap: Snapshot, options: tuple[ws.Option, ...], session: UUID, revision: int
) -> tuple[ws.Option, ...]:
    """Bind the owner order to this preview and verify its stated consequences.

    Current solver variants trade off different costs. No equivalence or
    display acknowledgement is inferred from a solver index or a confirmation.
    """
    if not options or len(options) > 2 or revision < 1:
        raise ValueError("invalid preview")
    by_ref = {}
    candidates = []
    for position, option in enumerate(options):
        checked = ws.audit(snap.week, option.starts)
        if checked != option or checked.covered != options[0].covered:
            raise ValueError("inconsistent plan")
        key = uuid5(session, repr((snap.stamp, revision, option.starts)))
        by_ref[key] = checked
        empty = sum(
            n == d.window[1] - d.window[0]
            for n, d in zip(checked.free, snap.week.days, strict=True)
        )
        costs = tuple(
            exact(n)
            for n in (checked.moves, checked.shift, checked.missed, max(checked.loads), -empty)
        )
        candidates.append(Alternative(key, None, costs, position))
    menu = order(tuple(candidates))
    return tuple(by_ref[item.ref] for item in menu.verified)


async def preview(run: Run, text: str, revision: int) -> tuple[str, Proposal | None]:
    try:
        req = parse(text, run.now.astimezone(ZoneInfo(run.zone)).date())
    except ValueError:
        return run.say(
            "Indica giorno iniziale, fascia e durate. Esempio: «Organizza da domani per 5 giorni dalle 9 alle 12: Inglese 45 minuti, Palestra 60 minuti». Nessuna modifica.",
            "Specify a start day, window and durations. Example: “Plan from tomorrow for 5 days from 9 to 12: English 45 minutes, Gym 60 minutes”. No changes.",
        ), None
    deadline = monotonic() + 8
    snap = await snapshot(run, req)

    # Bound both comparisons together, including time queued for a worker.
    def calculate() -> ws.Result:
        remaining = deadline - monotonic()
        if remaining <= 0:
            return ws.Result("timeout")
        if req.protected_move is not None:
            return ws.solve_if_needed(snap.week, req.protected_move, seconds=min(1.5, remaining))
        return ws.solve(snap.week, seconds=min(1.5, remaining))

    result = await asyncio.to_thread(calculate)
    # A writer may have committed while search ran without a lock.
    # Discard even a negative answer if the optimistic basis has changed.
    require(await read_root(run.db, run.actor) == snap.root)
    if result.status in {"optimal", "impossible"}:
        await protect_conditional_space(run, snap)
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
    options = verified_options(snap, result.options, run.ctx.principal.auth_session_ref, revision)
    for n, opt in enumerate(options, 1):
        steps = commands(snap, opt)
        parts.append(describe(run, snap, opt, n))
        release = snap.release if steps and steps[0].kind == "move" else None
        bundle = await changes.preview(replace(run, releasing=release), steps, revision)
        choices.append(Choice(starts=opt.starts, bundle=bundle))
        if steps and not req.simulate:
            prompts.append(run.say(f"«Confermo piano {n}»", f"“Confirm plan {n}”"))
    require(await read_root(run.db, run.actor) == snap.root)
    if monotonic() > deadline:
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
    return "\n\n".join(parts), Proposal(stamp=snap.stamp, choices=tuple(choices))


async def confirm(
    run: Run, proposal: Proposal, question: str, index: int, revision: int, turn: UUID
) -> tuple[str, Bundle]:
    require(0 <= index < len(proposal.choices))
    choice = proposal.choices[index]
    bundle = choice.bundle
    require(
        bool(bundle.steps)
        and bundle.owner == run.ctx.principal.account_ref
        and bundle.actor == run.actor
        and bundle.session == run.ctx.principal.auth_session_ref
        and bundle.zone == run.zone
        and bundle.revision == revision - 1
        and bundle.state == "pending"
    )
    req = parse(question, run.now.astimezone(ZoneInfo(run.zone)).date())
    require(not req.simulate)
    target = req.protected_move
    if target is not None:
        # Never run CP-SAT under the availability lock. Reprove the condition
        # before locking, then compare the entire protected basis below.
        candidate = await snapshot(run, req)
        if candidate.stamp != proposal.stamp:
            raise RefusalError(
                "Il calendario è cambiato. Chiedi una nuova anteprima.",
                "The calendar changed. Request a fresh preview.",
            )
        witness = ws.audit(candidate.week, choice.starts)
        if witness.starts[target] != candidate.week.jobs[target].original:
            deadline = monotonic() + 1.5

            def recheck() -> bool:
                remaining = deadline - monotonic()
                if remaining <= 0:
                    return False
                return (
                    ws.necessity(
                        candidate.week, witness, target, complete=True, seconds=remaining
                    )
                    == "necessary"
                )

            require(await asyncio.to_thread(recheck))
    await lock_roots(run.db, run.actor)
    snap = await snapshot(run, req)
    if proposal.stamp != snap.stamp:
        raise RefusalError(
            "Il calendario è cambiato. Chiedi una nuova anteprima.",
            "The calendar changed. Request a fresh preview.",
        )
    await protect_conditional_space(run, snap)
    # Verify the exact selected slots. A fresh optimization could silently replace them.
    option = ws.audit(snap.week, choice.starts)
    selected = commands(snap, option)
    require(len(selected) == len(bundle.steps))
    for command, step in zip(selected, bundle.steps, strict=True):
        require(
            command.title.casefold() == step.change.title.casefold()
            and command.model_copy(update={"title": step.change.title}) == step.change
        )
    result = await changes.commit(run, bundle, turn)
    return run.say(
        f"Timeline aggiornata · Piano {index + 1}", f"Timeline updated · Plan {index + 1}"
    ) + "\n\n" + changes.details(result), result
