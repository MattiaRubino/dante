"""Synthetic owner proofs for availability and conditional notification. No clock or IO."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from itertools import permutations
from typing import cast
from uuid import uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.chat.contracts import Interval, ReadPart, WatchPart
from dante.modules.chat.projection import present
from dante.modules.intelligence.application.turn_graph import prepare
from dante.modules.intelligence.application.turn_policy import Scope, partition
from dante.modules.intelligence.application.turn_results import (
    Access,
    Context,
    Observation,
    Receipt,
    WatchState,
    compose,
    plan_context,
    reconcile,
    register_read,
)
from dante.modules.intelligence.contracts.context import (
    ContextResourceConstraints,
    InformationNeedStatus,
)

NOW = datetime(2027, 1, 14, 11, tzinfo=UTC)
LATER = NOW + timedelta(minutes=1)
QUERY = "Controlla se oggi tra le 15 e le 18 ho 45 minuti consecutivi."
REQUEST = (
    QUERY
    + " Se ora non ci sono, ricontrolla e pubblica un solo avviso in Notifiche prima delle 14. Non spostare niente."
)
SLOT = NOW.replace(hour=14, minute=30)
A = tuple((NOW.replace(hour=h), NOW.replace(hour=h, minute=30)) for h in (14, 15, 16))
B = ((SLOT, SLOT + timedelta(minutes=45)),)


def fixture(
    text: str = REQUEST, locale: str = "it", cadence: int | None = 15, *, accepted: datetime = NOW
) -> tuple[Context, Access, Observation]:
    t = prepare(
        text,
        request=uuid7(),
        owner=uuid7(),
        branch=uuid7(),
        revision=1,
        accepted=accepted,
        zone="Europe/Rome",
        locale=locale,
    )
    ctx = plan_context(
        partition(t, Scope(cadence, True, True)),
        uuid7(),
        ContextResourceConstraints(3, 4096, 4096, 0),
    )
    access = Access(ctx.plan.work_id, 1, t.owner, t.branch, uuid7(), True, True, True)
    call = register_read(ctx, uuid7(), uuid7(), access.basis)
    return (
        ctx,
        access,
        Observation(
            call, uuid7(), accepted, accepted.astimezone(UTC) + timedelta(minutes=1), True, A
        ),
    )


def active(ctx: Context) -> Receipt:
    ref = uuid7()
    state = WatchState(ref, 1, "ACTIVE", NOW.replace(hour=13), 15, NOW, LATER, "private_panel", 1)
    return Receipt(
        ctx.plan.work_id,
        1,
        ctx.decision.graph.parts[1].ref,
        ctx.decision.graph.intake.owner,
        NOW,
        "ACCEPTED",
        ref,
        state,
    )


@pytest.mark.parametrize("locale", ["it", "en"])
def test_disjoint_half_hours_cannot_be_added_and_only_verified_state_allows_a_promise(
    locale: str,
) -> None:
    ctx, access, r = fixture(locale=locale)
    assert ctx.plan.protected_need_ids == tuple(n.need_id for n in ctx.needs)
    assert r.call.query.conditional_request is None
    (match,) = reconcile((r.call,), (r,))
    shown = present(ctx, access, NOW, match, active(ctx))
    assert shown
    read, watch = shown.parts
    assert isinstance(read, ReadPart)
    assert read.result == "NO_WINDOW"
    assert isinstance(watch, WatchPart)
    assert watch.current
    assert watch.current.state == "ACTIVE"
    assert watch.admission == "ACCEPTED"
    assert ("every 15 minutes" if locale == "en" else "ogni 15 minuti") in shown.text
    assert "14:00" in shown.text
    assert ("Notifications" if locale == "en" else "Notifiche") in shown.text
    assert str(access.owner) not in repr(shown)
    withheld = present(ctx, replace(access, panel=False), NOW, match, active(ctx))
    assert withheld
    assert withheld.parts == (read,)
    assert "14:00" not in withheld.text
    assert present(ctx, replace(access, visible=False), NOW, match, active(ctx)) is None
    assert present(ctx, replace(access, revision=2), NOW, match) is None
    assert present(ctx, replace(access, branch=uuid7()), NOW, match) is None
    denied = present(ctx, replace(access, calendar=False), NOW, match)
    assert denied
    assert isinstance(denied.parts[0], ReadPart)
    assert denied.parts[0].result == "DENIED"
    assert "45" not in denied.text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (REQUEST, "CONDITION_FALSE"),
        (REQUEST.replace(" prima delle 14", ""), "CONDITION_FALSE"),
        (REQUEST.replace("Se ora", "Se domani"), "UNRESOLVED"),
        (REQUEST + " Ma non attivare alcun avviso.", "NOT_REQUESTED"),
        (QUERY, "NOT_REQUESTED"),
    ],
)
def test_window_condition_and_retraction(text: str, expected: str) -> None:
    ctx, access, r = fixture(text)
    split = SLOT + timedelta(minutes=20)
    (match,) = reconcile((r.call,), (replace(r, free=((SLOT, split), (split, B[0][1]))),))
    result = compose(ctx, access, NOW, match)
    assert result
    assert result.admission == expected
    shown = present(ctx, access, NOW, match)
    assert shown
    assert "15:30-16:15" in shown.text
    assert "Fino a che ora" not in shown.text
    assert len(shown.parts) == (1 if text == QUERY else 2)


def test_same_words_preserve_independent_read_and_minimal_question() -> None:
    for text, cadence, reason in [
        (REQUEST.replace(" prima delle 14", ""), 15, "deadline"),
        (REQUEST, None, "observation"),
        (REQUEST, 15, "conditional"),
    ]:
        ctx, access, r = fixture(text, cadence=cadence)
        (match,) = reconcile((r.call,), (r,))
        result = compose(ctx, access, NOW, match)
        assert result
        assert result.reading
        assert result.reading.result == "NO_WINDOW"
        assert result.admission == "UNRESOLVED"
        assert result.reason == reason
        assert result.current is None


def test_reconcile_by_reference_quarantine_unrelated_attempts_and_conflicts() -> None:
    one, a, r = fixture()
    two, b, s = fixture()
    s = replace(s, free=B)
    calls = (r.call, s.call)
    normal = reconcile(calls, (r, s))
    assert reconcile(calls, (s, s, replace(r, call=replace(r.call, revision=2)), r, r)) == normal
    assert normal[0].proof == r
    assert normal[1].proof == s
    for bad in [calls[:1] * 2, (r.call, replace(s.call, operation=r.call.operation))]:
        with pytest.raises(ValueError, match="duplicate_call"):
            reconcile(bad, ())
    assert all(
        m.status is InformationNeedStatus.CONFLICTED
        for m in reconcile(calls, (r, replace(s, result_ref=r.result_ref)))
    )
    conflict, ok = reconcile(calls, (s, r, replace(r, free=B)))
    assert conflict.status is InformationNeedStatus.CONFLICTED
    assert ok == normal[1]
    stale = compose(one, a, NOW, ok)
    assert stale
    assert stale.reading
    assert stale.reading.status is InformationNeedStatus.STALE
    assert compose(two, b, NOW, ok) != stale


def test_shared_results_conflict_independently_of_reply_order() -> None:
    first, second, third, other = (fixture()[2] for _ in range(4))
    calls = (third.call, other.call, second.call, first.call)
    replies = (
        first,
        replace(first, result_ref=second.result_ref),
        second,
        replace(second, result_ref=third.result_ref),
        third,
    )
    stale = replace(first, call=replace(first.call, revision=2), result_ref=other.result_ref)
    for order in permutations(replies):
        matches = reconcile(calls, (stale, *order, other, other))
        assert tuple(m.call for m in matches) == calls
        assert matches[1].proof == other
        for match in (matches[0], matches[2], matches[3]):
            assert match.status is InformationNeedStatus.CONFLICTED
            assert match.proof is None


def test_reconcile_requires_exact_query_even_when_clock_or_revision_compares_equal() -> None:
    ctx, access, reply = fixture()
    call = reply.call
    repeated = datetime(2027, 10, 31, 2, 15, tzinfo=ZoneInfo("Europe/Rome"))
    later = repeated.replace(fold=1)
    for first, second in (
        (replace(call.query, window_start=repeated), replace(call.query, window_start=later)),
        (replace(call.query, window_end=repeated), replace(call.query, window_end=later)),
    ):
        expected = replace(call, query=first)
        wrong = replace(call, query=second)
        (missing,) = reconcile((expected,), (replace(reply, call=wrong),))
        assert missing.status is InformationNeedStatus.MISSING
        assert missing.proof is None
    for other in (
        replace(call, revision=True),
        replace(call, query=replace(call.query, duration_minutes=cast(int, 45.0))),
    ):
        forged = replace(reply, call=other)
        (match,) = reconcile((call,), (reply,))
        (missing,) = reconcile((call,), (forged,))
        assert missing.status is InformationNeedStatus.MISSING
        for stale in (replace(match, proof=forged), replace(match, call=other, proof=forged)):
            result = compose(ctx, access, NOW, stale)
            assert result
            assert result.reading
            assert result.reading.result == "UNKNOWN"


def test_compose_requires_explicit_access_and_typed_receipt_proofs() -> None:
    ctx, access, reply = fixture()
    (match,) = reconcile((reply.call,), (reply,))
    receipt = active(ctx)
    assert receipt.current
    for stale in (replace(access, revision=True), replace(access, visible=cast(bool, 1))):
        assert compose(ctx, stale, NOW, match, receipt) is None
    hidden = compose(ctx, replace(access, panel=cast(bool, 1)), NOW, match, receipt)
    assert hidden
    assert hidden.reading
    assert hidden.reason == "withheld"
    assert hidden.current is None
    denied = compose(ctx, replace(access, calendar=cast(bool, 1)), NOW, match, receipt)
    assert denied
    assert denied.reading
    assert denied.reading.result == "DENIED"
    assert denied.current == receipt.current
    for stale_receipt in (
        replace(receipt, revision=True),
        replace(receipt, outcome="REFUSED"),
    ):
        result = compose(ctx, access, NOW, match, stale_receipt)
        assert result
        assert result.admission == "OUTCOME_UNKNOWN"
        assert result.current is None
    for state in (
        replace(receipt.current, revision=True),
        replace(receipt.current, status="EXPIRED"),
        replace(receipt.current, status="STOPPED", revision=2, surface="external"),
        replace(receipt.current, status="PUBLISHED", max_publications=True),
    ):
        result = compose(ctx, access, NOW, match, replace(receipt, current=state))
        assert result
        assert result.admission == "ACCEPTED"
        assert result.current is None


@pytest.mark.parametrize(
    ("complete", "has_window", "admission"),
    [(True, True, "CONDITION_FALSE"), (True, False, "REFUSED"), (False, False, "UNRESOLVED")],
)
def test_missing_monitoring_profile_does_not_assert_a_decisive_denial(
    complete: bool, has_window: bool, admission: str
) -> None:
    ctx, access, _ = fixture()
    unavailable = plan_context(
        partition(ctx.decision.graph.intake, Scope(None, True, None)),
        uuid7(),
        ctx.plan.resource_constraints,
    )
    access = replace(access, work=unavailable.plan.work_id)
    call = register_read(unavailable, uuid7(), uuid7(), access.basis)
    observation = Observation(call, uuid7(), NOW, LATER, complete, B if has_window else A)
    (match,) = reconcile((call,), (observation,))
    result = compose(unavailable, access, NOW, match)
    assert result
    assert result.admission == admission
    assert result.current is None


def test_decisive_denial_precedes_fresh_condition_without_losing_independent_read() -> None:
    ctx, access, _ = fixture()
    blocked = plan_context(
        partition(ctx.decision.graph.intake, Scope(15, True, False)),
        uuid7(),
        ctx.plan.resource_constraints,
    )
    access = replace(access, work=blocked.plan.work_id)
    call = register_read(blocked, uuid7(), uuid7(), access.basis)
    for complete, free, expected in (
        (True, B, "WINDOW"),
        (True, A, "NO_WINDOW"),
        (False, A, "UNKNOWN"),
    ):
        (match,) = reconcile((call,), (Observation(call, uuid7(), NOW, LATER, complete, free),))
        result = compose(blocked, access, NOW, match)
        assert result
        assert result.reading
        assert result.reading.result == expected
        assert result.admission == "REFUSED"
        assert result.current is None


def test_duplicate_snapshot_must_mean_the_same_instant_and_completeness() -> None:
    _, _, reply = fixture()
    first = datetime(2027, 10, 31, 2, 15, tzinfo=ZoneInfo("Europe/Rome"))
    second = first.replace(fold=1)
    reply = replace(reply, observed=first, expires=second, free=((first, second),))
    for other in (
        replace(reply, observed=second),
        replace(reply, expires=first),
        replace(reply, free=((second, second),)),
        replace(reply, free=((first, first),)),
        replace(reply, complete=cast(bool, 1)),  # malformed owner flag equal to True
    ):
        for order in permutations((reply, other)):
            (match,) = reconcile((reply.call,), order)
            assert match.status is InformationNeedStatus.CONFLICTED
            assert match.proof is None


@pytest.mark.parametrize("locale", ["it", "en"])
def test_repeated_hour_checks_read_and_receipt_by_elapsed_time(locale: str) -> None:
    before = datetime(2027, 10, 31, 2, 50, tzinfo=ZoneInfo("Europe/Rome"))
    after = before.replace(minute=10, fold=1)
    expires = after.replace(minute=20)
    text = (
        REQUEST
        if locale == "it"
        else (
            "Check if I have 45 consecutive minutes today between 3 pm and 6 pm. "
            "If none now, recheck and publish one alert in notifications before 2 pm."
        )
    )
    ctx, access, reply = fixture(text, locale, accepted=before)
    call = reply.call
    reply = replace(reply, free=(), expires=expires)
    (match,) = reconcile((call,), (reply,))
    admission = active(ctx)
    assert admission.current
    assert ctx.decision.intent
    assert ctx.decision.intent.conditional_request
    state = replace(
        admission.current,
        as_of=after,
        expires=expires,
        deadline=ctx.decision.intent.conditional_request.publish_before,
    )
    receipt = replace(admission, received=before, current=state)
    result = compose(ctx, access, after, match, receipt)
    assert result
    assert result.reading
    assert result.reading.result == "NO_WINDOW"
    assert result.current == state
    for stale in (before.replace(minute=55), after):
        expired = replace(reply, expires=stale)
        (old,) = reconcile((call,), (expired,))
        history = compose(
            ctx, access, after, old, replace(receipt, current=replace(state, expires=stale))
        )
        assert history
        assert history.reading
        assert history.reading.result == "UNKNOWN"
        assert history.current is None
        assert history.reason == "history_only"
    early = replace(receipt, received=after.replace(minute=30))
    uncertain = compose(ctx, access, after, match, early)
    assert uncertain
    assert uncertain.admission == "OUTCOME_UNKNOWN"
    assert compose(ctx, access, after.replace(fold=0), match) is None


@pytest.mark.parametrize("locale", ["it", "en"])
@pytest.mark.parametrize(
    ("month", "day", "hour", "minute", "offsets"),
    [
        (10, 31, 0, 40, ("+0200", "+0100")),
        (10, 31, 0, 5, ("+0200", "+0200")),
        (10, 31, 1, 5, ("+0100", "+0100")),
        (3, 28, 0, 40, ("+0100", "+0200")),
    ],
)
def test_calendar_window_preserves_elapsed_time_at_clock_changes(
    locale: str, month: int, day: int, hour: int, minute: int, offsets: tuple[str, str]
) -> None:
    start = datetime(2027, month, day, hour, minute, tzinfo=UTC)
    end = start + timedelta(minutes=45)
    accepted = start.replace(hour=0, minute=0)
    ctx, access, reply = fixture(
        "Controlla se oggi tra le 1 e le 5 ho 45 minuti consecutivi."
        if locale == "it"
        else "Check if I have 45 consecutive minutes today between 1 am and 5 am.",
        locale,
        accepted=accepted,
    )
    reply = replace(reply, free=((start, end),))
    (match,) = reconcile((reply.call,), (reply,))
    response = present(ctx, access, accepted, match)
    assert response
    (part,) = response.parts
    assert isinstance(part, ReadPart)
    assert part.window
    assert part.window.start.astimezone(UTC) == start
    assert part.window.end.astimezone(UTC) == end
    assert [s for s in response.text.split() if s.startswith("+")] == list(offsets)
    restored = Interval.model_validate_json(part.window.model_dump_json())
    assert restored.end.astimezone(UTC) - restored.start.astimezone(UTC) == timedelta(minutes=45)
    with pytest.raises(ValueError, match="Invalid availability interval"):
        Interval(start=part.window.end, end=part.window.start, zone=part.window.zone)


def test_unknown_is_not_absence_on_partial_expired_or_inconsistent_snapshot() -> None:
    ctx, access, r = fixture()
    for replies in [
        (),
        (replace(r, free=(), complete=False),),
        (replace(r, expires=NOW),),
        (replace(r, free=(*B, *B)),),
        (replace(r, free=(*A, *B)),),
        (replace(r, free=((NOW, LATER),)),),
        (replace(r, call=replace(r.call, revision=2)),),
        (r, replace(r, free=B)),
    ]:
        (match,) = reconcile((r.call,), replies)
        result = compose(ctx, access, NOW, match)
        assert result
        assert result.reading
        assert result.reading.result == "UNKNOWN"
        assert result.admission == "UNRESOLVED"
    (match,) = reconcile((r.call,), (r,))
    changed = present(ctx, replace(access, basis=uuid7()), NOW, match)
    assert changed
    assert "45" not in changed.text
    assert "Non riesco" in changed.text


def test_history_precedes_current_calendar_and_cannot_fabricate_current_status() -> None:
    ctx, access, r = fixture()
    (match,) = reconcile((r.call,), (replace(r, free=B),))
    receipt = active(ctx)
    state = receipt.current
    assert state
    for pending in [
        replace(receipt, outcome="OUTCOME_UNKNOWN"),
        replace(receipt, part=uuid7()),
        replace(receipt, owner=uuid7()),
    ]:
        result = compose(ctx, access, NOW, match, pending)
        assert result
        assert result.admission == "OUTCOME_UNKNOWN"
        assert result.current is None
    for invalid in [
        None,
        replace(state, ref=uuid7()),
        replace(state, cadence_minutes=10),
        replace(state, deadline=NOW),
        replace(state, surface="email"),
        replace(state, expires=NOW),
        replace(state, max_publications=2),
    ]:
        shown = present(ctx, access, NOW, match, replace(receipt, current=invalid))
        assert shown
        assert isinstance(shown.parts[1], WatchPart)
        assert shown.parts[1].admission == "ACCEPTED"
        assert shown.parts[1].current is None
        assert "Ricontrollerò" not in shown.text
    stopped = present(
        ctx,
        access,
        NOW,
        match,
        replace(receipt, current=replace(state, status="STOPPED", revision=2)),
    )
    assert stopped
    assert "ora è fermo" in stopped.text
    assert "15:30-16:15" in stopped.text
    assert isinstance(stopped.parts[1], WatchPart)
    assert stopped.parts[1].admission == "ACCEPTED"
    assert stopped.parts[1].current
    assert stopped.parts[1].current.state == "STOPPED"
    refused = present(
        ctx, access, NOW, None, replace(receipt, outcome="REFUSED", current=None, ref=None)
    )
    assert refused
    assert "rifiutata" in refused.text
    assert "45" not in refused.text


@pytest.mark.parametrize("locale", ["it", "en"])
def test_disclosure_is_independent_of_admission_recovery(locale: str) -> None:
    ctx, access, evidence = fixture(locale=locale)
    (match,) = reconcile((evidence.call,), (evidence,))
    accepted = active(ctx)
    assert accepted.current
    # Neither a lost acknowledgement nor an answer about the wrong revision
    # may claim that an accepted watch is currently running.
    for uncertain in (replace(accepted, outcome="OUTCOME_UNKNOWN"), replace(accepted, revision=2)):
        shown = present(ctx, access, NOW, match, uncertain)
        assert shown
        read, watch = shown.parts
        assert isinstance(read, ReadPart)
        assert read.result == "NO_WINDOW"
        assert isinstance(watch, WatchPart)
        assert watch.admission == "OUTCOME_UNKNOWN"
        assert watch.current is None
        assert shown.text.endswith(
            "I cannot yet confirm activation."
            if locale == "en"
            else "Non ho ancora conferma dell'attivazione."
        )
    stopped = replace(accepted, current=replace(accepted.current, status="STOPPED", revision=2))
    recovered = present(ctx, access, NOW, match, stopped)
    assert recovered
    status = recovered.parts[1]
    assert isinstance(status, WatchPart)
    assert status.admission == "ACCEPTED"
    assert status.current
    assert status.current.state == "STOPPED"
    assert status.current.ref == accepted.ref
    assert recovered.text.endswith(
        "Monitoring was activated and is now stopped."
        if locale == "en"
        else "Il controllo era stato attivato e ora è fermo."
    )
    assert present(ctx, replace(access, visible=False), NOW, match, stopped) is None
    private = present(ctx, replace(access, panel=False), NOW, match, stopped)
    assert private
    assert private.parts == (read,)
    assert str(accepted.ref) not in private.text
    assert "STOPPED" not in private.text
    assert "fermo" not in private.text
    assert "stopped" not in private.text


@pytest.mark.parametrize("locale", ["it", "en"])
def test_unresolved_observation_profile_preserves_only_the_independent_read(locale: str) -> None:
    ctx, access, evidence = fixture(locale=locale, cadence=None)
    (match,) = reconcile((evidence.call,), (evidence,))
    shown = present(ctx, access, NOW, match)
    assert shown
    read, watch = shown.parts
    assert isinstance(read, ReadPart)
    assert read.result == "NO_WINDOW"
    assert isinstance(watch, WatchPart)
    assert watch.current is None
    assert watch.admission == "UNRESOLVED"
    assert ctx.decision.intent
    assert ctx.decision.intent.conditional_request is None
    assert shown.text.endswith(
        "Would you like an alert on detection or a final summary?"
        if locale == "en"
        else "Vuoi un avviso al rilevamento o un riepilogo finale?"
    )
    assert "14:00" not in shown.text


def test_incomplete_read_without_conditional_branch_and_context_limits() -> None:
    ctx, access, r = fixture(QUERY)
    for limits, reply in [
        (ctx.plan.resource_constraints, replace(r, complete=False, free=())),
        (ContextResourceConstraints(3, 1, 1, 0), r),
    ]:
        bounded = replace(ctx, plan=replace(ctx.plan, resource_constraints=limits))
        (match,) = reconcile((r.call,), (reply,))
        result = compose(bounded, access, NOW, match)
        assert result
        assert result.reading
        assert result.reading.result == "UNKNOWN"
        assert result.admission == "NOT_REQUESTED"
        assert result.current is None


@pytest.mark.parametrize("locale", ["it", "en"])
@pytest.mark.parametrize("cadence", [None, 15])
@pytest.mark.parametrize("conditional", [False, True])
@pytest.mark.parametrize("reverse", [False, True])
def test_delivery_choice_is_independent_of_cadence_and_window(
    locale: str, cadence: int | None, conditional: bool, reverse: bool
) -> None:
    en = locale == "en"
    query = (
        "Check if I have 45 consecutive minutes today between 3 pm and 6 pm" if en else QUERY[:-1]
    )
    trigger = "If none now, " if en else "Se ora non ci sono, "
    detection = "notify me when a slot opens" if en else "avvisami quando si libera uno spazio"
    summary = "send me a final summary" if en else "mandami un riepilogo finale"
    choices = (summary, detection) if reverse else (detection, summary)
    request = (trigger if conditional else "") + (" or " if en else " oppure ").join(choices)
    question = (
        "Would you like an alert on detection or a final summary?"
        if en
        else "Vuoi un avviso al rilevamento o un riepilogo finale?"
    )
    for separator in (". ", "; ", ", ", "\n"):
        ctx, access, evidence = fixture(query + separator + request + "?", locale, cadence)
        assert ctx.decision.intent
        assert ctx.decision.intent.conditional_request is None
        assert ctx.decision.cadence_minutes is None
        assert ctx.decision.condition_known is conditional
        for free in (A, B):
            (match,) = reconcile((evidence.call,), (replace(evidence, free=free),))
            result = present(ctx, access, NOW, match)
            assert result
            read, watch = result.parts
            assert isinstance(read, ReadPart)
            assert read.result == ("WINDOW" if free == B else "NO_WINDOW")
            assert isinstance(watch, WatchPart)
            assert watch.current is None
            if conditional and free == B:
                assert watch.admission == "CONDITION_FALSE"
                assert question not in result.text
            else:
                assert watch.admission == "UNRESOLVED"
                assert result.text.endswith(question)
            hidden = present(ctx, replace(access, panel=False), NOW, match)
            assert hidden
            assert hidden.parts == (read,)
            assert question not in hidden.text
        (missing,) = reconcile((evidence.call,), (replace(evidence, complete=False, free=()),))
        partial = present(ctx, access, NOW, missing)
        assert partial
        assert question not in partial.text


@pytest.mark.parametrize(("month", "day", "hours"), [(3, 21, 167), (10, 24, 169)])
def test_weekly_slot_is_elapsed_time_across_both_clock_changes(
    month: int, day: int, hours: int
) -> None:
    when = datetime(2027, month, day, 9, tzinfo=UTC)
    ctx, access, observation = fixture("Find me two hours next week.", "en", accepted=when)
    zone = ZoneInfo("Europe/Rome")
    query = observation.call.query
    assert query.window_end.astimezone(UTC) - query.window_start.astimezone(UTC) == timedelta(
        hours=hours
    )
    before_change = datetime(2027, month, day + 7, 1, 30, tzinfo=zone).astimezone(UTC)
    span = (before_change, before_change + timedelta(hours=2))
    report = replace(observation, free=(span,))
    (match,) = reconcile((report.call,), (report,))
    shown = present(ctx, access, when, match)
    assert shown
    (reading,) = shown.parts
    assert isinstance(reading, ReadPart)
    assert reading.window
    assert reading.window.start.astimezone(UTC) == span[0]
    assert reading.window.end.astimezone(UTC) == span[1]
    assert "+0100" in shown.text
    assert "+0200" in shown.text


def test_weekly_search_drops_elapsed_time_and_never_joins_disjoint_free_ranges() -> None:
    ctx, access, observation = fixture("Trovami due ore questa settimana")
    when = NOW + timedelta(minutes=5, seconds=3)
    after = NOW + timedelta(minutes=6)
    first_end = NOW + timedelta(hours=2)
    second = first_end + timedelta(seconds=2)
    for extra in (0, 1):
        end = NOW + timedelta(hours=4, minutes=extra)
        report = replace(
            observation,
            observed=when,
            expires=when + timedelta(minutes=1),
            free=((NOW, first_end), (second, end)),
        )
        (match,) = reconcile((report.call,), (report,))
        shown = present(ctx, access, when, match)
        assert shown
        (reading,) = shown.parts
        assert isinstance(reading, ReadPart)
        if extra:
            assert reading.window
            assert reading.window.start.astimezone(UTC) == first_end + timedelta(minutes=1)
            assert reading.window.end.astimezone(UTC) == end
        else:
            assert reading.result == "NO_WINDOW"
    report = replace(report, free=((NOW, end),))
    (match,) = reconcile((report.call,), (report,))
    shown = present(ctx, access, when, match)
    assert shown
    (reading,) = shown.parts
    assert isinstance(reading, ReadPart)
    assert reading.window
    assert reading.window.start.astimezone(UTC) == after


def test_subminute_only_fit_cannot_be_reported_as_impossible_or_start_before_free_time() -> None:
    ctx, access, observation = fixture("Find me an hour this week.", "en")
    start = NOW + timedelta(hours=4, seconds=17)
    end = start + timedelta(hours=1)
    report = replace(observation, free=((start, end),))
    (match,) = reconcile((report.call,), (report,))
    shown = present(ctx, access, NOW, match)
    assert shown
    (reading,) = shown.parts
    assert isinstance(reading, ReadPart)
    assert reading.result == "UNKNOWN"
    assert not reading.window
