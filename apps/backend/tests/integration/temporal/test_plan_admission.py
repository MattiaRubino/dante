"""B12-C reviewed direct and pending single Schedule moves use canonical B04-D truth."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any, TypedDict
from uuid import UUID, uuid7

import psycopg
import pytest
from tests.integration.temporal.support.life_area import ensure_test_life_area
from tests.integration.temporal.test_schedule_create import _seed_self_person

from dante.modules.temporal.activity import TemporalActivityApplication
from dante.modules.temporal.movement_policy import (
    MovementPolicyApplication,
    MovementPolicyRule,
)
from dante.modules.temporal.plan_admission import (
    AdmissionResult,
    PlanAdmissionApplication,
    PlanAdmissionReuseError,
    PlanAdmissionStaleError,
    ReviewedMove,
)
from dante.modules.temporal.plan_candidate import PlanCandidateApplication, PlanCandidateView
from dante.modules.temporal.plan_conflict import PlanConflictStateError
from dante.modules.temporal.plan_work import PlanStepInput, PlanWorkApplication
from dante.modules.temporal.schedule import AbsoluteIntervalPlacement
from dante.modules.temporal.temporal_constraint import (
    AbsoluteBoundaryRule,
    TemporalConstraintApplication,
)
from dante.platform.database.references import NativeRef, new_native_ref
from dante.platform.database.runtime import DatabaseRuntime, create_database_runtime

pytestmark = pytest.mark.postgres


class _SearchArgs(TypedDict):
    self_person_ref: NativeRef
    plan_ref: UUID
    step_ref: UUID
    expected_state_ref: UUID


def _review(view: PlanCandidateView, operation_id: str) -> ReviewedMove:
    assert view.placement is not None
    assert view.movement_policy_material_state_ref is not None
    assert view.candidates
    candidate = view.candidates[0]
    return ReviewedMove(
        plan_ref=view.plan_ref,
        step_ref=view.step_ref,
        plan_state_ref=view.plan_state_ref,
        schedule_ref=view.placement.schedule_ref,
        schedule_state_ref=view.placement.material_state_ref,
        policy_state_ref=view.movement_policy_material_state_ref,
        basis_fingerprint=view.basis_fingerprint,
        starts_at=candidate.starts_at,
        ends_at=candidate.ends_at,
        operation_id=operation_id,
    )


@pytest.mark.asyncio
async def test_b12_c_direct_pending_confirmation_and_stale_review(
    migrated_database: Any,
) -> None:
    alice = _seed_self_person(migrated_database)
    bob = _seed_self_person(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    activities = TemporalActivityApplication(runtime.session_factory)
    plans = PlanWorkApplication(runtime.session_factory)
    policies = MovementPolicyApplication(runtime.session_factory)
    constraints = TemporalConstraintApplication(runtime.session_factory)
    search = PlanCandidateApplication(runtime.session_factory)
    admission = PlanAdmissionApplication(runtime.session_factory)
    try:
        start = datetime(2026, 10, 2, 10, tzinfo=UTC)
        created = await activities.create_activity_with_schedule(
            self_person_ref=alice,
            life_area_ref=ensure_test_life_area(migrated_database, alice),
            operation_id="b12c:activity",
            title="Mix",
            placement=AbsoluteIntervalPlacement(start, start + timedelta(hours=1)),
        )
        initial = await plans.create(
            self_person_ref=alice,
            operation_id="b12c:plan",
            title="Album",
        )
        step_ref = new_native_ref()
        plan = await plans.replace(
            self_person_ref=alice,
            plan_ref=initial.plan_ref,
            expected_state_ref=initial.state_ref,
            operation_id="b12c:steps",
            title="Album",
            steps=(PlanStepInput(step_ref, "Mix", created.activity.activity_ref),),
        )
        policy = await policies.create_policy(
            self_person_ref=alice,
            operation_id="b12c:direct-policy",
            schedule_ref=created.schedule.schedule_ref,
            rule=MovementPolicyRule("automatic", "direct"),
        )
        args: _SearchArgs = {
            "self_person_ref": alice,
            "plan_ref": plan.plan_ref,
            "step_ref": step_ref,
            "expected_state_ref": plan.state_ref,
        }
        first = await search.search(**args)
        direct_review = _review(first, str(uuid7()))
        with pytest.raises(LookupError):
            await admission.request(self_ref=bob, review=direct_review)
        first_result, second_result = await asyncio.gather(
            admission.request(self_ref=alice, review=direct_review),
            admission.request(self_ref=alice, review=direct_review),
        )
        assert {first_result.replayed, second_result.replayed} == {False, True}
        result = first_result
        assert result.kind == "committed"
        assert result.placement_state_ref is not None
        assert result.proposal_ref is None
        assert (await admission.request(self_ref=alice, review=direct_review)).replayed is True
        with pytest.raises(PlanAdmissionReuseError):
            await admission.request(
                self_ref=alice,
                review=ReviewedMove(
                    plan_ref=direct_review.plan_ref,
                    step_ref=direct_review.step_ref,
                    plan_state_ref=direct_review.plan_state_ref,
                    schedule_ref=direct_review.schedule_ref,
                    schedule_state_ref=direct_review.schedule_state_ref,
                    policy_state_ref=direct_review.policy_state_ref,
                    basis_fingerprint=direct_review.basis_fingerprint,
                    starts_at=direct_review.starts_at + timedelta(minutes=15),
                    ends_at=direct_review.ends_at + timedelta(minutes=15),
                    operation_id=direct_review.operation_id,
                ),
            )
        moved = await search.search(**args)
        assert moved.placement is not None
        assert moved.placement.material_state_ref == result.placement_state_ref
        assert moved.placement.starts_at == direct_review.starts_at
        with pytest.raises(PlanAdmissionStaleError):
            await admission.request(self_ref=alice, review=_review(first, str(uuid7())))

        stale_constraint_review = _review(await search.search(**args), str(uuid7()))
        await constraints.create_constraint(
            self_person_ref=alice,
            operation_id="b12c:soft-rule",
            subject_native_ref=created.activity.activity_ref,
            rule=AbsoluteBoundaryRule(
                boundary_kind="earliest_start",
                constrained_facet="schedule.start",
                strength="soft",
                boundary_at=start,
            ),
        )
        with pytest.raises(PlanAdmissionStaleError):
            await admission.request(self_ref=alice, review=stale_constraint_review)

        assert policy.material_state_ref is not None
        await policies.revise_policy(
            self_person_ref=alice,
            operation_id="b12c:confirm-policy",
            schedule_ref=created.schedule.schedule_ref,
            expected_material_state_ref=policy.material_state_ref,
            rule=MovementPolicyRule("automatic", "confirmation_required"),
        )
        pending_review = _review(await search.search(**args), str(uuid7()))
        pending = await admission.request(self_ref=alice, review=pending_review)
        assert pending.kind == "pending_confirmation"
        assert pending.proposal_ref is not None
        assert pending.placement_state_ref is None
        assert (await search.search(**args)).placement == moved.placement
        assert (await admission.request(self_ref=alice, review=pending_review)).replayed is True
        accepted = await admission.accept(
            self_ref=alice,
            review=pending_review,
            proposal_ref=pending.proposal_ref,
        )
        assert accepted.kind == "committed"
        assert accepted.placement_state_ref != moved.placement.material_state_ref
        assert (
            await admission.accept(
                self_ref=alice,
                review=pending_review,
                proposal_ref=pending.proposal_ref,
            )
        ).replayed is True
        current = await search.search(**args)
        assert current.placement is not None
        assert current.placement.material_state_ref == accepted.placement_state_ref

        stale_policy_review = _review(await search.search(**args), str(uuid7()))
        stale_policy_proposal = await admission.request(self_ref=alice, review=stale_policy_review)
        assert stale_policy_proposal.proposal_ref is not None
        await policies.revise_policy(
            self_person_ref=alice,
            operation_id="b12c:blocked-policy",
            schedule_ref=created.schedule.schedule_ref,
            expected_material_state_ref=(
                await policies.get_policy(
                    self_person_ref=alice,
                    schedule_ref=created.schedule.schedule_ref,
                )
            ).material_state_ref,
            rule=MovementPolicyRule("blocked", "direct"),
        )
        with pytest.raises(PlanAdmissionStaleError):
            await admission.accept(
                self_ref=alice,
                review=stale_policy_review,
                proposal_ref=stale_policy_proposal.proposal_ref,
            )
        current = await search.search(**args)
        assert current.placement is not None
        assert current.placement.material_state_ref == accepted.placement_state_ref

        await plans.replace(
            self_person_ref=alice,
            plan_ref=plan.plan_ref,
            expected_state_ref=plan.state_ref,
            operation_id="b12c:revised-plan",
            title="Album revisited",
            steps=(PlanStepInput(step_ref, "Mix", created.activity.activity_ref),),
        )
        with pytest.raises(PlanConflictStateError):
            await admission.request(self_ref=alice, review=_review(first, str(uuid7())))
    finally:
        await runtime.engine.dispose()


@asynccontextmanager
async def _reviewable(
    migrated_database: Any, *, direct: bool
) -> AsyncIterator[tuple[DatabaseRuntime, _SearchArgs]]:
    actor = _seed_self_person(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    factory = runtime.session_factory
    try:
        start = datetime(2027, 3, 10, 11, tzinfo=UTC)
        item = await TemporalActivityApplication(factory).create_activity_with_schedule(
            self_person_ref=actor,
            life_area_ref=ensure_test_life_area(migrated_database, actor),
            operation_id=str(uuid7()),
            title="Ceramica",
            placement=AbsoluteIntervalPlacement(start, start + timedelta(minutes=45)),
        )
        plans = PlanWorkApplication(factory)
        initial = await plans.create(
            self_person_ref=actor, operation_id=str(uuid7()), title="Argilla"
        )
        step = new_native_ref()
        plan = await plans.replace(
            self_person_ref=actor,
            plan_ref=initial.plan_ref,
            expected_state_ref=initial.state_ref,
            operation_id=str(uuid7()),
            title="Argilla",
            steps=(PlanStepInput(step, "Ceramica", item.activity.activity_ref),),
        )
        await MovementPolicyApplication(factory).create_policy(
            self_person_ref=actor,
            operation_id=str(uuid7()),
            schedule_ref=item.schedule.schedule_ref,
            rule=MovementPolicyRule("automatic", "direct" if direct else "confirmation_required"),
        )
        args: _SearchArgs = {
            "self_person_ref": actor,
            "plan_ref": plan.plan_ref,
            "step_ref": step,
            "expected_state_ref": plan.state_ref,
        }
        yield runtime, args
    finally:
        await runtime.engine.dispose()


@pytest.mark.asyncio
@pytest.mark.parametrize("phase", ["substitute", "request", "accept"])
async def test_review_binds_the_selected_interval_and_recovers_racing_decisions(
    migrated_database: Any, monkeypatch: pytest.MonkeyPatch, phase: str
) -> None:
    async with _reviewable(migrated_database, direct=phase == "request") as (runtime, args):
        actor = args["self_person_ref"]
        factory = runtime.session_factory
        search = PlanCandidateApplication(factory)
        view = await search.search(**args)
        review = _review(view, str(uuid7()))
        admission = PlanAdmissionApplication(factory)
        proposal = None
        if phase != "request":
            pending = await admission.request(self_ref=actor, review=review)
            assert pending.kind == "pending_confirmation"
            assert pending.placement_state_ref is None
            proposal = pending.proposal_ref
            assert proposal is not None
            if phase == "substitute":
                for alternative in view.candidates[1:]:
                    other = replace(
                        review, starts_at=alternative.starts_at, ends_at=alternative.ends_at
                    )
                    with pytest.raises(PlanAdmissionReuseError):
                        await admission.accept(self_ref=actor, review=other, proposal_ref=proposal)
                assert len(view.candidates) > 1
                assert (await search.search(**args)).placement == view.placement

        async def submit(service: PlanAdmissionApplication) -> AdmissionResult:
            if proposal is None:
                return await service.request(self_ref=actor, review=review)
            return await service.accept(self_ref=actor, review=review, proposal_ref=proposal)

        if phase == "substitute":
            won, recovered = await asyncio.gather(submit(admission), submit(admission))
            if won.replayed:
                won, recovered = recovered, won
        else:
            # Commit the competing transaction after the empty receipt check
            # but before the losing caller reads the now superseded basis.
            contender = PlanAdmissionApplication(factory)
            current = contender._current
            winners: list[AdmissionResult] = []

            async def interleave(owner: NativeRef, original: ReviewedMove) -> PlanCandidateView:
                winners.append(await submit(admission))
                return await current(owner, original)

            monkeypatch.setattr(contender, "_current", interleave)
            recovered = await submit(contender)
            (won,) = winners

        assert not won.replayed
        assert won.kind == "committed"
        assert recovered == replace(won, replayed=True)
        assert await submit(PlanAdmissionApplication(factory)) == recovered
        final = (await search.search(**args)).placement
        assert final
        assert final.material_state_ref == won.placement_state_ref
        assert (final.starts_at, final.ends_at) == (review.starts_at, review.ends_at)

        database = migrated_database
        with psycopg.connect(
            **database.connection_kwargs("dante_migrator", database.cluster.migrator_password)
        ) as conn:
            conn.execute("SET ROLE dante_owner")
            requests = conn.execute(
                """SELECT operation_id, proposal_ref, result_kind, resulting_placement_material_state_ref
                   FROM dante.schedule_move_request_operation
                   WHERE self_person_ref=%s AND schedule_ref=%s""",
                (actor, review.schedule_ref),
            ).fetchall()
            decisions = conn.execute(
                """SELECT operation_id, proposal_ref, resulting_placement_material_state_ref
                   FROM dante.schedule_move_accept_operation
                   WHERE self_person_ref=%s AND schedule_ref=%s""",
                (actor, review.schedule_ref),
            ).fetchall()
            history = conn.execute(
                """SELECT material_state_ref, current_until_at IS NULL
                   FROM dante.schedule_placement_current_history WHERE schedule_ref=%s
                   ORDER BY current_from_at""",
                (review.schedule_ref,),
            ).fetchall()
        op = "b12c:" + review.operation_id
        if proposal is None:
            assert requests == [(op, None, "committed", won.placement_state_ref)]
            assert not decisions
        else:
            assert requests == [(op, proposal, "pending_confirmation", None)]
            assert decisions == [
                ("b12c-confirm:" + review.operation_id, proposal, won.placement_state_ref)
            ]
        assert history == [(review.schedule_state_ref, False), (won.placement_state_ref, True)]


@pytest.mark.asyncio
@pytest.mark.parametrize("phase", ["direct", "proposal", "decision"])
@pytest.mark.parametrize("committed", [True, False])
async def test_lost_commit_reconciles_only_the_requested_phase(
    migrated_database: Any, phase: str, committed: bool
) -> None:
    from sqlalchemy.exc import DBAPIError
    from tests.integration.commit_support import lost_commit

    async with _reviewable(migrated_database, direct=phase == "direct") as (runtime, args):
        actor = args["self_person_ref"]
        search = PlanCandidateApplication(runtime.session_factory)
        before = await search.search(**args)
        review = _review(before, str(uuid7()))
        original = PlanAdmissionApplication(runtime.session_factory)
        proposal = None
        statement = "dante.request_self_plan_candidate_move("
        if phase == "decision":
            proposal = (await original.request(self_ref=actor, review=review)).proposal_ref
            assert proposal is not None
            statement = "dante.accept_self_plan_candidate_move("

        async def submit() -> AdmissionResult:
            app = PlanAdmissionApplication(runtime.session_factory)
            if proposal is None:
                return await app.request(self_ref=actor, review=review)
            return await app.accept(self_ref=actor, review=review, proposal_ref=proposal)

        recovered = None
        with lost_commit(runtime.engine, statement, committed=committed):
            if committed:
                recovered = await submit()
                assert recovered.replayed
            else:
                with pytest.raises(DBAPIError) as lost:
                    await submit()
                assert lost.value.connection_invalidated
        observed = (await search.search(**args)).placement
        if not committed or phase == "proposal":
            assert observed == before.placement
        else:
            assert observed is not None
            assert recovered is not None
            assert observed.material_state_ref == recovered.placement_state_ref
        explicit = await submit()
        assert explicit.replayed is committed
        if recovered:
            assert explicit == recovered
        assert await submit() == replace(explicit, replayed=True)
        if phase == "proposal":
            assert explicit.kind == "pending_confirmation"
            assert explicit.proposal_ref is not None
            assert explicit.placement_state_ref is None
            assert (await search.search(**args)).placement == before.placement
        else:
            assert explicit.kind == "committed"
            assert explicit.proposal_ref == proposal
            current = (await search.search(**args)).placement
            assert current is not None
            assert current.material_state_ref == explicit.placement_state_ref


@pytest.mark.asyncio
async def test_stale_read_only_recovery_cannot_disprove_a_committed_move(
    migrated_database: Any,
) -> None:
    from sqlalchemy.exc import DBAPIError
    from tests.integration.commit_support import lost_commit

    async with _reviewable(migrated_database, direct=False) as (runtime, args):
        actor = args["self_person_ref"]
        search = PlanCandidateApplication(runtime.session_factory)
        review = _review(await search.search(**args), str(uuid7()))
        service = PlanAdmissionApplication(runtime.session_factory)
        proposal = (await service.request(self_ref=actor, review=review)).proposal_ref
        assert proposal is not None
        check = """SELECT resulting_placement_material_state_ref
                   FROM dante.schedule_move_accept_operation WHERE proposal_ref=%s"""
        db = migrated_database
        with psycopg.connect(
            **db.connection_kwargs("dante_migrator", db.cluster.migrator_password)
        ) as observer:
            observer.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            observer.execute("SET ROLE dante_owner")
            row = observer.execute("SELECT pg_export_snapshot()").fetchone()
            assert row
            with (
                lost_commit(
                    runtime.engine,
                    "dante.accept_self_plan_candidate_move(",
                    committed=True,
                    stale_snapshot=row[0],
                ),
                pytest.raises(DBAPIError) as lost,
            ):
                await service.accept(self_ref=actor, review=review, proposal_ref=proposal)
            assert lost.value.connection_invalidated
            assert not observer.execute(check, (proposal,)).fetchall()
            observer.commit()
            observer.execute("SET ROLE dante_owner")
            evidence = observer.execute(check, (proposal,)).fetchall()
            assert len(evidence) == 1
            replay = await service.accept(self_ref=actor, review=review, proposal_ref=proposal)
            assert replay.replayed
            assert replay.placement_state_ref == evidence[0][0]
            assert observer.execute(check, (proposal,)).fetchall() == evidence
