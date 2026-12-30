"""One projection per destination. No raw material in exposure receipts."""

import json
from collections.abc import Callable, Hashable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from hashlib import sha256
from threading import Lock
from uuid import UUID, uuid7

from ..contracts import context as c
from ..contracts.references import NativeRefBinding
from ..contracts.retrieval import RetrievalPlan
from .conversation import Selection
from .dialogue import Turn
from .evidence import dialogue_objective, plan_for_dialogue
from .gateway import Manifest
from .interpretation_profiles import home_profile, profile_validator, response_format


@dataclass(frozen=True, slots=True)
class Volume:
    fragments: int
    octets: int
    tokens: int

    def __post_init__(self) -> None:
        if any(type(n) is not int or n < 0 for n in (self.fragments, self.octets, self.tokens)):
            raise ValueError("unmeasured context")

    def fits(
        self, limits: c.ContextResourceConstraints, window: int, output: int, margin: int
    ) -> bool:
        return (
            all(type(n) is int for n in (window, output, margin))
            and 0 <= self.fragments <= limits.max_fragments
            and self.octets <= limits.max_bytes
            and self.tokens <= limits.max_estimated_tokens
            and min(output, margin) >= 0
            and self.tokens + output + margin <= window
        )


class AcquisitionBudget:
    """One cumulative allowance for all readers of one operation, including retries."""

    def __init__(self, *, pages: int, items: int, deadline: datetime):
        if (
            type(pages) is not int
            or type(items) is not int
            or min(pages, items) < 0
            or deadline.utcoffset() is None
        ):
            raise ValueError("invalid acquisition limits")
        self._remaining = (pages, items)
        self._deadline = deadline.astimezone(UTC)
        self._seen: set[tuple[Hashable, UUID, bytes, str | None]] = set()
        self._lock = Lock()

    def live(self, now: datetime) -> bool:
        return now.utcoffset() is not None and now.astimezone(UTC) < self._deadline

    def reserve(
        self,
        need: Hashable,
        scope: UUID,
        revision: bytes,
        page: str | None,
        *,
        items: int,
        now: datetime,
    ) -> bool:
        # The reader supplies the semantic need, never an attempt identifier.
        key = (need, scope, revision, page)
        with self._lock:
            pages, remaining = self._remaining
            if (
                not revision
                or not self.live(now)
                or key in self._seen
                or pages < 1
                or type(items) is not int
                or not 0 <= items <= remaining
            ):
                return False
            self._seen.add(key)
            self._remaining = (pages - 1, remaining - items)
            return True


def evaluate_states(
    plan: c.ContextPlan,
    states: tuple[c.NeedReadiness, ...],
    *,
    now: datetime,
    recoverable: frozenset[UUID] = frozenset(),
    limitations: tuple[str, ...] = (),
) -> c.ContextReadiness:
    """A missing mandatory item cannot be downgraded by omitting it from a view."""
    status = c.InformationNeedStatus
    result = c.ContextReadinessState
    by_id = {entry.need_id: entry.status for entry in states}
    if set(plan.information_need_ids) != by_id.keys() or len(states) != len(by_id):
        raise ValueError("incomplete need partition")
    missing = {
        ref
        for ref, state in by_id.items()
        if state in {status.MISSING, status.SOURCE_UNAVAILABLE, status.PARTIAL}
    }
    flags = set(by_id.values())
    if status.POLICY_BLOCKED in flags:
        state = result.POLICY_BLOCKED
    elif status.SOURCE_RETIRED in flags:
        state = result.INSUFFICIENT
    elif status.STALE in flags:
        state = result.STALE
    elif status.CONFLICTED in flags:
        state = result.CONFLICTED
    elif flags & {status.AMBIGUOUS_TARGET, status.AMBIGUOUS_INTERPRETATION}:
        state = result.NEEDS_CLARIFICATION
    elif (missing & set(plan.protected_need_ids)) - recoverable:
        # Refetching an optional fragment cannot repair a permanent mandatory gap.
        state = result.INSUFFICIENT
    elif missing & recoverable:
        state = result.NEEDS_ACQUISITION
    elif missing and (
        not limitations
        or missing.intersection(plan.protected_need_ids)
        or flags - {status.SATISFIED, status.PARTIAL}
    ):
        state = result.INSUFFICIENT
    elif limitations:
        state = result.PARTIAL_WITH_DECLARED_LIMITATION
    elif flags == {status.SATISFIED}:
        state = result.READY
    else:
        state = result.INSUFFICIENT
    return c.ContextReadiness(uuid7(), plan.plan_id, plan.revision, state, states, now, limitations)


@dataclass(frozen=True, slots=True)
class Audience:
    principal: str
    compartment: str
    purpose: str
    classes: frozenset[str]
    forbidden_sets: tuple[frozenset[str], ...] = ()

    def admits(
        self, plan: c.ContextPlan, fragments: tuple[c.ContextFragment, ...], now: datetime
    ) -> bool:
        if now.utcoffset() is None:
            return False
        now = now.astimezone(UTC)
        union = {
            label
            for item in fragments
            for label in (item.sensitivity, item.derived_sensitivity)
            if label
        }
        return (
            (self.principal, self.compartment, self.purpose)
            == (plan.principal_binding, plan.privacy_compartment, plan.purpose)
            and union <= self.classes
            and not any(group <= union for group in self.forbidden_sets)
            and all(
                item.retrieved_at.astimezone(UTC) <= now
                and (item.valid_until is None or now < item.valid_until.astimezone(UTC))
                and (not item.purpose_restrictions or self.purpose in item.purpose_restrictions)
                and item.currentness not in {c.SourceCurrentness.STALE, c.SourceCurrentness.UNKNOWN}
                for item in fragments
            )
        )

    def rebuild_record(
        self,
        plan: c.ContextPlan,
        fields: frozenset[str],
        at: datetime,
        read: Callable[[c.ContextPlan, frozenset[str]], c.ContextFragment | None],
    ) -> c.RecordContextRepresentation | None:
        """Reacquire one canonical record under the destination's own grant.

        Neither the previous answer nor its ranking or evidence is an input.
        The authorized reader must implement the new principal's field scope.
        A record is data for local composition, never permission to publish.
        """
        if (
            not fields
            or not self.admits(plan, (), at)
            or len(plan.known_targets) != 1
            or plan.actor_binding != self.principal
            or plan.represented_party_binding is not None
            or plan.reality_scope.kind is not c.RealityScopeKind.CANONICAL_CURRENT
            or plan.exclusions
            or plan.unresolved_reference_need_ids
        ):
            return None
        row = read(plan, fields)
        if (
            not row
            or not self.admits(plan, (row,), at)
            or row.source_binding != plan.known_targets[0]
            or row.reality_scope != plan.reality_scope
            or row.reference_binding is not c.ReferenceBindingState.EXACT
            or row.need_ids != plan.information_need_ids
            or row.source_class is not c.SourceRealityClass.CANONICAL_CURRENT
            or row.instruction_provenance is not c.InstructionProvenance.DATA
            or row.currentness is not c.SourceCurrentness.CURRENT
            or row.retrieved_at.astimezone(UTC) != at.astimezone(UTC)
            or not row.source_version_ref
            or row.transformation_lineage
            or row.provenance_refs
            or row.derived_sensitivity
            or row.contradiction_group_ref
            or row.interpretation_frame
            or row.purpose_restrictions != (self.purpose,)
            or not isinstance(row.representation, c.RecordContextRepresentation)
            or {f.name for f in row.representation.fields} != fields
        ):
            return None
        return c.RecordContextRepresentation(
            tuple(sorted(row.representation.fields, key=lambda field: field.name))
        )


@dataclass(frozen=True, slots=True)
class Composition:
    plan: c.ContextPlan
    retrieval: RetrievalPlan
    readiness: c.ContextReadiness
    needs: tuple[c.InformationNeed, ...]
    strategies: tuple[c.ContextStrategy, ...]
    fragments: tuple[c.ContextFragment, ...] = field(repr=False)
    turn: Turn = field(repr=False)
    selection: Selection = field(repr=False)
    stamps: tuple[tuple[UUID, bytes], ...] = field(repr=False)
    audience: Audience

    def faithful(self) -> bool:
        """Check roles, association, order and content after any subsequent reduction."""
        selected = self.selection
        if (
            len(self.fragments) != 2 * len(selected.pairs) + 1
            or len(selected.refs) != len(selected.pairs)
            or len(set(selected.refs)) != len(selected.refs)
            or not (selected.required | selected.counters | frozenset(selected.summaries))
            <= set(selected.refs)
            or len({f.fragment_id for f in self.fragments}) != len(self.fragments)
            or any(
                f.reality_scope != self.plan.reality_scope
                or f.reference_binding is not c.ReferenceBindingState.EXACT
                or f.purpose_restrictions != (self.plan.purpose,)
                or f.sensitivity != "private"
                or f.retrieved_at.astimezone(UTC) != self.readiness.evaluated_at.astimezone(UTC)
                or f.derived_sensitivity is not None
                or f.contradiction_group_ref is not None
                or f.source_version_ref is not None
                or f.interpretation_frame is not None
                or f.provenance_refs
                or f.estimated_tokens is not None
                for f in self.fragments
            )
            or type(selected.trimmed) is not bool
            or self.turn.history_partial is not selected.trimmed
            or selected.insufficient_coverage
            or selected.ambiguous_lists
            or len(selected.summaries) != len(set(selected.summaries))
            or selected.refs != self.turn.source_refs
            or selected.summaries != self.turn.summary_refs
            or len(self.plan.information_need_ids) != 2
            or self.plan.protected_need_ids != self.plan.information_need_ids[:1]
            or self.plan.purpose != self.turn.work.purpose
            or self.plan.objective != dialogue_objective(self.plan.purpose)
            or self.plan.reality_scope != c.RealityScope(c.RealityScopeKind.OPEN_WORLD_ASSERTION)
            or self.plan.known_targets
            or self.plan.interpretation_frame is not None
            or len(self.retrieval.strategy_ids) != 2
            or len(set(self.retrieval.strategy_ids)) != 2
            or self.retrieval != plan_for_dialogue(self.plan, identity=self.retrieval)
            or (self.readiness.need_states, self.needs, self.strategies)
            != _requirements(self.plan, self.retrieval, selected.trimmed)
            or self.readiness.limitations != (("bounded_branch",) if selected.trimmed else ())
            or self.plan.work_id != self.turn.work.work_id
            or self.plan.work_revision != self.turn.work.revision
            or self.plan.privacy_compartment != str(self.turn.scope.conversation)
            or self.plan.principal_binding != str(self.turn.scope.account)
            or self.plan.actor_binding != self.plan.principal_binding
            or self.plan.represented_party_binding is not None
            or self.plan.exclusions
            or self.plan.unresolved_reference_need_ids
        ):
            return False
        current, history = self.plan.information_need_ids
        for index, (ref, pair) in enumerate(zip(selected.refs, selected.pairs, strict=True)):
            ids = (current, history) if ref in selected.required | selected.counters else (history,)
            if pair.position != index + 1:
                return False
            for offset, (role, value) in enumerate(
                (("user", pair.user), ("assistant", pair.assistant))
            ):
                f = self.fragments[2 * index + offset]
                reduced = role == "assistant" and ref in selected.summaries
                if (
                    f.source_binding != NativeRefBinding(ref)
                    or f.source_class is not c.SourceRealityClass.INTERACTION_SESSION
                    or f.currentness is not c.SourceCurrentness.HISTORICAL
                    or f.size_bytes != len(value.encode())
                    or f.need_ids != ids
                    or f.transformation_lineage != ("excerpt" if reduced else "verbatim",)
                    or f.source_standing != role
                    or f.representation != c.TextContextRepresentation(value)
                    or f.instruction_provenance is not c.InstructionProvenance.SOURCE_CONTENT
                ):
                    return False
        last = self.fragments[-1]
        return (
            last.source_binding == NativeRefBinding(self.plan.work_id)
            and last.instruction_provenance is c.InstructionProvenance.CURRENT_USER_INSTRUCTION
            and last.source_standing == "user"
            and last.need_ids == ((current,) if selected.refs else (current, history))
            and last.source_class is c.SourceRealityClass.RUN_WORKING
            and last.currentness is c.SourceCurrentness.CURRENT
            and not last.transformation_lineage
            and last.size_bytes == len(self.turn.text.encode())
            and last.representation == c.TextContextRepresentation(self.turn.text)
        )

    def project(self, profile: Manifest, size: int, now: datetime) -> Projection | None:
        if now.utcoffset() is None:
            return None
        now = now.astimezone(UTC)
        p = self.plan
        ids = p.information_need_ids
        read = self.readiness
        document = profile.route.document
        if (
            len(document.harness_definitions) != 1
            or len(document.provider_binding_definitions) != 1
        ):
            return None
        harness = document.harness_definitions[0]
        output = harness.max_output_tokens
        # A required setting and a conflicting second declaration cannot
        # qualify the same projection, even if the required one is present.
        controls = frozenset(
            item
            for item in document.control_profiles
            if item.partition(":")[0] in {"tool-choice", "schema", "output", "history", "estimator"}
        )
        structured = home_profile(p.purpose)
        output_mode = "text-only-v1"
        history = "branch-v2"
        treatment = "home-authorized-branch"
        schema = "none"
        if structured:
            if (
                len(self.fragments) != 1
                or self.selection.refs
                or self.selection.pairs
                or profile.validator != profile_validator(structured)
            ):
                return None
            output_mode = p.purpose
            history = "current-only"
            treatment = "masked-constituents-v1"
            schema = sha256(
                json.dumps(
                    response_format(structured), sort_keys=True, separators=(",", ":")
                ).encode()
            ).hexdigest()
        modes = frozenset(harness.feature_modes)
        # This consumer has no tool protocol. An orphan result, provider-side
        # source, schema, or stateful continuation needs a different admission.
        if (
            modes
            != {
                "provider_storage:off",
                "streaming:off",
                "provider_native_tools:off",
                "provider_continuation:off",
                "background:off",
            }
            or frozenset(document.feature_modes) != modes
            or {
                "tool-choice:none",
                f"schema:{schema}",
                f"output:{output_mode}",
                f"history:{history}",
                "estimator:utf8-envelope-v1",
            }
            != controls
            or profile.audience not in document.provider_binding_definitions[0].security_profiles
            or profile.history != history
            or type(size) is not int
            or size < sum(f.size_bytes or 0 for f in self.fragments)
        ):
            return None
        # The qualified Home transport uses a conservative one token per byte
        # bound including escaped JSON, roles and framing. No remote counter.
        volume = Volume(len(self.fragments), size, max(size, self.selection.upper_bound))
        if (
            not self.faithful()
            or not self.audience.admits(p, self.fragments, now)
            or profile.purpose != p.purpose
            or profile.data_class != treatment
            or profile.tokenizer != "utf8-envelope-v1"
            or profile.output_profile != output_mode
            or size <= 0
            or size > profile.input_bytes
            or not volume.fits(p.resource_constraints, profile.combined_tokens, output, 0)
            or read.state
            not in {
                c.ContextReadinessState.READY,
                c.ContextReadinessState.PARTIAL_WITH_DECLARED_LIMITATION,
            }
            or (read.plan_id, read.plan_revision) != (p.plan_id, p.revision)
            or read.evaluated_at.astimezone(UTC) > now
            or read.state != self.selection.readiness
            or tuple(n.need_id for n in read.need_states) != ids
            or evaluate_states(p, read.need_states, now=now, limitations=read.limitations).state
            != read.state
            or {ref for item in self.fragments for ref in item.need_ids} != set(ids)
            or self.turn.work.execution_deadline.astimezone(UTC) <= now
        ):
            return None
        context = self._consumer_context(uuid7(), profile.digest, profile.policy)
        return Projection(
            self, context, replace(read, readiness_id=uuid7(), evaluated_at=now), volume
        )

    def _consumer_context(
        self, identity: UUID, consumer: str, policy: str | None
    ) -> c.ConsumerContext:
        p = self.plan
        return c.ConsumerContext(
            identity,
            p.work_id,
            p.work_revision,
            p.plan_id,
            p.revision,
            consumer,
            p.purpose,
            p.privacy_compartment,
            tuple(f.fragment_id for f in self.fragments),
            instruction_profile_ref=policy,
            limitations=self.readiness.limitations,
        )


@dataclass(frozen=True, slots=True)
class Projection:
    composition: Composition = field(repr=False)
    context: c.ConsumerContext
    readiness: c.ContextReadiness
    volume: Volume

    def receipt(self, attempt: UUID, state: c.ExposureState, now: datetime) -> c.ContextManifest:
        return self._manifest(uuid7(), attempt, state, now)

    def confirms(self, attempt: UUID, manifest: c.ContextManifest, now: datetime) -> bool:
        """Check the exact attempt and disclosure. Do not mint a second receipt."""
        created = manifest.created_at.astimezone(UTC)
        return (
            manifest.exposure_state is c.ExposureState.ESTABLISHED
            and self.context
            == self.composition._consumer_context(
                self.context.context_id,
                self.context.consumer_id,
                self.context.instruction_profile_ref,
            )
            and self.readiness
            == replace(
                self.composition.readiness,
                readiness_id=self.readiness.readiness_id,
                evaluated_at=self.readiness.evaluated_at,
            )
            and self.composition.readiness.evaluated_at.astimezone(UTC)
            <= self.readiness.evaluated_at.astimezone(UTC)
            <= created
            <= now.astimezone(UTC)
            and self.composition.audience.admits(
                self.composition.plan, self.composition.fragments, now
            )
            and manifest
            == self._manifest(manifest.manifest_id, attempt, c.ExposureState.ESTABLISHED, created)
        )

    def _manifest(
        self, identity: UUID, attempt: UUID, state: c.ExposureState, now: datetime
    ) -> c.ContextManifest:
        view = self.context
        p = self.composition.plan
        sent = state is not c.ExposureState.NOT_SENT
        fragments = self.composition.fragments if sent else ()
        return c.ContextManifest(
            identity,
            view.context_id,
            p.work_id,
            p.work_revision,
            p.plan_id,
            p.revision,
            p.information_need_ids,
            tuple(f.fragment_id for f in fragments),
            tuple(dict.fromkeys(f.source_binding for f in fragments)),
            p.reality_scope,
            state,
            view.consumer_id,
            now,
            representation_transform_refs=tuple(
                dict.fromkeys(x for f in fragments for x in f.transformation_lineage)
            ),
            instruction_profile_ref=view.instruction_profile_ref,
            limitations=(
                *view.limitations,
                f"attempt:{attempt}",
                f"evaluation:{self.readiness.readiness_id}",
                "internal_processing_unobserved",
            ),
        )


def _requirements(
    plan: c.ContextPlan, retrieval: RetrievalPlan, trimmed: bool
) -> tuple[
    tuple[c.NeedReadiness, ...], tuple[c.InformationNeed, ...], tuple[c.ContextStrategy, ...]
]:
    """One definition for admission and the independent consumer check."""
    current, history = plan.information_need_ids
    satisfied = c.InformationNeedStatus.SATISFIED
    partial = c.InformationNeedStatus.PARTIAL
    states = (
        c.NeedReadiness(current, satisfied),
        c.NeedReadiness(history, partial if trimmed else satisfied),
    )
    needs = tuple(
        c.InformationNeed(
            entry.need_id,
            plan.revision,
            requirement,
            origin,
            plan.purpose,
            plan.reality_scope,
            retrieval.reference_requirement,
            criticality,
            coverage,
            classes,
            retrieval.freshness_requirement,
            retrieval.coherence_requirement,
            fidelity,
            entry.status,
            subject_bindings=(plan.principal_binding,),
        )
        for entry, requirement, origin, criticality, coverage, classes, fidelity in (
            (
                states[0],
                "current_instruction_and_protected_dependencies",
                c.InformationNeedOrigin.USER_EXPLICIT,
                c.NeedCriticality.REQUIRED,
                c.CoverageRequirement.BOUNDED_COMPLETE,
                ("current_turn", "dialogue.branch"),
                retrieval.fidelity_requirement,
            ),
            (
                states[1],
                "optional_authorized_continuity",
                c.InformationNeedOrigin.WORK_CONTRACT,
                c.NeedCriticality.USEFUL,
                c.CoverageRequirement.BEST_EFFORT,
                ("dialogue.branch",),
                "bounded_anchored_excerpt",
            ),
        )
    )
    strategies = tuple(
        c.ContextStrategy(
            ref,
            need.need_id,
            kind,
            plan.purpose,
            plan.reality_scope,
            guarantee,
            need.acceptable_source_semantics,
            retrieval.permitted_transformations,
            plan.exclusions,
            retrieval.max_refinements,
        )
        for ref, need, kind, guarantee in zip(
            retrieval.strategy_ids,
            needs,
            (c.ContextStrategyKind.DIRECT_SOURCE_READ, c.ContextStrategyKind.SEARCH_DISCOVERY),
            (c.InformationGuarantee.BOUNDED_COMPLETE, c.InformationGuarantee.BEST_EFFORT),
            strict=True,
        )
    )
    return states, needs, strategies


def compose_dialogue(
    plan: c.ContextPlan,
    retrieval: RetrievalPlan,
    turn: Turn,
    selected: Selection,
    stamps: tuple[tuple[UUID, bytes], ...],
    now: datetime,
) -> Composition:
    """Pin the ordered roles, protected groups and exact reduced representations once."""
    current, history = plan.information_need_ids
    states, needs, strategies = _requirements(plan, retrieval, selected.trimmed)
    readiness = evaluate_states(
        plan, states, now=now, limitations=("bounded_branch",) if selected.trimmed else ()
    )
    fragments = []
    for ref, pair in zip(selected.refs, selected.pairs, strict=True):
        protected = ref in selected.required or ref in selected.counters
        for role, value in (("user", pair.user), ("assistant", pair.assistant)):
            reduced = role == "assistant" and ref in selected.summaries
            fragments.append(
                c.ContextFragment(
                    uuid7(),
                    (current, history) if protected else (history,),
                    NativeRefBinding(ref),
                    c.SourceRealityClass.INTERACTION_SESSION,
                    plan.reality_scope,
                    c.ReferenceBindingState.EXACT,
                    role,
                    "private",
                    c.InstructionProvenance.SOURCE_CONTENT,
                    now,
                    c.SourceCurrentness.HISTORICAL,
                    c.TextContextRepresentation(value),
                    transformation_lineage=("excerpt" if reduced else "verbatim",),
                    purpose_restrictions=(plan.purpose,),
                    size_bytes=len(value.encode()),
                )
            )
    fragments.append(
        c.ContextFragment(
            uuid7(),
            (current,) if fragments else (current, history),
            NativeRefBinding(plan.work_id),
            c.SourceRealityClass.RUN_WORKING,
            plan.reality_scope,
            c.ReferenceBindingState.EXACT,
            "user",
            "private",
            c.InstructionProvenance.CURRENT_USER_INSTRUCTION,
            now,
            c.SourceCurrentness.CURRENT,
            c.TextContextRepresentation(turn.text),
            purpose_restrictions=(plan.purpose,),
            size_bytes=len(turn.text.encode()),
        )
    )
    return Composition(
        plan,
        retrieval,
        readiness,
        needs,
        strategies,
        tuple(fragments),
        turn,
        selected,
        stamps,
        Audience(
            plan.principal_binding, plan.privacy_compartment, plan.purpose, frozenset({"private"})
        ),
    )
