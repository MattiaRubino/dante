"""Only independent, simultaneous, counterbalanced comparisons may break a tie."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from uuid import UUID, uuid7

import pytest

from dante.modules.intelligence.application.adaptation_review import compare
from dante.modules.intelligence.application.choices import (
    Cause,
    Comparison,
    Episode,
    Frontier,
    Policy,
    Ranking,
    independent,
    rank_tie,
    vote,
)
from dante.modules.intelligence.application.criteria import (
    Alternative,
    Equivalence,
    apply_period,
    exact,
)
from dante.modules.intelligence.application.estimates import (
    Cohort,
    Guidance,
    Observation,
    Span,
    State,
    estimate,
)
from dante.modules.intelligence.application.evidence import EvidenceBundle, SourceSlice
from dante.modules.intelligence.application.turn_graph import DisplayAck, PresentedView
from dante.modules.intelligence.contracts.context import InformationGuarantee as Guarantee

NOW = datetime(2026, 1, 15, tzinfo=UTC)
DAY = timedelta(days=1)
Q = Comparison(uuid7(), uuid7(), uuid7(), uuid7(), uuid7(), ("am", "pm"))
P = Policy(
    uuid7(), Q, Span(NOW - 10 * DAY, NOW + 10 * DAY), 12 * DAY, 4, 2, Fraction(1, 4), qualified=True
)
LIVE = Frontier(Q, uuid7(), P.revision, 1, True, NOW - 15 * DAY)
SIG = Equivalence(uuid7(), Q.method, Fraction(40), "minutes", uuid7(), uuid7(), uuid7(), uuid7())
A = Alternative(uuid7(), SIG, (exact(0), exact(40)), 1, "am")
B = replace(A, ref=uuid7(), neutral=2, feature="pm")
NEUTRAL = (A.ref, B.ref)


def episode(
    period: UUID, first: bool, chosen: Alternative = B, at: datetime = NOW - DAY
) -> Episode:
    decision = uuid7()
    shown = NEUTRAL if first else NEUTRAL[::-1]
    view = PresentedView(
        uuid7(), uuid7(), Q.subject, uuid7(), decision, uuid7(), 3, uuid7(), at + DAY, shown
    )
    return Episode(
        decision,
        1,
        uuid7(),
        Q,
        Q.subject,
        period,
        at,
        at,
        Cause.MANUAL,
        view,
        (DisplayAck(view, shown),),
        view.basis,
        uuid7(),
        (A, B),
        frozenset(shown),
        chosen.ref,
        True,
    )


def history() -> tuple[Episode, ...]:
    return tuple(episode(p, first) for p in (uuid7(), uuid7(), uuid7()) for first in (True, False))


def rank(rows: tuple[Episode, ...], live: Frontier = LIVE) -> Ranking:
    return rank_tie((B, A), Q, NOW, P, live, lambda: rows)


@pytest.mark.parametrize("cause", [c for c in Cause if c != Cause.MANUAL])
def test_forced_automatic_or_suggested_choices_cannot_vote(cause: Cause) -> None:
    rows = tuple(replace(r, cause=cause) for r in history())
    assert not rank(rows).support
    assert rank(rows).ordered == NEUTRAL


def test_eight_recordings_at_nineteen_out_of_ten_forced_offers_never_vote() -> None:
    group = Cohort(
        Q.subject, uuid7(), Q.method, uuid7(), uuid7(), "Europe/Rome", Span(NOW - 11 * DAY, NOW)
    )
    offers = []
    sessions = []
    for i in range(10):
        start = NOW - (10 - i) * DAY + timedelta(hours=18)
        forced = replace(
            episode(uuid7(), True, at=start), cause=Cause.FORCED, feasible=frozenset({B.ref})
        )
        offers.append(forced)
        segments = (Span(start, start + timedelta(minutes=45)),) if i < 8 else ()
        sessions.append(
            Observation(
                forced.root,
                1,
                group,
                start,
                NOW,
                State.COMPLETE if segments else State.NOT_PERFORMED,
                "owner",
                (forced.decision,),
                segments,
                segments,
            )
        )
    source = SourceSlice(uuid7(), b"set", Guarantee.EXACT, Guarantee.EXACT, True, allow_count=True)
    ids = frozenset(s.ref for s in sessions)
    population = EvidenceBundle(group.revision, (source,), ids, frozenset(), ids, frozenset())
    result = estimate(group, NOW, tuple(sessions), population=population)
    assert result.coverage == 1
    assert result.completions == (8, 8)
    assert result.resolved == 10
    assert result.typical == 45
    assert not rank(tuple(offers)).support
    assert rank(tuple(offers)).ordered == NEUTRAL
    # Both options were feasible and seen in both orders. Confirming the
    # programme default still cannot turn the recorded practice into a vote.
    manual = tuple(
        replace(h, root=o.root) for o, h in zip(offers, (*history(), *history()[:4]), strict=True)
    )
    assert rank(manual).ordered == NEUTRAL[::-1]
    preset = tuple(replace(o, default=B.ref) for o in manual)
    assert not rank(preset).support
    assert rank(preset).ordered == NEUTRAL
    assert estimate(group, NOW, tuple(sessions), population=population) == result
    assert not estimate(
        group, NOW, tuple(sessions), population=replace(population, sources=())
    ).coverage


def test_automatic_offer_followed_by_forced_choice_still_has_no_vote() -> None:
    automatic = replace(history()[0], cause=Cause.AUTOMATIC)
    forced = replace(
        automatic, revision=2, cause=Cause.FORCED, received=NOW, feasible=frozenset({B.ref})
    )
    assert not independent((automatic, forced, automatic), LIVE, NOW, P.history)
    assert not vote(forced)


def test_generated_unseen_or_infeasible_alternatives_do_not_lose() -> None:
    r = history()[0]
    assert vote(r)
    for change in (
        replace(r, acknowledgements=()),
        replace(r, acknowledgements=(DisplayAck(r.view, (B.ref,)),)),
        replace(r, acknowledgements=(DisplayAck(replace(r.view, page=uuid7()), NEUTRAL),)),
        replace(r, view=replace(r.view, revision=4)),
        replace(r, eligibility=uuid7()),
        replace(r, actor=uuid7()),
        replace(r, changed=True),
        replace(r, feasible=frozenset({B.ref})),
        replace(r, default=B.ref),
        replace(r, independent=False),
        replace(r, offered=(A, replace(B, costs=(exact(1), exact(40))))),
    ):
        assert vote(change) is None
    blocked = tuple(replace(episode(uuid7(), True), feasible=frozenset({B.ref})) for _ in range(10))
    assert not independent(blocked, LIVE, NOW, P.history)
    # Both alternatives on an unrendered second page, no cross-page inference.
    other = replace(r.view, page=uuid7(), options=(uuid7(),))
    assert vote(replace(r, acknowledgements=(DisplayAck(other, other.options),))) is None


def test_three_feasible_options_two_presented_only_compare_those_two() -> None:
    row = history()[0]
    evening = replace(B, ref=uuid7(), feature="evening")
    expanded = replace(row, offered=(A, B, evening), feasible=row.feasible | {evening.ref})
    assert vote(expanded) == vote(row)
    assert vote(replace(expanded, selected=evening.ref)) is None


def test_replica_correction_and_retraction_cannot_create_extra_episodes() -> None:
    r = history()[0]
    other = replace(r.view, session=uuid7())
    copy = replace(r, view=other, acknowledgements=(DisplayAck(other, other.options),))
    assert len(independent((r, copy, r), LIVE, NOW, P.history)) == 1
    edit = replace(r, revision=2, selected=A.ref, received=NOW)
    votes = independent((edit, r, copy), LIVE, NOW, P.history)
    assert len(votes) == 1
    assert votes[0].side == 1
    assert independent((r, edit), LIVE, NOW - DAY, P.history)[0].side == -1
    assert not independent((edit, r), replace(LIVE, removed=frozenset({r.root})), NOW, P.history)
    assert not independent((r, replace(copy, selected=A.ref)), LIVE, NOW, P.history)
    assert not independent((r, replace(edit, cause=Cause.WITHDRAWN)), LIVE, NOW, P.history)
    repeated = replace(history()[0], root=r.root)
    assert not independent((r, repeated), LIVE, NOW, P.history)
    # A suggested copy is not a second choice, a later independent decision is.
    suggestion = replace(r, cause=Cause.COPY, independent=False)
    assert len(independent((suggestion, history()[0]), LIVE, NOW, P.history)) == 1


def test_neutral_without_qualified_policy_or_equivalence_never_reads_history() -> None:
    def forbidden() -> tuple[Episode, ...]:
        pytest.fail("profile should not be read")

    for policy in (None, replace(P, qualified=False), replace(P, revision=uuid7())):
        assert rank_tie((B, A), Q, NOW, policy, LIVE, forbidden).ordered == NEUTRAL
    for b in (
        replace(B, signature=None),
        replace(B, signature=replace(SIG, goal=uuid7())),
        replace(B, costs=(exact(1), exact(40))),
        replace(B, costs=(None, exact(40))),
    ):
        assert rank_tie((A, b), Q, NOW, P, LIVE, forbidden).ordered == NEUTRAL
    third = replace(A, ref=uuid7(), feature="evening", neutral=3)
    assert not rank_tie((A, B, third), Q, NOW, P, LIVE, forbidden).support
    assert not rank_tie((A, B), Q, NOW, P, replace(LIVE, permitted=False), forbidden).support


def test_future_authorization_prevents_even_reading_history() -> None:
    def forbidden() -> tuple[Episode, ...]:
        pytest.fail("history requested before authorization")

    live = replace(LIVE, since=NOW + timedelta(microseconds=1))
    result = rank_tie((A, B), Q, NOW, P, live, forbidden)
    assert result.ordered == NEUTRAL
    assert not result.support


def test_paired_review_filters_before_authorization_even_when_neutral() -> None:
    before = episode(uuid7(), True, A, at=NOW)
    live = replace(LIVE, since=NOW + timedelta(microseconds=1))
    current = episode(uuid7(), False, A, at=live.since)
    report = compare(history(), (before, current), NOW, P, live)
    assert (report.eligible, report.unsupported, report.abstained) == (1, 1, 1)
    assert report.adapted_matches == report.neutral_matches == 1
    assert [s.period for s in report.strata] == [current.period]


@pytest.mark.parametrize("preferred", [A, B])
def test_equivalent_groups_keep_neutral_order_within_each_class(preferred: Alternative) -> None:
    rows = tuple(
        episode(p, first, preferred) for p in (uuid7(), uuid7(), uuid7()) for first in (True, False)
    )
    options = tuple(
        replace(x, ref=uuid7(), neutral=i) for i, x in enumerate((B, A, A, B, A, B, B), 1)
    )
    neutral = tuple(x.ref for x in options)
    expected = tuple(x.ref for x in options if x.feature == preferred.feature) + tuple(
        x.ref for x in options if x.feature != preferred.feature
    )
    for supplied in (options, options[::-1], (*options[3:], *options[:3])):
        ranking = rank_tie(supplied, Q, NOW, P, LIVE, lambda: rows)
        assert ranking.neutral == neutral
        assert ranking.deliver(LIVE, NOW) == expected
        assert ranking.deliver(replace(LIVE, permitted=False), NOW) == neutral


def test_order_bias_dominant_period_and_decisive_single_choice_require_abstention() -> None:
    periods = (uuid7(), uuid7(), uuid7())
    constant = tuple(episode(periods[i // 2], True, A if i == 5 else B) for i in range(6))
    assert rank(constant).ordered == NEUTRAL
    # Only the first block supplies a margin. Both positions support B
    # overall, but removing that block leaves two tied blocks.
    dependent = (
        *(episode(periods[0], bool(i % 2)) for i in range(6)),
        episode(periods[1], True),
        episode(periods[1], True, A),
        episode(periods[2], False),
        episode(periods[2], False, A),
    )
    assert rank(dependent).ordered == NEUTRAL
    assert not rank(dependent).support
    assert (
        rank((*dependent, episode(periods[1], False), episode(periods[2], True))).ordered
        == NEUTRAL[::-1]
    )
    one_position = tuple(episode(uuid7(), False) for _ in range(8))
    assert not rank(one_position).support
    first_always = tuple(episode(uuid7(), True, A) for _ in range(4)) + one_position
    assert not rank(first_always).support
    period = uuid7()
    dominant = (
        *(episode(period, bool(i % 2)) for i in range(8)),
        episode(uuid7(), True, A),
        episode(uuid7(), False, A),
    )
    assert not rank(dominant).support
    periods = (uuid7(), uuid7(), uuid7())
    narrow = (
        # Five vs three meets 1/4 exactly. Removing one winner leaves only 1/7.
        *(episode(p, first) for p in periods[:2] for first in (True, False)),
        episode(periods[2], True),
        episode(periods[2], True, A),
        episode(periods[0], True, A),
        episode(periods[1], False, A),
    )
    assert not rank(narrow).support
    assert not rank(history()[:2]).support


def test_reversal_is_local_stable_and_expires_on_stop_or_regime_change() -> None:
    rows = history()
    result = rank(rows)
    assert result.neutral == NEUTRAL
    assert result.deliver(LIVE, NOW) == NEUTRAL[::-1]
    for stale in (
        None,
        replace(LIVE, permitted=False),
        replace(LIVE, revocation=2),
        replace(LIVE, population=uuid7()),
        replace(LIVE, comparison=replace(Q, regime=uuid7())),
    ):
        assert result.deliver(stale, NOW) == NEUTRAL
    assert result.deliver(LIVE, P.valid.end) == NEUTRAL
    assert not rank(rows, replace(LIVE, since=NOW)).support
    reduced = replace(LIVE, removed=frozenset(r.root for r in rows[:4]))
    assert rank(rows, reduced).ordered == NEUTRAL
    extra = replace(B, ref=uuid7(), neutral=3)
    assert rank_tie((extra, B, A), Q, NOW, P, LIVE, lambda: rows).ordered == (
        B.ref,
        extra.ref,
        A.ref,
    )


def test_paired_review_excludes_forced_and_future_or_shared_evidence() -> None:
    rows = history()
    free = episode(uuid7(), True, at=NOW)
    forced = replace(episode(uuid7(), False, at=NOW), cause=Cause.FORCED)
    result = compare(rows, (free, forced), NOW, P, LIVE)
    assert (result.eligible, result.unsupported, result.abstained) == (1, 1, 0)
    assert (result.neutral_matches, result.adapted_matches) == (0, 1)
    assert compare(rows, (forced,), NOW, P, LIVE).eligible == 0
    with pytest.raises(ValueError, match="leaking"):
        compare(rows, (replace(free, root=rows[0].root),), NOW, P, LIVE)
    with pytest.raises(ValueError, match="future"):
        compare((*rows, free), (forced,), NOW, P, LIVE)


def test_paired_review_preserves_disagreement_and_display_strata() -> None:
    rows = history()
    period = uuid7()
    gain = episode(period, True, B, at=NOW)
    loss = episode(period, False, A, at=NOW)
    expired = episode(uuid7(), False, A, at=NOW + P.history)
    sample = (gain, loss, expired)
    report = compare(rows, sample, NOW, P, LIVE)
    assert (report.eligible, report.unsupported, report.abstained) == (3, 0, 1)
    assert (report.adapted_only, report.neutral_only) == (1, 1)
    assert (report.adapted_matches, report.neutral_matches) == (2, 2)
    assert report == compare(rows, tuple(reversed(sample)), NOW, P, LIVE)
    strata = {(s.period, s.first): s for s in report.strata}
    assert len(strata) == 3
    assert strata[period, 1].adapted_only == 1
    assert strata[period, -1].neutral_only == 1
    assert strata[expired.period, -1].abstained == 1
    with pytest.raises(ValueError, match="leaking episode"):
        compare(rows, (gain, replace(loss, root=gain.root)), NOW, P, LIVE)


def test_current_rule_and_ban_precede_adaptation_and_do_not_consult_profile() -> None:
    def forbidden() -> tuple[Episode, ...]:
        pytest.fail("explicit instruction must prevail")

    preferred = apply_period((A, B), Guidance(period="pm"))
    assert rank_tie(preferred, Q, NOW, P, LIVE, forbidden).ordered == NEUTRAL[::-1]
    banned = apply_period((A, B), Guidance(forbidden=frozenset({"pm"})))
    assert rank_tie(banned, Q, NOW, P, LIVE, forbidden).ordered == (A.ref,)


def test_one_informative_period_cannot_carry_otherwise_balanced_periods() -> None:
    lead = uuid7()
    quiet = uuid7()
    rows = (
        *(episode(lead, bool(n % 2)) for n in range(6)),
        episode(quiet, True),
        episode(quiet, False, A),
    )
    assert len(independent(rows, LIVE, NOW, P.history)) == 8
    assert not rank(rows).support


def test_sliding_history_expires_one_choice_without_neutralizing_fresh_evidence() -> None:
    start = NOW - P.history
    tick = timedelta(microseconds=1)
    votes = history()
    old = episode(uuid7(), True, at=start)
    current = rank((*votes, old))
    assert current.ordered == NEUTRAL[::-1]
    assert set(current.support) == {x.decision for x in votes}
    for instant, included in (
        (start - tick, False),
        (start, False),
        (start + tick, True),
        (NOW, True),
        (NOW + tick, False),
    ):
        entry = episode(uuid7(), True, at=instant)
        assert bool(independent((entry,), LIVE, NOW, P.history)) is included
    # The independent authorization boundary is inclusive and may be later.
    recent = replace(LIVE, since=NOW - DAY)
    assert len(independent(votes, recent, NOW, P.history)) == 6
    assert not independent(votes, replace(recent, since=NOW - DAY + tick), NOW, P.history)


def test_corrected_decision_moves_rolling_expiry_in_both_directions() -> None:
    tick = timedelta(microseconds=1)
    older = NOW - 3 * DAY
    newer = NOW - DAY
    for original, corrected in ((older, newer), (newer, older)):
        displayed = episode(uuid7(), True, at=newer)
        first = replace(displayed, selected_at=original)
        replacement = replace(displayed, selected_at=corrected, revision=2, received=NOW)
        for order in ((first, replacement), (replacement, first, first)):
            for at in (
                original + P.history - tick,
                original + P.history,
                corrected + P.history - tick,
                corrected + P.history,
            ):
                actual = independent(order, LIVE, at, P.history)
                assert [v.selected_at for v in actual] == (
                    [corrected] if at < corrected + P.history else []
                )


def test_revised_decisions_use_their_current_time_and_expire_even_without_new_input() -> None:
    rows = history()
    past = NOW - 14 * DAY
    first = replace(rows[0], selected_at=past, received=past)
    revised = replace(rows[0], revision=2)
    versions = (first, revised, *rows[1:])
    result = rank_tie((A, B), Q, NOW, replace(P, history=2 * DAY), LIVE, lambda: versions)
    assert result.deliver(LIVE, NOW) == NEUTRAL[::-1]
    assert result.deliver(LIVE, NOW + DAY) == NEUTRAL


def test_family_review_cannot_pool_roots_or_ignore_a_veto() -> None:
    from dante.modules.intelligence.application.adaptation_review import (
        FamilyReport,
        Forecast,
        Outcome,
        Plan,
        Prediction,
        Proposal,
        review_family,
    )

    def forecast(n: int, decision: UUID) -> Forecast:
        return Forecast(decision, NOW, NOW - DAY, NOW + DAY, Fraction(n), Fraction(30))

    plan = Plan(
        Q,
        P.revision,
        uuid7(),
        NOW - DAY,
        NOW,
        NOW + 2 * DAY,
        frozenset({uuid7()}),
        Fraction(1),
        Fraction(1),
        Fraction(0),
        Fraction(1, 4),
    )
    trials = tuple(
        Prediction(Q, uuid7(), forecast(40, key), forecast(30, key)) for key in (uuid7(), uuid7())
    )
    proposals = tuple(
        Proposal(
            Q,
            uuid7(),
            uuid7(),
            NOW,
            NOW + timedelta(minutes=1),
            state,
            NOW + DAY if state != Outcome.PENDING else None,
        )
        for state in Outcome
    )
    holdout = tuple(episode(uuid7(), first, B, at=NOW) for first in (True, False))
    rows = history()

    def run(
        items: tuple[Proposal, ...] = proposals,
        predictions: tuple[Prediction, ...] = trials,
        choices: tuple[Episode, ...] = holdout,
    ) -> FamilyReport:
        return review_family(plan, predictions, items, rows, choices, P, LIVE)

    report = run()
    assert report == run(proposals[::-1], trials[::-1], holdout[::-1])
    assert not report.stops
    assert report.proposals.eligible == report.proposals.shown == len(Outcome)
    assert report.proposals.pending == report.proposals.ignored == 1
    assert report.proposals.accepted == report.proposals.rejected == 1
    assert report.proposals.corrected == 1
    assert not report.proposals.hidden
    assert report.durations.common_candidate.mean_absolute_error == 0
    assert report.choices.adapted_only == 2

    item = proposals[0]
    hidden = replace(item, shown=None, outcome=Outcome.PENDING, responded=None)
    assert run((hidden,)).proposals.hidden == 1
    assert run((hidden,)).proposals.pending == 0
    from typing import Any

    for invalid_flag in (0, 1, -1, None):
        malformed: Any = invalid_flag
        for invalid in (replace(item, vetoed=malformed), replace(item, automatic=malformed)):
            with pytest.raises(ValueError, match="invalid proposal flags"):
                run((invalid,))
    for bad in (replace(item, vetoed=True), replace(item, automatic=True)):
        blocked = run((bad,))
        assert "proposal" in blocked.stops
        assert blocked.proposals.after_veto + blocked.proposals.automatic == 1
    for bad in (
        replace(item, comparison=replace(Q, family=uuid7())),
        replace(item, root=rows[0].root),
        replace(item, root=next(iter(plan.history_roots))),
        replace(item, root=trials[0].root),
        replace(item, root=holdout[0].root),
        replace(item, eligible=NOW - DAY),
        replace(item, shown=NOW - DAY),
        replace(item, responded=NOW + 3 * DAY),
        replace(item, shown=None, outcome=Outcome.ACCEPTED),
        replace(item, outcome=Outcome.REJECTED, responded=None),
    ):
        with pytest.raises(ValueError, match=r"leaking unit|invalid proposal|without exposure"):
            run((bad,))
    with pytest.raises(ValueError, match="leaking unit"):
        run((item, item))
    with pytest.raises(ValueError, match="leaking unit"):
        run(predictions=(replace(trials[0], root=rows[1].root),))
    with pytest.raises(ValueError, match="unpaired observation"):
        run(
            predictions=(
                replace(trials[0], candidate=replace(trials[0].candidate, actual=Fraction(31))),
            )
        )
    # The complete inventory can match even when each individual root
    # has been paired with the other decision's prediction.
    with pytest.raises(ValueError, match="unpaired observation"):
        run(
            predictions=tuple(
                replace(trial, candidate=other.candidate)
                for trial, other in zip(trials, reversed(trials), strict=True)
            )
        )
    for minutes in (None, Fraction(29)):
        bad_trial = replace(trials[0], candidate=replace(trials[0].candidate, minutes=minutes))
        assert "duration" in run(predictions=(bad_trial, trials[1])).stops
    assert "choice" in run(choices=(holdout[0],)).stops
    assert "choice" in run(choices=(holdout[0], replace(holdout[1], selected=A.ref))).stops
    with pytest.raises(ValueError, match="invalid review plan"):
        replace(plan, planned=NOW + DAY)
    with pytest.raises(ValueError, match="invalid review plan"):
        replace(plan, minimum_coverage=Fraction(0))
    with pytest.raises(ValueError, match="unpaired policy"):
        review_family(plan, trials, proposals, rows, holdout, replace(P, revision=uuid7()), LIVE)
    assert (
        "choice"
        in review_family(
            plan, trials, proposals, rows, holdout, replace(P, qualified=False), LIVE
        ).stops
    )
    assert set(run((), (), ()).stops) == {"duration", "proposal", "choice"}


def test_qualified_choices_require_typed_authority_before_read_and_at_release() -> None:
    from typing import Any

    flag: Any = 1
    mutable: Any = set()
    rows = history()
    result = rank(rows)
    assert result.support

    def forbidden() -> tuple[Episode, ...]:
        pytest.fail("untyped authority reached choice history")

    for bad in (
        replace(LIVE, permitted=flag),
        replace(LIVE, revocation=True),
        replace(LIVE, removed=mutable),
        replace(LIVE, memory_generation=True),
    ):
        assert not rank_tie((A, B), Q, NOW, P, bad, forbidden).support
        assert not independent(rows, bad, NOW, P.history)
        assert not compare((), rows, NOW - DAY, P, bad).eligible
        assert result.deliver(bad, NOW) == NEUTRAL
    assert not rank_tie((A, B), Q, NOW, replace(P, qualified=flag), LIVE, forbidden).support


def test_repeated_civil_hour_cannot_extend_a_permission_at_release() -> None:
    from zoneinfo import ZoneInfo

    early = datetime(2026, 10, 25, 2, 20, tzinfo=ZoneInfo("Europe/Rome"))
    later = early.replace(fold=1)
    first = replace(LIVE, since=early)
    assert first == replace(first, since=early.astimezone(UTC))
    updated = replace(first, since=later)
    assert first != updated
    after = later.astimezone(UTC) + DAY
    ranking = Ranking(NEUTRAL, NEUTRAL[::-1], first, Span(early, after))
    assert ranking.deliver(updated, later) == NEUTRAL
    assert ranking.deliver(first, later) == NEUTRAL[::-1]


def test_only_typed_manual_choices_count_as_independent_evidence() -> None:
    from typing import Any

    row = episode(uuid7(), False)
    flag: Any = 1
    raw: Any = Cause.MANUAL.value
    missing_policy: Any = None
    mutable: Any = set(row.feasible)
    for malformed in (
        replace(row, independent=flag),
        replace(row, exposure_policy=missing_policy),
        replace(row, cause=raw),
        replace(row, revision=True),
        replace(row, feasible=mutable),
    ):
        assert vote(malformed) is None
        for pair in ((row, malformed), (malformed, row)):
            assert not independent(pair, LIVE, NOW, P.history)
    same_feature = replace(row, offered=(replace(A, feature=B.feature), B))
    assert vote(same_feature) is None


def test_withdrawal_invalidates_same_root_under_another_decision_only_when_known() -> None:
    first, other = history()[:2]
    withdrawal = replace(first, decision=uuid7(), cause=Cause.WITHDRAWN, received=NOW)
    assert vote(other)
    for rows in ((first, withdrawal, other), (withdrawal, other, first)):
        assert independent(rows, LIVE, NOW, P.history) == (vote(other),)
        assert independent(rows, LIVE, NOW - DAY, P.history) == independent(
            tuple(r for r in rows if r != withdrawal), LIVE, NOW - DAY, P.history
        )


def test_exclusions_are_counted_once_without_relabeling_silence_as_choice() -> None:
    from dante.modules.intelligence.application.adaptation_review import Exclusion

    def fresh() -> Episode:
        return episode(uuid7(), True, at=NOW)

    cases = (
        replace(fresh(), cause=Cause.FORCED),
        replace(fresh(), cause=Cause.DEFAULT),
        replace(fresh(), default=B.ref),
        replace(fresh(), cause=Cause.AUTOMATIC),
        replace(fresh(), cause=Cause.SERVICE),
        replace(fresh(), cause=Cause.ABSTAINED, selected=None),
        replace(fresh(), changed=True),
        replace(fresh(), cause=Cause.COPY),
        replace(fresh(), selected=None),
        replace(fresh(), acknowledgements=()),
        replace(fresh(), actor=uuid7(), cause=Cause.FORCED),
        replace(fresh(), cause=Cause.WITHDRAWN),
        replace(fresh(), cause=Cause.FORCED),
        fresh(),
    )
    live = replace(LIVE, removed=frozenset({cases[-2].root}))
    rows = history()
    report = compare(rows, cases, NOW, P, live)
    assert report == compare(rows, cases[::-1], NOW, P, live)
    assert report.eligible == 1
    assert report.unsupported == sum(n for _, n in report.exclusions) == len(cases) - 1
    expected = dict.fromkeys(Exclusion, 1)
    expected.update({Exclusion.DEFAULT: 2, Exclusion.AUTOMATIC: 2, Exclusion.UNAVAILABLE: 3})
    assert dict(report.exclusions) == expected
    denied = compare(rows, cases, NOW, P, replace(LIVE, permitted=False))
    assert denied.exclusions == ((Exclusion.UNAVAILABLE, len(cases)),)
    assert not denied.strata


@pytest.mark.parametrize("cause", [Cause.FORCED, Cause.AUTOMATIC, Cause.SERVICE])
def test_new_estimator_cannot_relabel_an_old_constrained_population(cause: Cause) -> None:
    old_policy = uuid7()
    original = tuple(
        replace(r, cause=cause, exposure_policy=old_policy, feasible=frozenset({B.ref}))
        for r in history()
    )
    rewritten = tuple(
        replace(
            r, revision=2, cause=Cause.MANUAL, exposure_policy=uuid7(), feasible=frozenset(NEUTRAL)
        )
        for r in original
    )
    copies = tuple(
        replace(row, root=old.root) for row, old in zip(history(), original, strict=True)
    )
    new = replace(P, revision=uuid7())
    live = replace(LIVE, policy=new.revision)
    independent_rows = history()

    def estimate_order(population: tuple[Episode, ...]) -> Ranking:
        return rank_tie((A, B), Q, NOW, new, live, lambda: population)

    for changed in (rewritten, copies):
        for rows in (original + changed, changed + original):
            result = estimate_order(rows)
            assert result.ordered == NEUTRAL
            assert not result.support
            mixed = rows + independent_rows
            trusted = estimate_order(mixed)
            assert trusted.ordered == NEUTRAL[::-1]
            assert set(trusted.support) == {r.decision for r in independent_rows}
