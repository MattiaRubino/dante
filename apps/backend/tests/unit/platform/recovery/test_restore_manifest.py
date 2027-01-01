"""Named recovery points and exact, permission-checked material dependencies."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from functools import partial
from itertools import product
from uuid import uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.platform.recovery.handover import (
    Dossier,
    Duty,
    Endorsement,
    FollowUp,
    Review,
    Reviewer,
    Status,
)
from dante.platform.recovery.incident import Elapsed, Timeline, measure
from dante.platform.recovery.reopening import Target
from dante.platform.recovery.restore_manifest import (
    Backup,
    Build,
    Inventory,
    Manifest,
    Material,
    Point,
    Replay,
    Requirement,
    assess,
    lsn,
    observed_point,
)

BUILD = Build(
    180006,
    frozenset({("vector", "0.8.6"), ("unaccent", "1.1")}),
    "head",
    "reader",
    "a" * 64,
    "c" * 64,
)


@pytest.mark.parametrize("size", [1 << 20, 16 << 20, 1 << 30])
def test_each_target_checks_the_whole_required_range_across_rollover(size: int) -> None:
    base = Backup(uuid7(), 100, 7, lsn("0/FFFFFFFF"), size)
    after = lsn("1/0")
    assert after == base.end + 1
    numbers = range(base.end // size, after // size + 3)
    files = [base.filename(number) for number in numbers]
    assert files[1] == "000000070000000100000000"
    foreign = replace(base, timeline=6)
    for count, end in enumerate((after, after + 1, after + size + 1, after + 2 * size + 1), 1):
        wanted = Manifest(Point(base, "named", end), BUILD, ())
        replay = Replay(wanted.target, BUILD, frozenset(), frozenset())
        for mask in product((False, True), repeat=len(files)):
            available = frozenset(f for f, present in zip(files, mask, strict=True) if present)
            mixed = available | {foreign.filename(n) for n in numbers} | {files[0] + ".partial"}
            result = assess(wanted, Inventory(base, True, mixed), replay)
            if all(mask[:count]):
                assert result.database_matched
                assert result.first_missing is None
                assert result.uncovered_bytes == 0
            else:
                first = mask.index(False)
                assert not result.database_matched
                assert result.first_missing == files[first]
                assert result.uncovered_bytes == end - max(base.end, numbers[first] * size)


def test_wrong_copy_or_unobserved_target_never_certifies_replay() -> None:
    size = 16 << 20
    base = Backup(uuid7(), 144, 1, size, size)
    target = Point(base, "decision", 2 * size)
    request = Manifest(target, BUILD, ())
    archive = Inventory(base, True, frozenset({base.filename(1)}))
    observed = Replay(target, BUILD, frozenset(), frozenset())
    assert assess(request, archive, observed).database_matched
    assert not assess(request, archive, None).database_matched
    with pytest.raises(ValueError, match="unverified_inventory"):
        assess(request, replace(archive, verified=False), observed)
    for suffix in (".partial", ".backup", " ", "0"):
        incomplete = replace(archive, segments=frozenset({base.filename(1) + suffix}))
        assert assess(request, incomplete, observed).first_missing == base.filename(1)
    with pytest.raises(ValueError, match="invalid_segments"):
        replace(archive, segments=base.filename(1) + ".partial")  # type: ignore[arg-type]
    for other in (
        replace(base, ref=uuid7()),
        replace(base, timeline=2),
        replace(base, cluster=27),
        replace(base, segment_bytes=2 * size),
        replace(base, end=size + 1),
    ):
        with pytest.raises(ValueError, match="unverified_inventory"):
            assess(request, replace(archive, backup=other), observed)
        assert not assess(
            request, archive, replace(observed, reached=replace(target, backup=other))
        ).database_matched
    for wrong in (
        replace(target, end=target.end + 1),
        replace(target, end=target.end - 1),
        replace(target, name="later"),
    ):
        assert not assess(request, archive, replace(observed, reached=wrong)).database_matched
    for changed in (
        replace(BUILD, postgres=180005),
        replace(BUILD, extensions=frozenset({("vector", "0.8.5")})),
        replace(BUILD, application="older"),
        replace(BUILD, schema="older"),
        replace(BUILD, catalog="b" * 64),
        replace(BUILD, access="b" * 64),
    ):
        assert not assess(request, archive, replace(observed, build=changed)).database_matched
    with pytest.raises(ValueError, match="invalid_target"):
        replace(target, end=base.end)
    with pytest.raises(ValueError, match="invalid_backup"):
        replace(base, segment_bytes=3 << 20)
    for malformed in ("ABCD", "/ABC", "1/100000000", "A/BC\n", "1/-1", "-1/0"):
        with pytest.raises(ValueError, match="invalid_lsn"):
            lsn(malformed)


def test_exact_material_or_key_loss_quarantines_all_and_only_dependent_branches() -> None:
    base = Backup(uuid7(), 10, 2, 1, 1 << 20)
    archive = Inventory(base, True, frozenset({base.filename(0)}))
    owner = uuid7()

    def material() -> Material:
        return Material(owner, uuid7(), uuid7(), uuid7(), uuid7())

    root, raw, excerpt, index, summary, independent = (material() for _ in range(6))
    items = frozenset({root, raw, excerpt, index, summary, independent})
    requirements = (
        Requirement(summary, frozenset({index, independent})),
        Requirement(index, frozenset({excerpt, raw})),
        Requirement(independent, frozenset()),
        Requirement(excerpt, frozenset({root})),
        Requirement(root, frozenset()),
        Requirement(raw, frozenset({root})),
    )
    target = Point(base, "content", 1024)
    request = Manifest(target, BUILD, requirements)
    actual = Replay(target, BUILD, items, frozenset((owner, item.key_generation) for item in items))
    assert assess(request, archive, actual).usable == items
    for field in ("version", "owner", "representation", "key_generation", "artifact"):
        newer = replace(root, **{field: uuid7()})
        changed = replace(
            actual,
            available=(items - {root}) | {newer},
            keys=actual.keys | {(newer.owner, newer.key_generation)},
        )
        result = assess(request, archive, changed)
        assert result.database_matched
        assert result.blocked == items - {independent}
        assert result.usable == {independent}
    no_key = replace(
        actual,
        keys=actual.keys - {(owner, excerpt.key_generation)} | {(uuid7(), excerpt.key_generation)},
    )
    assert assess(request, archive, no_key).blocked == {excerpt, index, summary}
    for dependencies in (
        None,
        frozenset({summary}),
        frozenset({material()}),
        frozenset({replace(independent, owner=uuid7())}),
    ):
        modified = tuple(
            Requirement(root, dependencies) if r.item == root else r for r in requirements
        )
        assert assess(replace(request, requirements=modified), archive, actual).usable == {
            independent
        }
    with pytest.raises(ValueError, match="ambiguous_provenance"):
        assess(replace(request, requirements=(*requirements, requirements[0])), archive, actual)
    assert assess(request, archive, None).blocked == items
    assert assess(request, replace(archive, segments=frozenset()), actual).blocked == items


def test_recovery_elapsed_uses_both_impact_bounds_and_distinct_milestones() -> None:
    rome = ZoneInfo("Europe/Rome")
    first = datetime(2026, 10, 25, 2, 20, tzinfo=rome)
    second = first.replace(fold=1)
    at = second.astimezone(UTC)
    minute = timedelta(minutes=1)
    target = Point(Backup(uuid7(), 1, 1, 1, 1 << 20), "covered", 2)
    event = Timeline(target, uuid7(), first, second, at, database_ready=at + minute)
    assert event.elapsed("database_ready") == Elapsed(minute, 61 * minute)
    assert event.elapsed("first_read") is None
    with pytest.raises(ValueError, match="unverified_read"):
        replace(event, first_read=at + 2 * minute)
    with pytest.raises(ValueError, match="unverified_write"):
        replace(event, first_write=at + 3 * minute)
    with pytest.raises(ValueError, match="unverified_recovery"):
        replace(event, outputs_open=at + 4 * minute)
    with pytest.raises(ValueError, match="invalid_impact_interval"):
        replace(event, earliest_impact=second, latest_impact=first)
    with pytest.raises(ValueError, match="invalid_recovery_order"):
        replace(event, contained=first)
    with pytest.raises(ValueError, match="invalid_incident_time"):
        replace(event, detected=at.replace(tzinfo=None))
    ready = replace(event, contained=at + 3 * minute, first_read=at + 4 * minute)
    assert ready.elapsed("first_read") == Elapsed(4 * minute, 64 * minute)
    assert ready.elapsed("outputs_open") is None
    with pytest.raises(ValueError, match="unverified_write"):
        replace(ready, first_write=at + 3 * minute)
    with pytest.raises(ValueError, match="unverified_recovery"):
        replace(ready, reconciled=at + 3 * minute)
    recovered = replace(
        ready, first_write=at + 6 * minute, outputs_open=at + 9 * minute, reconciled=at + 7 * minute
    )
    assert recovered.elapsed("outputs_open") == Elapsed(9 * minute, 69 * minute)
    assert recovered.elapsed("reconciled") == Elapsed(7 * minute, 67 * minute)


def test_recovery_gap_requires_all_sources_and_never_counts_operations_from_wal() -> None:
    base = Backup(uuid7(), 1, 1, 1, 1 << 20)
    target = Point(base, "canonical", 2501)
    request = Manifest(target, BUILD, ())
    archive = Inventory(base, True, frozenset({base.filename(0)}))
    observed = Replay(target, BUILD, frozenset(), frozenset())
    matched = assess(request, archive, observed)
    at = datetime(2027, 1, 3, 0, tzinfo=UTC)
    minute = timedelta(minutes=1)
    timeline = Timeline(target, uuid7(), at - minute, at, at, at, at, at)
    a, b, lost, unknown = uuid7(), uuid7(), uuid7(), uuid7()
    sources = frozenset((a, b))
    for present_a, present_b, complete, unresolved in product((False, True), repeat=4):
        cuts = {}
        if present_a:
            cuts[a] = at - 8 * minute
        if present_b:
            cuts[b] = at - 11 * minute
        open_items = frozenset({unknown}) if unresolved else frozenset()

        report = partial(
            measure,
            matched,
            sources=sources,
            last_intact=cuts,
            lost=frozenset({lost}),
            unresolved=open_items,
            inventory_complete=complete,
        )

        result = report(timeline)
        assert result.missing_sources == sources.difference(cuts)
        assert result.worst_gap == (11 * minute if present_a and present_b else None)
        assert (result.lost_count, result.unresolved_count) == (1, int(unresolved))
        assert result.inventory_complete is complete
        finished = replace(timeline, reconciled=at + minute)
        if complete and not unresolved and present_a and present_b:
            assert report(finished).timeline.reconciled == at + minute
        else:
            with pytest.raises(ValueError, match="incomplete_reconciliation"):
                report(finished)
    uncovered = assess(request, replace(archive, segments=frozenset()), observed)
    assert uncovered.uncovered_bytes == 2500
    for invalid, reason in (
        (uncovered, "unverified_database"),
        (
            replace(matched, manifest=replace(request, target=replace(target, name="elsewhere"))),
            "wrong_recovery_point",
        ),
    ):
        with pytest.raises(ValueError, match=reason):
            measure(
                invalid,
                timeline,
                sources=sources,
                last_intact={},
                lost=frozenset(),
                unresolved=frozenset(),
                inventory_complete=False,
            )
    with pytest.raises(ValueError, match="invalid_operation_inventory"):
        measure(
            matched,
            timeline,
            sources=sources,
            last_intact={},
            lost=frozenset({lost}),
            unresolved=frozenset({lost}),
            inventory_complete=True,
        )
    with pytest.raises(ValueError, match="invalid_recovery_sources"):
        measure(
            matched,
            timeline,
            sources=sources,
            last_intact={uuid7(): at},
            lost=frozenset(),
            unresolved=frozenset(),
            inventory_complete=True,
        )


def test_observed_stop_requires_the_immediate_parent_and_replayed_byte() -> None:
    base = Backup(uuid7(), 911, 7, lsn("0/FFF00000"), 16 << 20)
    read = partial(
        observed_point,
        base,
        cluster=911,
        promoted_timeline=12,
        history="# branches\n1\t0/12\tolder\n  7  1/0  reason containing 8 1/3\n",
        name="chosen",
        replay_end="1/0",
    )
    assert read() == Point(base, "chosen", 1 << 32)
    assert read(name="different").name == "different"
    for other in (0, 910, 912, True):
        with pytest.raises(ValueError, match="unrelated_recovery"):
            read(cluster=other)
    for timeline in (1, 7, 2**32):
        with pytest.raises(ValueError, match="unrelated_recovery"):
            read(promoted_timeline=timeline)
    for history in ("", "1 1/0", "7 1/0\n9 1/0", "7 1/1", "7 0/FFFFFFFF"):
        with pytest.raises(ValueError, match="unproven_recovery_stop"):
            read(history=history)
    for history in ("7", "a 1/0", "7 1/0\n7 1/0", "12 1/0", "2 1/1\n7 1/0", "9 0/FF\n7 1/0"):
        with pytest.raises(ValueError, match="invalid_timeline_history"):
            read(history=history)


def test_source_timeline_must_have_started_by_backup_end() -> None:
    base = Backup(uuid7(), 911, 7, lsn("0/FFF00000"), 16 << 20)
    read = partial(
        observed_point,
        base,
        cluster=911,
        promoted_timeline=12,
        name="chosen",
        replay_end="1/0",
    )
    assert read(history="1 0/FFF00000\n7 1/0") == Point(base, "chosen", 1 << 32)
    with pytest.raises(ValueError, match="unproven_recovery_stop"):
        read(history="1 0/FFF00001\n7 1/0")


def test_reconciliation_cannot_precede_any_attested_source_cut() -> None:
    base = Backup(uuid7(), 1, 1, 1, 1 << 20)
    target = Point(base, "canonical", 2501)
    result = assess(
        Manifest(target, BUILD, ()),
        Inventory(base, True, frozenset({base.filename(0)})),
        Replay(target, BUILD, frozenset(), frozenset()),
    )
    at = datetime(2027, 1, 2, tzinfo=UTC)
    closed = at + timedelta(minutes=5)
    timeline = Timeline(target, uuid7(), at, at, at, at, at, at, reconciled=closed)
    a, b = uuid7(), uuid7()
    observe = partial(
        measure,
        result,
        timeline,
        sources=frozenset({a, b}),
        lost=frozenset(),
        unresolved=frozenset(),
        inventory_complete=True,
    )
    edge = closed.astimezone(ZoneInfo("Europe/Rome"))
    for left, right in ((a, b), (b, a)):
        cuts = {left: at - timedelta(minutes=1), right: edge}
        assert observe(last_intact=cuts).worst_gap == timedelta(minutes=1)
        cuts[right] += timedelta.resolution
        with pytest.raises(ValueError, match="incomplete_reconciliation"):
            observe(last_intact=cuts)


def test_manifest_and_observation_require_independent_immutable_evidence() -> None:
    target = Point(Backup(uuid7(), 1, 1, 1, 1 << 20), "covered", 2)
    for catalog in ("", "b" * 63, "g" * 64, "b" * 65):
        with pytest.raises(ValueError, match="invalid_build"):
            replace(BUILD, catalog=catalog)
        with pytest.raises(ValueError, match="invalid_build"):
            replace(BUILD, access=catalog)
    with pytest.raises(ValueError, match="invalid_build"):
        replace(BUILD, access=None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="invalid_manifest"):
        Manifest(target, None, ())  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="invalid_manifest"):
        Manifest(target, BUILD, [])  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="invalid_replay"):
        Replay(target, None, frozenset(), frozenset())  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="invalid_replay"):
        Replay(target, BUILD, set(), frozenset())  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="invalid_replay"):
        Replay(target, BUILD, frozenset(), frozenset({(uuid7(), "missing")}))  # type: ignore[arg-type]


def test_emergency_exit_requires_current_responsibility_for_every_unknown_effect() -> None:
    at = datetime(2027, 1, 1, tzinfo=UTC)
    minute = timedelta(minutes=1)
    target = Target(uuid7(), uuid7(), uuid7(), uuid7(), 3, 7, uuid7(), 1)
    base = Backup(uuid7(), 1, 1, 1, 1 << 20)
    point = Point(base, "named", 2501)
    actual = assess(
        Manifest(point, BUILD, ()),
        Inventory(base, True, frozenset({base.filename(0)})),
        Replay(point, BUILD, frozenset(), frozenset()),
    )
    timeline = Timeline(point, target.capability, at, at, at, at, at, at)
    a, b, lost, x, y = uuid7(), uuid7(), uuid7(), uuid7(), uuid7()
    sources = frozenset({a, b})
    required = tuple(Reviewer(role, uuid7()) for role in (*Duty, Duty.INTEGRITY))
    board = Review(uuid7(), target, Manifest(point, BUILD, ()), sources, frozenset(required))
    cuts = {a: at - 3 * minute, b: at - minute}
    analyze = partial(
        measure,
        actual,
        sources=sources,
        last_intact=cuts,
        lost=frozenset({lost}),
        inventory_complete=True,
    )
    report = analyze(timeline, unresolved=frozenset({x, y}))
    first = FollowUp(x, uuid7(), uuid7(), at + 2 * minute)
    second = FollowUp(y, uuid7(), uuid7(), at + 4 * minute)
    case = Dossier(board.incident, target, report, frozenset({first, second}))

    def approvals(item: Dossier) -> tuple[Endorsement, ...]:
        return tuple(Endorsement(r, item, at, at + 5 * minute) for r in required)

    evidence = approvals(case)
    assert board.status(case, evidence[::-1], at) == Status.SUPERVISED
    assert board.status(case, evidence, first.review_at) == Status.BLOCKED
    assert board.status(case, None, at) == Status.BLOCKED
    for i, approval in enumerate(evidence):
        others = evidence[:i] + evidence[i + 1 :]
        assert board.status(case, others, at) == Status.BLOCKED
        for wrong in (
            others[0],
            replace(approval, reviewer=replace(approval.reviewer, authority=uuid7())),
            replace(approval, observed=at - minute),
            replace(approval, observed=at + minute),
            replace(approval, observed=at - minute, until=at),
        ):
            assert board.status(case, (*others, wrong), at) == Status.BLOCKED
    for pending in (
        frozenset({first}),
        frozenset({first, replace(first, responsible=uuid7())}),
        frozenset({first, replace(second, operation=lost)}),
        frozenset({first, second, replace(second, operation=uuid7())}),
    ):
        invalid = replace(case, pending=pending)
        assert board.status(invalid, approvals(invalid), at) == Status.BLOCKED
    for changed in (
        replace(case, incident=uuid7()),
        replace(case, target=replace(target, generation=target.generation + 1)),
        replace(case, report=replace(report, inventory_complete=False)),
        replace(case, report=replace(report, worst_gap=timedelta())),
        replace(case, report=replace(report, source_cuts=frozenset({(a, at)}))),
        replace(case, report=replace(report, assessment=replace(actual, database_matched=False))),
        replace(case, report=replace(report, timeline=replace(timeline, capability=uuid7()))),
        replace(case, report=replace(report, timeline=replace(timeline, first_read=None))),
        replace(case, report=replace(report, timeline=replace(timeline, reconciled=at))),
    ):
        assert board.status(changed, approvals(changed), at) == Status.BLOCKED
    # Equal counts and the same maximum gap do not make a new dossier equivalent.
    cuts[b] = at - 2 * minute
    changed_cut = analyze(timeline, unresolved=report.unresolved)
    assert report.worst_gap == changed_cut.worst_gap
    assert report != changed_cut
    for changed in (
        replace(case, report=changed_cut),
        replace(case, report=replace(report, lost=frozenset({uuid7()}))),
        replace(case, pending=frozenset({first, replace(second, responsible=uuid7())})),
        replace(case, pending=frozenset({first, replace(second, isolation=uuid7())})),
        replace(case, pending=frozenset({first, replace(second, review_at=at + minute)})),
        replace(
            case,
            report=replace(report, unresolved=frozenset({x, lost}), lost=frozenset({y})),
            pending=frozenset({first, replace(second, operation=lost)}),
        ),
    ):
        assert board.status(changed, evidence, at) == Status.BLOCKED
        assert board.status(changed, approvals(changed), at) == Status.SUPERVISED
    resolved = analyze(replace(timeline, reconciled=at), unresolved=frozenset())
    final = replace(case, report=resolved, pending=frozenset())
    assert board.status(final, evidence, at) == Status.BLOCKED
    assert board.status(final, approvals(final), at) == Status.RECONCILED
    for other_build in (
        replace(BUILD, application="different-reader"),
        replace(BUILD, schema="different-head"),
        replace(BUILD, catalog="b" * 64),
        replace(BUILD, access="d" * 64),
        replace(BUILD, postgres=BUILD.postgres + 1),
        replace(BUILD, extensions=BUILD.extensions | {("other", "1")}),
    ):
        other = assess(
            Manifest(point, other_build, ()),
            Inventory(base, True, frozenset({base.filename(0)})),
            Replay(point, other_build, frozenset(), frozenset()),
        )
        assert other.database_matched
        swapped = replace(final, report=replace(resolved, assessment=other))
        assert board.status(swapped, approvals(final), at) == Status.BLOCKED
        assert board.status(swapped, approvals(swapped), at) == Status.BLOCKED
    assert board.status(final, approvals(final), at + 5 * minute) == Status.BLOCKED
    assert str(lost) not in repr(resolved)
    assert str(first.responsible) not in repr(case)
    for duty in Duty:
        with pytest.raises(ValueError, match="invalid_recovery_review"):
            replace(board, required=frozenset(r for r in required if r.duty != duty))


def test_signed_exit_binds_each_reviewer_to_the_verified_build_and_lineage() -> None:
    from joserfc import jwt
    from joserfc.jwk import ECKey

    from dante.platform.recovery.endorsements import Authority, Signer, commitment, signed_status

    at = datetime(2027, 1, 1, tzinfo=UTC)
    minute = timedelta(minutes=1)
    target = Target(uuid7(), uuid7(), uuid7(), uuid7(), 4, 8, uuid7(), 2)
    base = Backup(uuid7(), 7, 1, 1, 1 << 20)
    point = Point(base, "target", 2501)
    origin, derived = (
        Material(target.person, uuid7(), uuid7(), uuid7(), uuid7()) for _ in range(2)
    )
    requirements = (Requirement(origin, frozenset()), Requirement(derived, frozenset({origin})))
    manifest = Manifest(point, BUILD, requirements)
    archive = Inventory(base, True, frozenset({base.filename(0)}))
    inputs = frozenset({origin, derived})
    replay = Replay(
        point, BUILD, inputs, frozenset((item.owner, item.key_generation) for item in inputs)
    )
    observed = assess(manifest, archive, replay)
    timeline = Timeline(point, target.capability, at, at, at, at, at, at, reconciled=at)
    reviewers = tuple(Reviewer(role, uuid7()) for role in (*Duty, Duty.INTEGRITY))
    board = Review(uuid7(), target, manifest, frozenset({base.ref}), frozenset(reviewers))
    report = measure(
        observed,
        timeline,
        sources=board.sources,
        last_intact={base.ref: at},
        lost=frozenset({uuid7()}),
        unresolved=frozenset(),
        inventory_complete=True,
    )
    case = Dossier(board.incident, target, report, frozenset())
    keys = {r: ECKey.generate_key() for r in reviewers}

    def signer(r: Reviewer) -> Signer:
        pub = keys[r].as_dict(private=False)
        x, y = pub["x"], pub["y"]
        assert isinstance(x, str)
        assert isinstance(y, str)
        return Signer(r, uuid7(), x, y)

    pins = {r: signer(r) for r in reviewers}
    authority = Authority(board, uuid7(), frozenset(pins.values()), at - minute, at + 5 * minute)

    def attest(r: Reviewer, item: Dossier = case, **updates: object) -> tuple[Reviewer, bytes]:
        message = {
            "schema_id": "recovery-review-v1",
            "iss": str(r.authority),
            "aud": str(authority.audience),
            "duty": r.duty.value,
            "iat": int(at.timestamp()),
            "exp": int((at + minute).timestamp()),
            "digest": commitment(board, item),
            "approved": True,
            **updates,
        }
        return r, jwt.encode(
            {"alg": "ES256", "kid": str(pins[r].kid)}, message, keys[r], algorithms=["ES256"]
        ).encode()

    docs = tuple(attest(r) for r in reviewers)

    def check(
        receipts: tuple[tuple[Reviewer, bytes], ...] = docs,
        item: Dossier = case,
        live: Authority | None = authority,
        end: datetime = at,
    ) -> Status:
        return signed_status(
            item, receipts, current=iter((authority, live)).__next__, clock=iter((at, end)).__next__
        )

    assert check(docs[::-1]) is Status.RECONCILED
    assert check(end=at + minute - timedelta.resolution) is Status.RECONCILED
    for end in (at + minute, at - timedelta.resolution):
        assert check(end=end) is Status.BLOCKED
    assert check(live=None) is Status.BLOCKED
    assert check(live=replace(authority, audience=uuid7())) is Status.BLOCKED
    for i, r in enumerate(reviewers):
        rest = docs[:i] + docs[i + 1 :]
        assert check(rest) is Status.BLOCKED
        assert check((*rest, rest[0])) is Status.BLOCKED
        assert check((*rest, (r, rest[0][1]))) is Status.BLOCKED
        for changes in (
            {"iss": str(uuid7())},
            {"aud": str(uuid7())},
            {"duty": "different"},
            {"schema_id": "personal-withdrawals-v1"},
            {"approved": False},
            {"approved": 1},
            {"digest": "a" * 64},
            {"exp": int(authority.end.timestamp()) + 1},
            {"iat": int(at.timestamp()) - 1},
            {"unknown": True},
        ):
            assert check((*rest, attest(r, **changes))) is Status.BLOCKED
    a, b, *others = pins.values()
    with pytest.raises(ValueError, match="ambiguous"):
        replace(authority, signers=frozenset({a, replace(b, x=a.x, y=a.y), *others}))

    # The versions and final set of usable objects are identical. Only the dependency changed.
    other = replace(manifest, requirements=(requirements[0], Requirement(derived, frozenset())))
    altered = assess(other, archive, replay)
    assert altered.usable == observed.usable
    assert check(item=replace(case, report=replace(report, assessment=altered))) is Status.BLOCKED
    assert (
        check(item=replace(case, report=replace(report, lost=frozenset({uuid7()}))))
        is Status.BLOCKED
    )
    assert (
        check(
            item=replace(
                case, report=replace(report, assessment=replace(observed, first_missing="missing"))
            )
        )
        is Status.BLOCKED
    )

    operation = uuid7()
    pending = FollowUp(operation, uuid7(), uuid7(), at + minute)
    supervised = replace(
        case,
        report=replace(
            report, timeline=replace(timeline, reconciled=None), unresolved=frozenset({operation})
        ),
        pending=frozenset({pending}),
    )
    limited = tuple(attest(r, supervised) for r in reviewers)
    assert check(limited, supervised) is Status.SUPERVISED
    assert (
        check(
            limited, replace(supervised, pending=frozenset({replace(pending, responsible=uuid7())}))
        )
        is Status.BLOCKED
    )
