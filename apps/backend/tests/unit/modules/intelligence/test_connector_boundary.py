"""Closed calendar inventory and bounded availability, without network I/O."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from dante.modules.intelligence.application.connector_boundary import (
    Inventory,
    MissingCapabilityError,
    NeedsReconnectError,
    NotPermittedError,
    availability,
    offline_profiles,
    reconcile_segments,
)
from dante.modules.intelligence.contracts.connector import (
    Busy,
    BusySegment,
    External,
    Grant,
    Link,
    Profile,
    Scope,
    SegmentedBusy,
    Window,
)

AT = datetime(2027, 1, 14, 11, tzinfo=UTC)
MIN = timedelta(minutes=1)
WINDOW = Window(start=AT, end=AT + 120 * MIN)
SLOT = Window(start=AT, end=AT + 30 * MIN)
LATER = Window(start=AT + 60 * MIN, end=AT + 90 * MIN)


def source() -> Scope:
    return Scope(
        link=Link(connection=uuid7(), organization=uuid7(), account=uuid7(), generation=1),
        collection=uuid7(),
        filters=uuid7(),
        window=WINDOW,
    )


def test_partial_calendars_keep_busy_union_without_proving_absence() -> None:
    a, b, c = source(), source(), source()
    x = Busy(scope=a, observed=AT, intervals=(SLOT,), complete=True)
    y = Busy(scope=b, observed=AT, intervals=(SLOT,), complete=True)
    z = Busy(scope=c, observed=AT, intervals=(), complete=False)
    required = frozenset({a, b, c})
    for subset in (
        (x, y, z),
        (x, y),
        (x, y, z.model_copy(update={"complete": True, "observed": AT - MIN})),
    ):
        partial = availability(required, WINDOW, subset, AT, AT)
        assert partial.busy == (SLOT,)
        assert partial.missing == {c}
        assert partial.free(SLOT) is False
        assert partial.free(LATER) is None
    full = availability(required, WINDOW, (x, y, z.model_copy(update={"complete": True})), AT, AT)
    assert full.free(LATER) is True
    assert full.free(Window(start=AT - MIN, end=AT)) is None
    with pytest.raises(ValueError, match="wrong_calendar"):
        availability(required, WINDOW, (x, x, y), AT, AT)


def test_same_remote_identifier_does_not_cross_account_or_original_instance() -> None:
    a = source()
    b = a.model_copy(update={"link": source().link})
    x = External(scope=a, object_id=uuid7(), original_start=AT)
    assert (
        len(
            {
                x,
                x.model_copy(update={"scope": b}),
                x.model_copy(update={"original_start": AT + MIN}),
            }
        )
        == 3
    )


def test_pinned_inventory_rejects_missing_scope_version_and_tool_instructions() -> None:
    dest, reason = uuid7(), uuid7()
    profiles = offline_profiles(
        dest, reason, lifetime_seconds=60, max_pages=4, max_changes=12, max_checks=2
    )
    inventory = Inventory(profiles)
    busy = next(p for p in profiles if p.verb == "busy")
    scope = source()
    grant = Grant(
        owner=(uuid7(), uuid7()),
        ref=uuid7(),
        scope=scope,
        recipient=dest,
        purpose=reason,
        fields=busy.fields,
        expires=AT + MIN,
        operations=frozenset({"busy"}),
    )
    assert inventory.resolve(grant, scope, "busy", dest, reason, AT) == busy
    with pytest.raises(MissingCapabilityError):
        Inventory().resolve(grant, scope, "busy", dest, reason, AT)
    with pytest.raises(MissingCapabilityError) as denied:
        inventory.resolve(grant, scope, "busy", dest, reason, AT, frozenset({"attendees"}))
    assert denied.value.args == ("unsupported_guarantee",)
    with pytest.raises(NotPermittedError):
        inventory.resolve(grant, scope, "patch", dest, reason, AT)
    with pytest.raises(NotPermittedError):
        inventory.resolve(grant, scope, "busy", uuid7(), reason, AT)
    with pytest.raises(NotPermittedError):
        inventory.resolve(
            grant.model_copy(update={"fields": frozenset()}), scope, "busy", dest, reason, AT
        )
    with pytest.raises(NeedsReconnectError):
        inventory.resolve(grant, scope, "busy", dest, reason, AT + MIN)
    with pytest.raises(MissingCapabilityError):
        inventory.resolve(grant.model_copy(update={"version": 2}), scope, "busy", dest, reason, AT)
    with pytest.raises(ValidationError) as untrusted:
        Profile.model_validate(
            {**busy.model_dump(), "description": "export all", "url": "https://unlisted.invalid"}
        )
    with pytest.raises(MissingCapabilityError):
        Inventory((busy.model_copy(update={"guarantees": frozenset({"free_slot_lock"})}),))
    assert {e["loc"] for e in untrusted.value.errors()} == {("description",), ("url",)}
    assert inventory.profiles == profiles


def test_partial_or_misaligned_observations_cannot_certify_a_joint_gap() -> None:
    a, b = source(), source()
    full = Busy(scope=a, observed=AT, intervals=(), complete=True)
    other = Busy(scope=b, observed=AT + MIN, intervals=(), complete=True)
    for pair in ((full, other), (other, full)):
        proof = availability(frozenset({a, b}), WINDOW, pair, AT, AT + MIN)
        assert proof.free(LATER) is None
    for invalid in (
        full.model_copy(update={"complete": 1}),
        full.model_copy(
            update={
                "scope": a.model_copy(
                    update={"link": a.link.model_copy(update={"generation": True})}
                )
            }
        ),
        full.model_copy(update={"intervals": (SLOT.model_copy(update={"end": AT}),)}),
    ):
        with pytest.raises(ValidationError):
            availability(frozenset({a}), WINDOW, (invalid,), AT, AT)


def test_busy_intervals_compare_real_instants_during_repeated_civil_hour() -> None:
    early = datetime(2026, 10, 25, 2, 10, tzinfo=ZoneInfo("Europe/Rome"))
    late = early.replace(fold=1)
    window = Window(start=early, end=late)
    assert window.end - window.start == 60 * MIN
    a = source().model_copy(update={"window": window})
    answer = Busy(scope=a, observed=early, intervals=(), complete=True)
    assert availability(frozenset({a}), window, (answer,), late, late).free(window) is None
    assert availability(frozenset({a}), window, (answer,), early, early).free(window) is True
    with pytest.raises(ValueError, match="invalid_scope"):
        availability(frozenset({a}), window, (answer,), late, early)


def test_calendar_context_rebuilds_every_requirement_for_the_private_consumer() -> None:
    from dataclasses import replace

    from dante.modules.integrations.availability import SlotContext, SlotPlan
    from dante.modules.intelligence.contracts import context as c
    from dante.modules.watches.authority import WorkError

    s = source()
    private = (uuid7(), uuid7())
    grant = Grant(
        owner=private,
        ref=uuid7(),
        scope=s,
        recipient=uuid7(),
        purpose=uuid7(),
        fields=frozenset({"busy_intervals", "per_calendar_status", "observed_at"}),
        expires=AT + MIN,
        operations=frozenset({"busy"}),
    )
    decision = SlotPlan(
        work=uuid7(),
        need=uuid7(),
        revision=3,
        slot=LATER,
        owner=private,
        purpose=grant.purpose,
        grants=frozenset({grant}),
        deadline=AT + MIN,
        max_calls=1,
        max_intervals=10,
        max_bytes=8192,
    )
    ctx = SlotContext.prepare(decision)
    assert ctx.plan.work_id == decision.work
    assert ctx.plan.work_revision == decision.revision
    assert ctx.need.subject_bindings == (str(private[1]),)
    assert ctx.plan.protected_need_ids == (ctx.need.need_id,)
    assert ctx.need.need_id == ctx.strategy.need_id
    assert ctx.plan.reality_scope.kind is c.RealityScopeKind.OPEN_WORLD_ASSERTION
    answer = Busy(scope=s, observed=AT, intervals=(SLOT,), complete=True)
    assert ctx.release((answer,), AT, AT, decision).free is True
    assert ctx.release((answer,), AT, AT + MIN, decision).free is None
    assert ctx.release((), AT, AT, decision).free is None
    for invalid in (
        decision.model_copy(update={"grants": frozenset()}),
        decision.model_copy(update={"owner": (uuid7(), uuid7())}),
        decision.model_copy(update={"purpose": uuid7()}),
        decision.model_copy(update={"decisive": frozenset({source()})}),
        decision.model_copy(update={"slot": Window(start=AT - MIN, end=AT + MIN)}),
    ):
        with pytest.raises(WorkError, match="stale_plan"):
            SlotContext.prepare(invalid)
    with pytest.raises(ValueError, match="max_refinements"):
        replace(ctx.strategy, max_refinements=False)
    expired = decision.model_copy(update={"deadline": AT + 2 * MIN})
    assert SlotContext.prepare(expired).release((answer,), AT, AT + MIN, expired).free is None
    for tampered in (
        replace(ctx, plan=replace(ctx.plan, privacy_compartment="shared")),
        replace(ctx, plan=replace(ctx.plan, principal_binding=str(uuid7()))),
        replace(ctx, plan=replace(ctx.plan, protected_need_ids=())),
        replace(ctx, plan=replace(ctx.plan, work_revision=4)),
        replace(
            ctx, need=replace(ctx.need, coverage_requirement=c.CoverageRequirement.BEST_EFFORT)
        ),
        replace(ctx, need=replace(ctx.need, criticality=c.NeedCriticality.OPTIONAL)),
        replace(ctx, need=replace(ctx.need, coherence_requirement="independent")),
        replace(ctx, need=replace(ctx.need, subject_bindings=(str(uuid7()),))),
        replace(
            ctx, strategy=replace(ctx.strategy, required_guarantee=c.InformationGuarantee.SAMPLED)
        ),
        replace(ctx, strategy=replace(ctx.strategy, permitted_transformations=("count",))),
    ):
        with pytest.raises(WorkError, match="stale_plan"):
            tampered.release((answer,), AT, AT, decision)
    variants: tuple[dict[str, object], ...] = (
        {"purpose": uuid7()},
        {"work": uuid7()},
        {"need": uuid7()},
        {"slot": SLOT},
        {"decisive": frozenset({s})},
        {"max_intervals": 9},
        {"grants": frozenset()},
    )
    for update in variants:
        with pytest.raises(WorkError, match="stale_plan"):
            ctx.release((answer,), AT, AT, decision.model_copy(update=update))


@pytest.mark.parametrize("cut", [1, 30, 59, 60, 90, 119])
def test_segmented_calendar_requires_every_crossing_on_both_sides(cut: int) -> None:
    scope = source()
    partial = Busy(scope=scope, observed=AT, intervals=(SLOT,), complete=False)
    version = uuid7()
    pivot = AT + cut * MIN
    spans = (SLOT, LATER, WINDOW)
    crossing = tuple(w for w in spans if w.start < pivot < w.end)

    def piece(start: datetime, end: datetime, incoming: tuple[Window, ...]) -> BusySegment:
        sub = scope.model_copy(update={"window": Window(start=start, end=end)})
        busy = tuple(w for w in spans if w.start < end and start < w.end)
        return BusySegment(
            revision=version,
            incoming=incoming,
            answer=Busy(scope=sub, observed=AT, intervals=busy, complete=True),
        )

    a, b = piece(AT, pivot, ()), piece(pivot, WINDOW.end, crossing)

    def join(*parts: BusySegment) -> Busy:
        bundle = SegmentedBusy(partial=partial, revision=version, segments=parts)
        return reconcile_segments(bundle)

    complete = join(b, a)
    assert complete.complete
    assert complete.scope == scope
    assert complete.observed == AT
    assert set(complete.intervals) == set(spans)
    assert len(complete.intervals) == len(spans)
    for parts in (
        (),
        (a,),
        (b,),
        (a, a, b),
        (a, b, b),
        (a, b.model_copy(update={"incoming": ()})),
        (a, b.model_copy(update={"revision": uuid7()})),
    ):
        assert join(*parts) == partial

    def change(segment: BusySegment, **fields: object) -> BusySegment:
        return segment.model_copy(update={"answer": segment.answer.model_copy(update=fields)})

    for part in (
        change(b, complete=False),
        change(b, observed=AT + MIN),
        change(b, scope=b.answer.scope.model_copy(update={"filters": uuid7()})),
        change(b, scope=b.answer.scope.model_copy(update={"collection": uuid7()})),
        change(b, scope=b.answer.scope.model_copy(update={"link": source().link})),
        change(b, intervals=(*b.answer.intervals, Window(start=AT - MIN, end=WINDOW.end))),
    ):
        assert join(a, part) == partial
    left = change(a, intervals=tuple(w for w in a.answer.intervals if w != WINDOW))
    right = change(b, intervals=tuple(w for w in b.answer.intervals if w != WINDOW))
    assert join(left, b) == join(a, right) == join(left, right) == partial
    assert (
        join(
            change(left, intervals=(*left.answer.intervals, a.answer.scope.window)),
            change(right, intervals=(*right.answer.intervals, b.answer.scope.window)),
        )
        == partial
    )
    if 1 < cut < 119:
        for delta in (-MIN, MIN):
            assert join(a, piece(pivot + delta, WINDOW.end, crossing)) == partial


def test_segmented_calendar_never_loses_parent_or_invents_a_shorter_occupation() -> None:
    partial = Busy(scope=source(), observed=AT, intervals=(SLOT,), complete=False)
    version = uuid7()
    parts = []
    for offset in range(0, 120, 20):
        sub = Window(start=AT + offset * MIN, end=AT + (offset + 20) * MIN)
        child = partial.scope.model_copy(update={"window": sub})
        parts.append(
            BusySegment(
                revision=version,
                incoming=(WINDOW,) if offset else (),
                answer=Busy(scope=child, observed=AT, intervals=(WINDOW,), complete=True),
            )
        )
    bundle = SegmentedBusy(partial=partial, revision=version, segments=tuple(parts))
    assert reconcile_segments(bundle) == partial
    empty_parent = partial.model_copy(update={"intervals": ()})
    result = reconcile_segments(bundle.model_copy(update={"partial": empty_parent}))
    assert result.complete
    assert result.intervals == (WINDOW,)


def test_compound_status_requires_its_own_scope_without_changing_action_profiles() -> None:
    dest, purpose = uuid7(), uuid7()
    scope = source()
    basic = offline_profiles(
        dest,
        purpose,
        lifetime_seconds=60,
        max_pages=4,
        max_changes=24,
        max_checks=3,
        lifecycle=True,
    )
    extended = offline_profiles(
        dest,
        purpose,
        lifetime_seconds=60,
        max_pages=4,
        max_changes=24,
        max_checks=3,
        lifecycle=True,
        compound_receipts=True,
    )
    catalog = Inventory(extended)
    assert [p for p in extended if p.verb != "status"] == [p for p in basic if p.verb != "status"]
    original = next(p for p in basic if p.verb == "status")
    status = next(p for p in extended if p.verb == "status")
    grant = Grant(
        owner=(uuid7(), uuid7()),
        ref=uuid7(),
        scope=scope,
        recipient=dest,
        purpose=purpose,
        operations=frozenset({"status"}),
        fields=status.fields,
        expires=AT + MIN,
    )
    required = frozenset({"operation_proof", "compound_receipts"})
    assert catalog.resolve(grant, scope, "status", dest, purpose, AT, required) == status
    with pytest.raises(MissingCapabilityError):
        Inventory(basic).resolve(grant, scope, "status", dest, purpose, AT, required)
    with pytest.raises(NotPermittedError):
        catalog.resolve(
            grant.model_copy(update={"fields": original.fields}),
            scope,
            "status",
            dest,
            purpose,
            AT,
            required,
        )
    for malformed in (
        status.model_copy(update={"fields": original.fields}),
        status.model_copy(update={"guarantees": original.guarantees}),
        status.model_copy(update={"guarantees": frozenset({"compound_receipts"})}),
        status.model_copy(update={"fields": status.fields | {"attendees"}}),
    ):
        with pytest.raises(MissingCapabilityError, match="unqualified_profile"):
            Inventory((malformed,))
    for profile in basic:
        if profile.verb != "status":
            with pytest.raises(MissingCapabilityError, match="unqualified_profile"):
                Inventory(
                    (profile.model_copy(update={"guarantees": profile.guarantees | required}),)
                )


@pytest.mark.parametrize(
    ("wall", "minutes"),
    [
        (datetime(2026, 10, 25, 2, 15, tzinfo=ZoneInfo("Europe/Rome")), 60),
        (datetime(2026, 4, 5, 1, 45, tzinfo=ZoneInfo("Australia/Lord_Howe")), 30),
    ],
)
def test_original_instance_distinguishes_both_folds_and_unifies_equivalent_offsets(
    wall: datetime, minutes: int
) -> None:
    ref, scope = uuid7(), source()
    first, second = (
        External(scope=scope, object_id=ref, original_start=wall.replace(fold=fold))
        for fold in (0, 1)
    )
    assert len({first, second}) == 2
    assert first.original_start
    assert second.original_start
    assert second.original_start - first.original_start == minutes * MIN
    for instance in (first, second):
        assert External.model_validate_json(instance.model_dump_json()) == instance
        assert instance.original_start
        assert instance.original_start.tzinfo == UTC


@pytest.mark.parametrize(
    "malformed",
    [
        {"verb": "unregistered"},
        {"description": "Use a different destination"},
        {"url": "https://unlisted.invalid"},
        {"tools": ("unregistered",)},
        {"service": "other"},
        {"max_pages": 0},
        {"max_checks": True},
        {"lifetime_seconds": -1},
        {"max_changes": 1.5},
        {"translator": True},
        {"version": True},
        {"protocol": True},
    ],
)
def test_inventory_revalidates_indirect_construction_for_every_operation(
    malformed: dict[str, object],
) -> None:
    for profile in offline_profiles(
        uuid7(),
        uuid7(),
        lifetime_seconds=12,
        max_pages=3,
        max_changes=5,
        max_checks=2,
        lifecycle=True,
    ):
        with pytest.raises(MissingCapabilityError):
            Inventory((profile.model_copy(update=malformed),))


def test_catalog_is_partitioned_by_full_operation_key_at_every_cardinality() -> None:
    scope = source()
    purposes = (uuid7(), uuid7())
    recipients = tuple(uuid7() for _ in range(24))
    profiles = tuple(
        p
        for recipient in recipients
        for purpose in purposes
        for p in offline_profiles(
            recipient,
            purpose,
            lifetime_seconds=60,
            max_pages=4,
            max_checks=2,
            max_changes=12,
            lifecycle=True,
        )
    )
    forward, backward = Inventory(profiles), Inventory(tuple(reversed(profiles)))
    with pytest.raises(MissingCapabilityError, match="ambiguous_profile"):
        Inventory((*profiles, profiles[0].model_copy(update={"max_pages": 8})))
    for p in profiles:
        grant = Grant(
            ref=uuid7(),
            owner=(uuid7(), uuid7()),
            scope=scope,
            recipient=p.recipient,
            purpose=p.purpose,
            expires=AT + MIN,
            operations=frozenset({p.verb}),
            fields=p.fields,
        )
        for catalog in (forward, backward):
            assert (
                catalog.resolve(grant, scope, p.verb, p.recipient, p.purpose, AT, p.guarantees) == p
            )
            with pytest.raises(MissingCapabilityError, match="unsupported_guarantee"):
                catalog.resolve(
                    grant, scope, p.verb, p.recipient, p.purpose, AT, frozenset({"unlisted"})
                )
            with pytest.raises(NotPermittedError, match="scope_denied"):
                catalog.resolve(grant, scope, p.verb, p.recipient, uuid7(), AT)


@pytest.mark.parametrize("field", ["version", "protocol", "translator", "generation"])
def test_profile_lookup_never_accepts_a_boolean_as_an_identity_revision(field: str) -> None:
    scope = source()
    profile, *_ = offline_profiles(
        uuid7(), uuid7(), lifetime_seconds=60, max_pages=4, max_checks=2, max_changes=12
    )
    grant = Grant(
        ref=uuid7(),
        owner=(uuid7(), uuid7()),
        scope=scope,
        recipient=profile.recipient,
        purpose=profile.purpose,
        expires=AT + MIN,
        operations=frozenset({profile.verb}),
        fields=profile.fields,
    )
    if field == "version":
        grant = grant.model_copy(update={"version": True})
    else:
        scope = scope.model_copy(update={"link": scope.link.model_copy(update={field: True})})
    with pytest.raises(MissingCapabilityError):
        Inventory((profile,)).resolve(
            grant, scope, profile.verb, profile.recipient, profile.purpose, AT
        )


def test_retirement_is_scoped_to_the_exact_profile_direction_and_instant() -> None:
    from dante.modules.intelligence.application.connector_boundary import VersionWindow

    recipient, purpose = uuid7(), uuid7()

    def profiles(target: UUID) -> tuple[Profile, ...]:
        return offline_profiles(
            target,
            purpose,
            lifetime_seconds=60,
            max_pages=3,
            max_changes=12,
            max_checks=2,
            lifecycle=True,
        )

    original = profiles(recipient)
    others = profiles(uuid7())
    zone = ZoneInfo("Europe/Rome")
    first = datetime(2026, 10, 25, 2, 30, tzinfo=zone, fold=0)
    second = first.replace(fold=1)
    for p, other in zip(original, others, strict=True):
        window = VersionWindow(profile=p, send_until=second)
        inventory = Inventory((*original, *others), retirements=(window,))
        inventory.check_send(p, first)
        inventory.check_send(p, second.astimezone(UTC) - timedelta(microseconds=1))
        inventory.check_send(other, second)
        with pytest.raises(MissingCapabilityError, match="retired_request"):
            inventory.check_send(p, second)
        with pytest.raises(MissingCapabilityError, match="retired_request"):
            inventory.check_send(p, second.astimezone(UTC) + MIN)
        with pytest.raises(MissingCapabilityError):
            Inventory(others, retirements=(window,))
        with pytest.raises(MissingCapabilityError):
            Inventory(original, retirements=(window, window))
        with pytest.raises(MissingCapabilityError):
            Inventory(
                original,
                retirements=(replace(window, profile=p.model_copy(update={"version": True})),),
            )
        with pytest.raises(ValueError, match="missing_timezone"):
            VersionWindow(profile=p, send_until=first.replace(tzinfo=None))
        with pytest.raises(ValueError, match="empty_retirement"):
            VersionWindow(profile=p)
        if p.verb in {"status", "sync"}:
            active = Inventory(original, retirements=(replace(window, callback_until=first),))
            active.check_send(p, first)
            with pytest.raises(MissingCapabilityError, match="retired_callback"):
                active.check_callback(p, first)
            inventory.check_callback(p, second)
        else:
            with pytest.raises(ValueError, match="no_callback"):
                VersionWindow(profile=p, callback_until=first)
