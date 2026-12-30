"""B12-C reviewed single-candidate admission through guarded PostgreSQL B04-D."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol, cast
from uuid import UUID, uuid7

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.sql.elements import TextClause

from dante.modules.temporal.placement_read import (
    HistoricalPlacementSession,
    PlacementWindow,
    current_placement,
)
from dante.modules.temporal.plan_candidate import PlanCandidateApplication, PlanCandidateView
from dante.modules.temporal.plan_conflict import PlanConflictStateError
from dante.platform.database.references import NativeRef
from dante.platform.database.runtime import commit_outcome_unknown, writable_primary


class PlanAdmissionStaleError(RuntimeError):
    """The reviewed evidence or candidate is no longer current."""


class PlanAdmissionBlockedError(RuntimeError):
    """Current policy or hard rule blocks this single move."""


class PlanAdmissionNotFoundError(LookupError):
    """Reviewed Plan/Step or pending proposal is unavailable in self scope."""


class _MissingReceiptError(PlanAdmissionNotFoundError):
    """The owner found no earlier receipt for this operation and phase."""


class PlanAdmissionReuseError(RuntimeError):
    """The operation id was reused for a different review intent."""


@dataclass(frozen=True, slots=True)
class ReviewedMove:
    plan_ref: UUID
    step_ref: UUID
    plan_state_ref: UUID
    schedule_ref: UUID
    schedule_state_ref: UUID
    policy_state_ref: UUID
    basis_fingerprint: str
    starts_at: datetime
    ends_at: datetime
    operation_id: str


@dataclass(frozen=True, slots=True)
class AdmissionResult:
    kind: Literal["committed", "pending_confirmation"]
    schedule_ref: UUID
    proposal_ref: UUID | None
    placement_state_ref: UUID | None
    replayed: bool
    current: PlacementWindow | None = None


class DecisionFollowUp(Protocol):
    """Server-side participant in a single native acceptance transaction."""

    def terms(self, owner: NativeRef) -> tuple[str, ...]: ...

    async def authorize(self, db: AsyncSession) -> None: ...

    async def complete(
        self,
        db: AsyncSession,
        review: ReviewedMove,
        proposal: UUID,
        placement: UUID,
        fingerprint: str,
        *,
        replay: bool,
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class _Decision:
    participant: DecisionFollowUp
    review: ReviewedMove
    proposal: UUID
    fingerprint: str


_REQUEST = text("""
SELECT * FROM dante.request_self_plan_candidate_move(
  :self_ref,:operation_id,:fingerprint,:plan_ref,:step_ref,:plan_state_ref,
  :schedule_ref,:schedule_state_ref,:policy_state_ref,:starts_at,:ends_at,
  CAST(:dependencies AS jsonb),CAST(:constraints AS jsonb),:proposal_ref,:resulting_ref,:replay_only
)
""")
# Checking membership in the current candidate set cannot identify the one
# interval reviewed by the owner. Replay the original request under its Plan
# lock and feed only its exact pending proposal into the acceptance function.
# One statement, including on replay. The first call can never create a move.
_ACCEPT = text("""
WITH original AS MATERIALIZED (
  SELECT proposal_ref
  FROM dante.request_self_plan_candidate_move(
    :self_ref,:operation_id,:request_fingerprint,:plan_ref,:step_ref,:plan_state_ref,
    :schedule_ref,:schedule_state_ref,:policy_state_ref,:starts_at,:ends_at,
    '[]'::jsonb,'[]'::jsonb,NULL::uuid,NULL::uuid,true
  )
  WHERE result_kind = 'pending_confirmation' AND proposal_ref = :proposal_ref
)
SELECT decision.* FROM original
CROSS JOIN LATERAL dante.accept_self_plan_candidate_move(
  :self_ref,:operation_id,:fingerprint,:plan_ref,:step_ref,:plan_state_ref,
  :schedule_ref,:schedule_state_ref,:policy_state_ref,
  CAST(:dependencies AS jsonb),CAST(:constraints AS jsonb),original.proposal_ref,:replay_only
) AS decision
""")


def _fingerprint(
    review: ReviewedMove, proposal_ref: UUID | None = None, terms: tuple[str, ...] | None = None
) -> str:
    payload: dict[str, object] = {
        "plan": str(review.plan_ref),
        "step": str(review.step_ref),
        "plan_state": str(review.plan_state_ref),
        "schedule": str(review.schedule_ref),
        "schedule_state": str(review.schedule_state_ref),
        "policy": str(review.policy_state_ref),
        "basis": review.basis_fingerprint,
        "interval": [review.starts_at.isoformat(), review.ends_at.isoformat()],
        "proposal": str(proposal_ref) if proposal_ref else None,
    }
    if terms is not None:
        payload["follow_up"] = terms
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _error(exc: DBAPIError) -> Exception:
    origin = exc.orig
    code = getattr(origin, "sqlstate", None)
    name = getattr(getattr(origin, "diag", None), "constraint_name", None)
    if name == "candidate_receipt_absent":
        return _MissingReceiptError("No prior operation receipt.")
    if name in {
        "schedule_move_automation_blocked",
        "schedule_move_hard_constraint_violation",
        "schedule_move_not_evaluable",
    }:
        return PlanAdmissionBlockedError("Policy or hard Temporal Constraint blocks the move.")
    if name in {
        "schedule_move_expected_state",
        "schedule_move_policy_state",
        "uq_schedule_move_accept_operation_proposal_ref",
    } or code in {"40001", "40P01", "23514"}:
        return PlanAdmissionStaleError("Reviewed evidence changed. Refresh and choose again.")
    if code == "23505":
        return PlanAdmissionReuseError("Operation id already belongs to a different review.")
    if code == "23503":
        return PlanAdmissionNotFoundError("Plan or pending proposal unavailable.")
    return PlanAdmissionStaleError("Reviewed move could not be admitted safely.")


def _basis(view: PlanCandidateView) -> tuple[str, str]:
    dependencies = json.dumps(
        [
            [
                str(item.dependency_ref),
                str(item.state_ref),
                str(item.prerequisite_step_ref),
                str(item.dependent_step_ref),
                item.evaluation_code,
                str(item.actual_material_state_ref) if item.actual_material_state_ref else None,
                str(item.outcome_material_state_ref) if item.outcome_material_state_ref else None,
            ]
            for item in sorted(view.all_dependencies, key=lambda item: item.dependency_ref)
        ],
        separators=(",", ":"),
    )
    constraints = json.dumps(
        [
            [str(ref), str(state) if state else None]
            for ref, state in sorted(view.constraint_states)
        ],
        separators=(",", ":"),
    )
    return dependencies, constraints


class PlanAdmissionApplication:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._candidates = PlanCandidateApplication(session_factory)

    async def _execute(
        self, sql: TextClause, values: dict[str, object], decision: _Decision | None
    ) -> dict[str, object]:
        async def run(db: AsyncSession, params: dict[str, object]) -> dict[str, object] | None:
            if isinstance(db, HistoricalPlacementSession):
                raise PlanAdmissionBlockedError("Placement history incomplete.")
            if decision:
                await decision.participant.authorize(db)
            result = (await db.execute(sql, params)).mappings().one_or_none()
            if result is None:
                return None
            if params["replay_only"] and not result["replayed"]:
                raise PlanAdmissionStaleError("Expected an existing receipt.")
            if decision:
                if (
                    result["proposal_ref"] != decision.proposal
                    or result["schedule_ref"] != decision.review.schedule_ref
                    or result["previous_placement_material_state_ref"]
                    != decision.review.schedule_state_ref
                ):
                    raise PlanAdmissionStaleError("Unexpected decision receipt.")
                await decision.participant.complete(
                    db,
                    decision.review,
                    decision.proposal,
                    result["placement_material_state_ref"],
                    decision.fingerprint,
                    replay=result["replayed"],
                )
            row = dict(result)
            if result["placement_material_state_ref"] is not None:
                row["current"] = await current_placement(
                    db, cast(UUID, params["self_ref"]), result["schedule_ref"]
                )
            return row

        ready_to_commit = False
        try:
            async with self._session_factory() as session, session.begin():
                result = await run(session, values)
                if result is None:
                    raise PlanAdmissionNotFoundError("Reviewed pending move unavailable.")
                ready_to_commit = True
                return result
        except DBAPIError as exc:
            if ready_to_commit and commit_outcome_unknown(exc):
                if values["replay_only"]:
                    raise
                # A fresh transaction may prove this exact phase. An empty
                # result is not proof of rollback and must not reopen admission.
                try:
                    async with self._session_factory.begin() as probe:
                        if await writable_primary(probe):
                            row = await run(probe, {**values, "replay_only": True})
                            if row is not None:
                                return row
                except SQLAlchemyError:
                    raise exc from None
                raise
            raise _error(exc) from exc
        except SQLAlchemyError as exc:
            raise PlanAdmissionStaleError("Move transaction could not complete safely.") from exc

    async def _current(self, self_ref: NativeRef, review: ReviewedMove) -> PlanCandidateView:
        view = await self._candidates.search(
            self_person_ref=self_ref,
            plan_ref=review.plan_ref,
            step_ref=review.step_ref,
            expected_state_ref=review.plan_state_ref,
        )
        if (
            view.basis_fingerprint != review.basis_fingerprint
            or view.placement is None
            or view.placement.schedule_ref != review.schedule_ref
            or view.placement.material_state_ref != review.schedule_state_ref
            or view.movement_policy_material_state_ref != review.policy_state_ref
            or view.basis_status != "supported"
            or view.solver_status != "OPTIMAL"
            or not any(
                item.starts_at == review.starts_at and item.ends_at == review.ends_at
                for item in view.candidates
            )
        ):
            raise PlanAdmissionStaleError("Candidate or evidence changed. Search again.")
        if view.movement_policy_status != "automatic":
            raise PlanAdmissionBlockedError("Current Movement Policy blocks this move.")
        return view

    async def _admit(
        self,
        self_ref: NativeRef,
        review: ReviewedMove,
        proposal_ref: UUID | None,
        follow_up: DecisionFollowUp | None,
        *,
        receipt_only: bool = False,
    ) -> dict[str, object]:
        decision = None
        if follow_up is not None:
            # An independently acceptable proposal cannot promise a compound
            # effect. Only an explicit decision can opt into this transaction.
            if proposal_ref is None:
                raise PlanAdmissionBlockedError("Follow-up requires an explicit decision.")
            terms = follow_up.terms(self_ref)
            decision = _Decision(
                follow_up, review, proposal_ref, _fingerprint(review, proposal_ref, terms)
            )
        statement = _REQUEST if proposal_ref is None else _ACCEPT
        values: dict[str, object] = {
            "self_ref": self_ref,
            "operation_id": review.operation_id,
            "fingerprint": decision.fingerprint if decision else _fingerprint(review, proposal_ref),
            "plan_ref": review.plan_ref,
            "step_ref": review.step_ref,
            "plan_state_ref": review.plan_state_ref,
            "schedule_ref": review.schedule_ref,
            "schedule_state_ref": review.schedule_state_ref,
            "policy_state_ref": review.policy_state_ref,
            "starts_at": review.starts_at,
            "ends_at": review.ends_at,
            "dependencies": "[]",
            "constraints": "[]",
            "proposal_ref": proposal_ref if proposal_ref is not None else uuid7(),
            "replay_only": True,
        }
        if proposal_ref is None:
            values["resulting_ref"] = uuid7()
        else:
            values["request_fingerprint"] = _fingerprint(review)

        try:
            return await self._execute(statement, values, decision)
        except _MissingReceiptError:
            if receipt_only:
                raise PlanAdmissionNotFoundError("No matching acceptance receipt.") from None
        try:
            current = await self._current(self_ref, review)
        except (PlanAdmissionStaleError, PlanConflictStateError) as changed:
            # Another caller may have committed between lookup and search.
            # Only a matching receipt can override the stale-basis result.
            try:
                return await self._execute(statement, values, decision)
            except _MissingReceiptError:
                raise changed from None
        values["dependencies"], values["constraints"] = _basis(current)
        values["replay_only"] = False
        return await self._execute(statement, values, decision)

    async def request(
        self,
        *,
        self_ref: NativeRef,
        review: ReviewedMove,
        follow_up: DecisionFollowUp | None = None,
    ) -> AdmissionResult:
        row = await self._admit(self_ref, review, None, follow_up)
        return AdmissionResult(
            kind=cast(Literal["committed", "pending_confirmation"], str(row["result_kind"])),
            schedule_ref=UUID(str(row["schedule_ref"])),
            proposal_ref=UUID(str(row["proposal_ref"])) if row["proposal_ref"] else None,
            placement_state_ref=UUID(str(row["placement_material_state_ref"]))
            if row["placement_material_state_ref"]
            else None,
            replayed=bool(row["replayed"]),
            current=cast(PlacementWindow | None, row.get("current")),
        )

    async def accept(
        self,
        *,
        self_ref: NativeRef,
        review: ReviewedMove,
        proposal_ref: UUID,
        follow_up: DecisionFollowUp | None = None,
    ) -> AdmissionResult:
        return await self._accept(self_ref, review, proposal_ref, follow_up, receipt_only=False)

    async def replay_acceptance(
        self,
        *,
        self_ref: NativeRef,
        review: ReviewedMove,
        proposal_ref: UUID,
        follow_up: DecisionFollowUp | None = None,
    ) -> AdmissionResult:
        """Internal redelivery. A pending proposal is never authority to move it."""
        return await self._accept(self_ref, review, proposal_ref, follow_up, receipt_only=True)

    async def _accept(
        self,
        self_ref: NativeRef,
        review: ReviewedMove,
        proposal_ref: UUID,
        follow_up: DecisionFollowUp | None,
        *,
        receipt_only: bool,
    ) -> AdmissionResult:
        if not isinstance(proposal_ref, UUID):
            raise PlanAdmissionNotFoundError("Reviewed pending move unavailable.")
        row = await self._admit(
            self_ref, review, proposal_ref, follow_up, receipt_only=receipt_only
        )
        return AdmissionResult(
            kind="committed",
            schedule_ref=UUID(str(row["schedule_ref"])),
            proposal_ref=proposal_ref,
            placement_state_ref=UUID(str(row["placement_material_state_ref"])),
            replayed=bool(row["replayed"]),
            current=cast(PlacementWindow | None, row.get("current")),
        )
