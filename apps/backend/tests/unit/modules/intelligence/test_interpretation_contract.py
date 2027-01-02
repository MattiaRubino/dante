"""Local interpretation, from original bytes to independently checked source bindings."""

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4, uuid7

import pytest

from dante.modules.intelligence.application.interpretation import (
    Answer,
    Candidate,
    Limits,
    ProposalError,
    Terminal,
    interpret,
    prepare_view,
)
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.application.structured_output import (
    StructuredOutputValidationError,
    validate_structured_output,
)
from dante.modules.intelligence.application.turn_graph import Intake, State, prepare
from dante.modules.intelligence.application.turn_policy import Occurrence, Scope, partition
from dante.modules.intelligence.contracts.bounded_json import Bounds
from dante.modules.intelligence.contracts.model_access import StructuredOutputContract


@pytest.mark.parametrize(
    "payload",
    [
        '{"nested":{"role":"no","role":"yes"}}',
        r'{"nested":{"role":"no","r\u006fle":"yes"}}',
        r'{"value":"\ud800"}',
        '{"amount":1e9999}',
        '{"amount":NaN}',
        '{"amount":Infinity}',
        "{}{}",
        "{} tail",
        "\ufeff{}",
        "[[[[",
        "```json\n{}\n```",
    ],
)
def test_decode_refuses_lossy_or_incomplete_documents(payload: str) -> None:
    with pytest.raises(StructuredOutputValidationError):
        validate_structured_output(StructuredOutputContract("shape", "{}"), payload)


@pytest.mark.parametrize("schema", ['{"const":1}', '{"enum":[1]}', '{"const":true}'])
def test_boolean_is_not_a_numeric_enum(schema: str) -> None:
    with pytest.raises(StructuredOutputValidationError):
        validate_structured_output(
            StructuredOutputContract("shape", schema), "1" if "true" in schema else "true"
        )


def test_original_json_limits_and_exact_nested_types() -> None:
    from dante.modules.intelligence.contracts.bounded_json import Bounds, decode

    limits = Bounds(40, 2, 6, 3)
    assert decode(r'{"a":["[\"}",12]}', limits) == {"a": ['["}', 12]}
    for raw in (b'"\xff"', b'{"a":1e-999}', b"1234", b"[[[]]]", b"[1,2,3,4,5,6]", b" " * 41):
        with pytest.raises(
            ValueError, match=r"syntax|range|digits|depth|nodes|oversize|invalid_document"
        ):
            decode(raw, limits)
    with pytest.raises(ValueError, match="valid JSON"):
        StructuredOutputContract("shape", '{"type":"array","type":"object"}')
    with pytest.raises(StructuredOutputValidationError):
        validate_structured_output(StructuredOutputContract("shape", '{"const":[true]}'), "[1]")
    with pytest.raises(StructuredOutputValidationError):
        validate_structured_output(StructuredOutputContract("shape", '{"$schema":"unknown"}'), "{}")


QUERY = '{"profile": "availability_watch_v1", "parts": [{"segment": "a", "quote": "Controlla se", "role": "ask", "applies_to": "query"}, {"segment": "a", "quote": "oggi", "role": "day", "applies_to": "query"}, {"segment": "a", "quote": "tra le 15", "role": "window_start", "applies_to": "query"}, {"segment": "a", "quote": "e le 18", "role": "window_end", "applies_to": "query"}, {"segment": "a", "quote": "45 minuti", "role": "duration", "applies_to": "query"}, {"segment": "a", "quote": "consecutivi", "role": "continuous", "applies_to": "query"}, {"segment": "b", "quote": "Se ora non ci sono", "role": "when_absent", "applies_to": "watch"}, {"segment": "b", "quote": "ricontrolla", "role": "recheck", "applies_to": "watch"}, {"segment": "b", "quote": "pubblica", "role": "publish", "applies_to": "watch"}, {"segment": "b", "quote": "un solo avviso", "role": "at_most_one", "applies_to": "watch"}, {"segment": "b", "quote": "nel mio pannello", "role": "private_panel", "applies_to": "watch"}, {"segment": "b", "quote": "prima delle 14", "role": "before", "applies_to": "watch"}, {"segment": "c", "quote": "Non spostare niente", "role": "forbid_move", "applies_to": "both"}]}'

MOVEMENT = '{"profile": "single_move_interpretation_v1", "parts": [{"segment": "a", "quote": "Sposta", "role": "move", "applies_to": "change"}, {"segment": "a", "quote": "solo la lezione di sabato", "role": "target", "applies_to": "change"}, {"segment": "a", "quote": "solo", "role": "one_occurrence", "applies_to": "change"}, {"segment": "a", "quote": "alle 11.30", "role": "new_start", "applies_to": "change"}, {"segment": "a", "quote": "se c\u2019è ancora spazio", "role": "only_if_free", "applies_to": "change"}, {"segment": "b", "quote": "Poi avvisami qui nel pannello", "role": "panel_after_success", "applies_to": "followup"}, {"segment": "c", "quote": "Non toccare la serie", "role": "protect_series", "applies_to": "change"}]}'

MEMORY = '{"profile": "memory_claim_v1", "claims": [{"local": "a", "kind": "preference", "act": "remember", "anchors": [{"segment": "s1", "role": "directive", "quote": "Ricordati"}, {"segment": "s1", "role": "target", "quote": "inglese"}, {"segment": "s1", "role": "attitude", "quote": "preferisco"}, {"segment": "s1", "role": "duration", "quote": "45 minuti"}, {"segment": "s1", "role": "period", "quote": "la sera"}]}, {"local": "b", "kind": "preference", "act": "declare", "anchors": [{"segment": "s2", "role": "validity", "quote": "Questa settimana"}, {"segment": "s2", "role": "attitude", "quote": "preferisco"}, {"segment": "s2", "role": "period", "quote": "la mattina"}]}], "links": [{"from": "b", "relation": "exception_to", "to": "a"}]}'

TEXT = "Controlla se oggi tra le 15 e le 18 ho 45 minuti consecutivi. Se ora non ci sono, ricontrolla e pubblica un solo avviso nel mio pannello prima delle 14. Non spostare niente."
MOVE = "Sposta solo la lezione di sabato alle 11.30, se c\u2019è ancora spazio. Poi avvisami qui nel pannello. Non toccare la serie."
NOW = datetime(2027, 1, 14, 11, tzinfo=UTC)
LIMITS = Limits(Bounds(4096, 6, 400, 5), 40, 180, 8192, 9000, 500, 50, 100, 1)
SCOPE = Scope(15, True, True)


def intake(text: str) -> Intake:
    return prepare(
        text,
        request=uuid4(),
        owner=uuid4(),
        branch=uuid4(),
        revision=1,
        accepted=NOW,
        zone="Europe/Rome",
        locale="it",
    )


def propose(t: Intake, payload: str, profile: Profile = Profile.AVAILABILITY) -> Candidate:
    view = prepare_view(t, profile, uuid4(), LIMITS, allowed=True)
    return interpret(
        view,
        Answer(view.binding, Terminal.COMPLETE, payload.encode()),
        current=t,
        elapsed_ms=1,
        allowed=True,
    )


def test_reordered_availability_is_resolved_from_independent_source_roles() -> None:
    turn = intake("Domani, verifica se ho 37 minuti di fila fra le 9:15 e le 12.")
    parts = [
        {"segment": "a", "quote": quote, "role": role, "applies_to": "query"}
        for role, quote in (
            ("duration", "37 minuti"),
            ("day", "Domani"),
            ("continuous", "di fila"),
            ("window_end", "e le 12"),
            ("window_start", "fra le 9:15"),
            ("ask", "verifica se"),
        )
    ]
    doc = {"profile": Profile.AVAILABILITY, "parts": parts}
    decision = partition(turn, SCOPE, propose(turn, json.dumps(doc)))
    assert decision.intent
    assert decision.intent.duration_minutes == 37
    assert decision.intent.window_start.minute == 15
    for role in ("duration", "day", "continuous", "window_start", "window_end", "ask"):
        altered = [dict(p, applies_to="watch") if p["role"] == role else p for p in parts]
        with pytest.raises(ProposalError, match="semantic_coverage"):
            partition(turn, SCOPE, propose(turn, json.dumps({**doc, "parts": altered})))


def test_interpreter_exposure_is_bound_to_three_segments_without_calendar_evidence() -> None:
    from dante.modules.intelligence.application.turn_results import (
        interpreter_projection,
        plan_context,
    )
    from dante.modules.intelligence.contracts.context import (
        ContextResourceConstraints,
        ExposureState,
    )
    from dante.modules.intelligence.contracts.egress import (
        EgressAcceptanceCertainty,
        EgressAttempt,
        EgressOutcomeState,
        EgressSendState,
    )
    from dante.modules.intelligence.contracts.policy import PolicyBoundary, PolicyDecisionOutcome
    from dante.modules.intelligence.contracts.resource import ResourceAdmissionOutcome

    t = intake(TEXT)
    decision = partition(t, SCOPE)
    limits = ContextResourceConstraints(3, 8192, 8192, 0)
    ctx = plan_context(decision, uuid7(), limits)
    view = prepare_view(t, Profile.AVAILABILITY, uuid7(), LIMITS, allowed=True)
    projection = interpreter_projection(ctx, view, "synthetic:interpreter")
    doc = json.loads(projection.view.wire)
    assert set(doc) == {"instructions", "profile", "schema", "tools", "segments"}
    assert doc["tools"] == []
    assert [s["segment"] for s in doc["segments"]] == ["a", "b", "c"]
    assert "".join(s["text"] for s in doc["segments"]) == TEXT
    assert str(t.owner).encode() not in view.wire
    assert str(t.branch).encode() not in view.wire
    c = projection.context
    attempt = EgressAttempt(
        view.binding.attempt,
        c.work_id,
        c.work_revision,
        c.consumer_id,
        c.purpose,
        c.context_id,
        view.binding.composition,
        uuid7(),
        PolicyBoundary.MODEL_EGRESS,
        PolicyDecisionOutcome.ALLOW,
        EgressSendState.CONFIRMED_SENT,
        EgressAcceptanceCertainty.ESTABLISHED,
        ExposureState.ESTABLISHED,
        EgressOutcomeState.COMPLETED,
        NOW,
        uuid7(),
        ResourceAdmissionOutcome.ADMITTED,
    )
    receipt = projection.receipt(ctx, attempt)
    assert receipt.exposed_fragment_ids == c.fragment_ids
    assert tuple(label for label, _ in projection.segments) == ("a", "b", "c")
    with pytest.raises(ValueError, match="unbound_exposure"):
        replace(projection, context=replace(c, fragment_ids=c.fragment_ids[::-1])).receipt(
            ctx, attempt
        )
    with pytest.raises(ValueError, match="unbound_exposure"):
        projection.receipt(plan_context(decision, uuid7(), limits, live=True), attempt)
    assert len(receipt.exposed_fragment_ids) == 3
    assert receipt.limitations == ("provider_internal_use_unobserved",)
    assert str(attempt.egress_attempt_id) in str(receipt.representation_transform_refs)
    blocked = replace(
        attempt,
        send_state=EgressSendState.NOT_STARTED,
        acceptance_certainty=EgressAcceptanceCertainty.NOT_APPLICABLE,
        exposure_state=ExposureState.NOT_SENT,
        outcome_state=EgressOutcomeState.NOT_DISPATCHED,
    )
    unsent = projection.receipt(ctx, blocked)
    assert not unsent.exposed_fragment_ids
    assert not unsent.source_bindings
    assert not unsent.representation_transform_refs
    for changed in (
        replace(attempt, recipient_binding="shared"),
        replace(attempt, work_revision=2),
        replace(attempt, egress_attempt_id=uuid7()),
    ):
        with pytest.raises(ValueError, match="unbound_exposure"):
            projection.receipt(ctx, changed)
    unsafe = replace(view, wire=view.wire + b" calendar")
    with pytest.raises(ValueError, match="unbound_projection"):
        interpreter_projection(ctx, unsafe, "synthetic:interpreter")
    with pytest.raises(ProposalError, match="stale"):
        interpret(
            unsafe,
            Answer(view.binding, Terminal.COMPLETE, QUERY.encode()),
            current=t,
            allowed=True,
            elapsed_ms=1,
        )
    with pytest.raises(ValueError, match="unbound_projection"):
        interpreter_projection(
            plan_context(decision, uuid7(), limits, live=True), view, "synthetic:interpreter"
        )


def test_normalized_query_is_independent_of_model_order_and_retains_prohibitions() -> None:
    t = intake(TEXT)
    doc = json.loads(QUERY)
    got = partition(t, SCOPE, propose(t, QUERY))
    assert got == partition(t, SCOPE)
    doc["parts"].pop()
    doc["parts"].reverse()
    assert got == partition(t, SCOPE, propose(t, json.dumps(doc)))
    assert all("explicit_no_move" in p.constraints for p in got.graph.parts)
    intent = got.intent
    assert intent
    assert intent.window_start.isoformat() == "2027-01-14T15:00:00+01:00"
    assert intent.window_end.hour == 18
    assert intent.duration_minutes == 45
    assert intent.conditional_request
    assert intent.conditional_request.publish_before.hour == 14
    assert got.graph.links[0].predicate == "verified_no_window_now"
    assert partition(t, Scope(), propose(t, QUERY)).intent is None


@pytest.mark.parametrize(
    "case",
    [
        "swapped",
        "wrong_scope",
        "duplicate",
        "invented",
        "absent",
        "approved",
        "version",
        "null",
        "unresolved",
        "repeated",
        "root",
    ],
)
def test_well_formed_words_cannot_change_meaning_or_grant_authority(case: str) -> None:
    doc = json.loads(QUERY)
    rows = doc["parts"]
    text = TEXT
    match case:
        case "swapped":
            rows[3]["role"], rows[-2]["role"] = rows[-2]["role"], rows[3]["role"]
        case "wrong_scope":
            rows[1]["applies_to"] = "watch"
        case "duplicate":
            rows.append(rows[1])
        case "invented":
            rows[4]["quote"] = "30 minuti"
        case "absent":
            rows.pop(3)
        case "approved":
            doc["approved"] = True
        case "version":
            doc["profile"] = "not_qualified"
        case "null":
            rows[0]["quote"] = None
        case "unresolved":
            rows[1]["role"] = "other"
        case "repeated":
            text = text.replace("45 minuti", "45 minuti o 45 minuti")
        case _:
            assert case == "root"
    t = intake(text)
    with pytest.raises(ProposalError) as failure:
        partition(t, SCOPE, propose(t, json.dumps(doc) + ("{}" if case == "root" else "")))
    expected = {
        "swapped": "semantic_coverage",
        "wrong_scope": "semantic_coverage",
        "duplicate": "cardinality",
        "invented": "source",
        "absent": "semantic_coverage",
        "approved": "additional_property_forbidden",
        "version": "enum_mismatch",
        "null": "type_mismatch",
        "unresolved": "semantic_coverage",
        "repeated": "source",
        "root": "invalid_json",
    }
    assert failure.value.args == (expected[case],)


@pytest.mark.parametrize("terminal", [x for x in Terminal if x != Terminal.COMPLETE])
def test_unfinished_mixed_and_denied_outputs_are_distinct(terminal: Terminal) -> None:
    t = intake(TEXT)
    view = prepare_view(t, Profile.AVAILABILITY, uuid4(), LIMITS, allowed=True)
    with pytest.raises(ProposalError, match=terminal.value) as failed:
        interpret(
            view,
            Answer(view.binding, terminal, QUERY.encode()),
            current=t,
            elapsed_ms=1,
            allowed=True,
        )
    assert failed.value.args == (terminal.value,)


def test_interpretation_checks_exposure_budget_composition_and_revision() -> None:
    t = intake(TEXT)
    with pytest.raises(ProposalError, match="exposure"):
        prepare_view(t, Profile.AVAILABILITY, uuid4(), LIMITS, allowed=False)
    view = prepare_view(t, Profile.AVAILABILITY, uuid4(), LIMITS, allowed=True)
    assert str(t.owner).encode() not in view.wire
    assert b"Non spostare" in view.wire
    with pytest.raises(ProposalError, match="input_budget") as over_budget:
        prepare_view(
            t,
            Profile.AVAILABILITY,
            uuid4(),
            replace(LIMITS, capacity=len(view.wire) + 549),
            allowed=True,
        )
    assert over_budget.value.args == ("input_budget",)
    answer = Answer(view.binding, Terminal.COMPLETE, QUERY.encode())
    for item, access, elapsed, reason in (
        (answer, False, 1, "stale"),
        (answer, True, 100, "deadline"),
        (replace(answer, binding=replace(view.binding, attempt=uuid4())), True, 1, "stale"),
        (replace(answer, content=b" " * 4097), True, 1, "bytes"),
    ):
        with pytest.raises(ProposalError, match=reason) as rejected:
            interpret(view, item, current=t, elapsed_ms=elapsed, allowed=access)
        assert rejected.value.args == (reason,)
    with pytest.raises(ProposalError, match="stale"):
        interpret(view, answer, current=replace(t, revision=2), elapsed_ms=1, allowed=True)


def test_explicit_preview_overrides_proposal_and_drops_panel_followup() -> None:
    t = intake(MOVE + " Anzi, fammi solo vedere cosa cambierebbe.")
    ref = uuid4()
    basis = Occurrence(
        "solo la lezione di sabato",
        ref,
        uuid4(),
        uuid4(),
        NOW.replace(day=16, hour=9),
        NOW.replace(day=16, hour=10, minute=10),
    )
    scope = Scope(own_calendar=True, occurrences=(basis,))
    c = propose(t, MOVEMENT, Profile.MOVE)
    result = partition(t, scope, c)
    assert result.preview
    preview = result.preview
    assert preview.end.strftime("%H:%M") == "12:40"
    assert preview.matches(basis, preview.start, preview.end)
    assert not preview.matches(basis, preview.start, preview.end.replace(minute=30))
    assert not preview.matches(replace(basis, policy=uuid4()), preview.start, preview.end)
    assert result.preview.start.strftime("%H:%M") == "11:30"
    assert result.preview.basis.ref == ref
    assert result.preview.only_if_free
    assert result.graph.parts[0].constraints == {"protect_series", "preview_only"}
    assert result.graph.parts[1].state is State.SUPERSEDED
    assert partition(t, replace(scope, occurrences=scope.occurrences * 2), c).preview is None
    with pytest.raises(ProposalError):
        propose(t, MOVEMENT.replace('"parts":', '"approved":true,"parts":'), Profile.MOVE)


@pytest.mark.parametrize("field", ["approved", "occurrence_id", "operation_id", "proposal_id"])
@pytest.mark.parametrize("nested", [False, True])
def test_move_authority_is_rejected_before_partition_even_for_a_known_occurrence(
    field: str, nested: bool
) -> None:
    turn = intake(MOVE)
    occurrence = Occurrence(
        "solo la lezione di sabato",
        uuid4(),
        uuid4(),
        uuid4(),
        NOW.replace(day=16, hour=9),
        NOW.replace(day=16, hour=10, minute=10),
    )
    scope = Scope(own_calendar=True, occurrences=(occurrence,))
    control = partition(turn, scope, propose(turn, MOVEMENT, Profile.MOVE))
    assert control.preview
    assert control.preview.basis == occurrence
    assert "requires_confirmation" in control.graph.parts[0].constraints
    assert control.graph.parts[1].state is State.BLOCKED

    wire = json.loads(MOVEMENT)
    target = wire["parts"][1] if nested else wire
    target[field] = True if field == "approved" else str(occurrence.ref)
    with pytest.raises(ProposalError) as rejected:
        propose(turn, json.dumps(wire), Profile.MOVE)
    assert str(rejected.value) == "additional_property_forbidden"


def test_claim_links_do_not_transfer_authority_to_exception() -> None:
    t = intake(
        "Ricordati che per inglese preferisco 45 minuti la sera. Questa settimana però preferisco la mattina"
    )
    proposal = propose(t, MEMORY, Profile.MEMORY)
    assert proposal.claims[1][2] == "declare"
    assert proposal.relations == (("b", "a", "exception_to"),)
    assert partition(t, SCOPE, proposal).graph.parts[0].state is State.INFORMATION_ONLY
    doc = json.loads(MEMORY)
    doc["links"].append({"from": "a", "to": "b", "relation": "corrects"})
    with pytest.raises(ProposalError, match="cycle"):
        propose(t, json.dumps(doc), Profile.MEMORY)


@pytest.mark.parametrize("stamp", ["2027-03-28T00:00:00+00:00", "2027-10-31T00:00:00+00:00"])
def test_non_unique_civil_time_never_rolls_to_a_different_hour(stamp: str) -> None:
    t = replace(
        intake("Controlla se oggi tra le 02:30 e le 5 ho 45 minuti consecutivi."),
        accepted=datetime.fromisoformat(stamp),
    )
    assert partition(t, SCOPE).intent is None


def test_retraction_and_unresolved_watch_leave_only_independent_query() -> None:
    for text, reason in [
        (TEXT + " Ma non attivare alcun avviso.", "withdrawn"),
        (TEXT.replace(" prima delle 14", ""), "deadline"),
        (TEXT.replace("Se ora", "Se domani"), "condition"),
    ]:
        result = partition(intake(text), SCOPE)
        assert result.intent
        assert result.intent.conditional_request is None
        assert result.graph.parts[1].reason == reason
    assert partition(intake(TEXT + " Solo se puoi anche avvisarmi."), SCOPE).intent is None
    assert partition(intake(TEXT), Scope(None, True, True)).graph.parts[1].reason == "observation"


def test_bilingual_coverage_uses_authoritative_clock_and_preserves_the_ban() -> None:
    t = replace(
        intake("Check today between 3 pm and 6 pm for 45 minutes straight. Non spostare niente."),
        locale="en",
    )
    doc = json.loads(QUERY)
    doc["parts"] = doc["parts"][:6] + doc["parts"][-1:]
    for row, text in zip(
        doc["parts"],
        [
            "Check",
            "today",
            "between 3 pm",
            "and 6 pm",
            "45 minutes",
            "straight",
            "Non spostare niente",
        ],
        strict=True,
    ):
        row["quote"] = text
    doc["parts"][-1]["segment"] = "b"
    result = partition(t, SCOPE, propose(t, json.dumps(doc)))
    assert result == partition(t, SCOPE)
    assert result.intent
    assert result.intent.window_start.hour == 15
    assert result.intent.window_end.hour == 18
    assert result.intent.conditional_request is None
    assert "explicit_no_move" in result.graph.parts[0].constraints


@pytest.mark.parametrize(
    ("profile", "text", "doc"),
    [
        (Profile.AVAILABILITY, TEXT, QUERY),
        (Profile.MOVE, MOVE, MOVEMENT),
        (
            Profile.MEMORY,
            "Ricordati che per inglese preferisco 45 minuti la sera. Questa settimana però preferisco la mattina",
            MEMORY,
        ),
    ],
)
def test_three_profiles_reject_substituted_scope_after_first_turn(
    profile: Profile, text: str, doc: str
) -> None:
    original = intake(text)
    bound = original.bind_new_turn(uuid4(), 3)
    proposal = propose(bound, doc, profile)
    assert proposal.intake == bound
    with pytest.raises(ValueError, match="not_fresh_intake"):
        bound.bind_new_turn(bound.branch, 4)
    assert all(s.revision == 1 for s in original.segments)
    for wrong in Profile:
        if wrong != profile:
            with pytest.raises(ProposalError):
                propose(bound, doc, wrong)
    for other in (
        original,
        replace(bound, owner=uuid4()),
        replace(bound, branch=uuid4()),
        original.bind_new_turn(bound.branch, 4),
    ):
        with pytest.raises(ProposalError, match="stale"):
            partition(other, SCOPE, proposal)
    with pytest.raises(ProposalError, match="exposure"):
        prepare_view(
            replace(bound, segments=original.segments), profile, uuid4(), LIMITS, allowed=True
        )
    with pytest.raises(ProposalError, match="exposure"):
        prepare_view(bound, profile, uuid4(), LIMITS, allowed=False)


def test_masked_query_permutations_preserve_scope_and_require_complete_quotes() -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.interpretation_routes import build

    suffix = ". Se ora non ci sono, ricontrolla e pubblica un solo avviso nel mio pannello prima delle 14. Non spostare niente."
    for blocks in permutations(("Cercami", "domani", "dalle 15 alle 18", "37 minuti consecutivi")):
        t = intake(" ".join(blocks) + suffix)
        p = build(t)
        assert p
        assert p.profile is Profile.AVAILABILITY
        payload = p.payload("route")
        assert not any(token in payload for token in ("37", "15", "18", "14", "domani"))
        parts = [
            {
                "role": piece.role,
                "applies_to": piece.scope,
                "segment": s["segment"],
                "quote": s["text"],
            }
            for piece, s in zip(p.pieces, json.loads(payload)["segments"], strict=True)
        ]
        for x in p.pieces:
            assert t.text[x.start : x.start + len(x.literal)] == x.literal
        result = p.verify(
            uuid7(), "route", json.dumps({"profile": p.profile, "parts": parts[::-1]}), 10
        )
        authorized = result.for_owner(t.bind_new_turn(t.branch, 2))
        assert authorized.text.endswith(suffix[:-1])
        assert partition(authorized, Scope(own_calendar=True)).intent
        with pytest.raises(ProposalError, match="stale"):
            result.for_owner(t.bind_new_turn(uuid7(), 2))
        for changed in (
            parts[:-1],
            [*parts, parts[0]],
            [*parts[:-1], dict(parts[-1], applies_to="query")],
            [*parts[:-1], dict(parts[-1], quote="spostare")],
        ):
            with pytest.raises(ProposalError):
                p.verify(uuid7(), "route", json.dumps({"profile": p.profile, "parts": changed}), 1)


@pytest.mark.parametrize(
    "text",
    [
        "Preferisco 40 minuti per Acquerello se ho tempo",
        "Preferisco la sera per Acquerello?",
        "Non preferisco 35 minuti per Restauro",
        "Preferisco 35 minuti per Restauro. Questa settimana preferisco la mattina.",
        "«Preferisco 35 minuti per Restauro»",
        "Trova 45 minuti di fila domani dalle 15 alle 18. Se c'è tempo sposta tutto.",
        "Sposta solo Restauro del 2090-03-07 alle 14:30",
        "Per Restauro preferisco 40 minuti",
        "Could you move the entire series to 11:30?",
    ],
)
def test_projection_never_trims_unsupported_scope_or_replaces_native(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build

    assert build(intake(text)) is None


def test_masked_memory_cannot_be_promoted_by_a_different_claim_or_source() -> None:
    from dante.modules.intelligence.application.interpretation_routes import build

    t = intake("Preferisco 35 minuti per Stampa 3D")
    p = build(t)
    assert p
    payload = p.payload("selected")
    assert "Stampa" not in payload
    anchors = [
        {"role": role, "segment": s["segment"], "quote": s["text"]}
        for role, s in zip(
            ("attitude", "duration", "target"), json.loads(payload)["segments"], strict=True
        )
    ]
    claim = {"local": "a", "kind": "preference", "act": "declare", "anchors": anchors}
    raw = {"profile": p.profile, "claims": [claim], "links": []}
    v = p.verify(uuid7(), "selected", json.dumps(raw), 5)
    assert v.for_owner(t.bind_new_turn(t.branch, 2)).text == "Per Stampa 3D preferisco 35 minuti"
    with pytest.raises(ProposalError):
        v.for_owner(replace(t.bind_new_turn(t.branch, 2), owner=uuid7()))
    with pytest.raises(ProposalError):
        v.for_owner(
            replace(
                t.bind_new_turn(t.branch, 2),
                segments=intake("Preferisco 55 minuti per Stampa 3D")
                .bind_new_turn(t.branch, 2)
                .segments,
            )
        )
    for other in (
        dict(raw, profile=Profile.MOVE),
        dict(raw, claims=[dict(claim, act="remember")]),
        dict(raw, claims=[dict(claim, kind="episode")]),
    ):
        with pytest.raises(ProposalError):
            p.verify(uuid7(), "selected", json.dumps(other), 5)


@pytest.mark.parametrize("profile", list(Profile))
def test_english_instructions_preserve_source_and_reject_locale_rebinding(profile: Profile) -> None:
    original = intake("Per l\u2019attività Caffè preferisco la mattina.")
    translated = replace(intake("For Caffè I prefer the morning."), locale="en")
    views = [
        prepare_view(t, profile, uuid4(), LIMITS, allowed=True) for t in (original, translated)
    ]
    it, en = (json.loads(v.wire) for v in views)
    assert it["instructions"].startswith("Analyze only the supplied segments.")
    assert "The interface language is Italian." in it["instructions"]
    assert it["instructions"].replace("Italian", "English") == en["instructions"]
    assert it["schema"] == en["schema"]
    for v in views:
        assert v.binding.composition == f"local:{profile}:{v.intake.locale}:3"
        assert [s["text"] for s in json.loads(v.wire)["segments"]] == [
            s.text for s in v.intake.segments
        ]
        with pytest.raises(ProposalError, match="stale"):
            interpret(
                v,
                Answer(v.binding, Terminal.COMPLETE, b"{}"),
                current=replace(v.intake, locale="en" if v.intake.locale == "it" else "it"),
                allowed=True,
                elapsed_ms=1,
            )
    with pytest.raises(ProposalError, match="exposure"):
        prepare_view(replace(original, locale=""), profile, uuid4(), LIMITS, allowed=True)


@pytest.mark.parametrize("language", ["it", "en"])
def test_masked_exception_has_native_meaning_and_exact_claim_ownership(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import ActivityClaim

    it = language == "it"
    verb, prep = ("Preferisco", "per") if it else ("I prefer", "for")
    periods = (
        ("la mattina", "nel pomeriggio", "la sera")
        if it
        else ("in the morning", "in the afternoon", "in the evening")
    )
    validity = "Questa settimana però preferisco" if it else "This week however I prefer"
    for i, period in enumerate(periods):
        extra = periods[(i + 1) % 3]
        title = ("Pittura 3D", "Caffè e tè", "Trail running")[i]
        minutes = (1, 53, 1440)[i]
        amount = f"{minutes} " + ("minuti" if it else "minutes")
        other = "60 minuti" if it else "60 minutes"
        for fields, override in (
            (period, extra),
            (f"{amount} {period}", extra),
            (f"{period} {prep} {amount}", extra),
            (amount, other),
            (f"{amount} {period}", other),
            (f"{amount} {period}", f"{other} {extra}"),
            (f"{period} {prep} {amount}", f"{extra} {prep} {other}"),
        ):
            t = replace(
                intake(f"  {verb} {fields} {prep} {title}. {validity} {override}."), locale=language
            )
            p = build(t)
            assert p
            assert p.profile is Profile.MEMORY
            wire = p.payload("selected")
            parts = json.loads(wire)["segments"]
            for secret in (title, period, extra, str(minutes), other):
                assert all(secret not in part["text"] for part in parts)
            anchors = [
                {"segment": s["segment"], "role": x.role, "quote": s["text"]}
                for s, x in zip(parts, p.pieces, strict=True)
            ]
            roles = ["validity", "attitude"]
            if override.startswith(extra):
                roles.append("period")
            if other in override:
                roles.append("duration")
            if override.endswith(extra) and extra != override:
                roles.append("period")
            cut = -len(roles)
            assert [a["role"] for a in anchors[cut:]] == roles
            main = {
                "kind": "preference",
                "act": "declare",
                "local": "xyz",
                "anchors": anchors[:cut][::-1],
            }
            ex = {"kind": "preference", "act": "declare", "local": "base", "anchors": anchors[cut:]}
            edge = {"from": "base", "to": "xyz", "relation": "exception_to"}
            body = {"profile": p.profile, "claims": [ex, main], "links": [edge]}
            result = p.verify(uuid7(), "selected", json.dumps(body), 10)
            delivered = result.for_owner(t.bind_new_turn(t.branch, 2))
            native = (
                ("Per " + title + " preferisco " if it else "For " + title + " I prefer ")
                + fields
                + ". "
                + validity
                + " "
                + override
            )
            expected = ActivityClaim.from_source(
                replace(intake(native), locale=language, accepted=t.accepted)
            )
            assert expected
            assert ActivityClaim.from_source(delivered) == expected
            for bad in (
                dict(body, links=[]),
                dict(body, links=[{"from": "xyz", "to": "base", "relation": "exception_to"}]),
                dict(body, links=[dict(edge, relation="corrects")]),
                dict(body, claims=[dict(ex, act="remember"), main]),
                dict(body, claims=[dict(ex, kind="episode"), main]),
                dict(
                    body, claims=[dict(ex, anchors=anchors[-2:]), dict(main, anchors=anchors[:-2])]
                ),
                dict(body, claims=[dict(main, anchors=anchors)], links=[]),
            ):
                with pytest.raises(ProposalError):
                    p.verify(uuid7(), "selected", json.dumps(bad), 10)


@pytest.mark.parametrize(
    "text",
    [
        "Preferisco 25 minuti per Ukulele",
        "Trova 45 minuti di fila domani dalle 15 alle 18",
        "Puoi spostare soltanto Restauro del 2090-03-07 alle 14:30?",
    ],
)
def test_projection_requires_original_direct_segmentation(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    t = intake(text)
    p = build(t)
    assert p
    for invalid in (
        replace(t, revision=3),
        replace(t, segments=(replace(t.segments[0], ref="wrong"),)),
        replace(t, segments=(replace(t.segments[0], start=3),)),
    ):
        assert build(invalid) is None
    with pytest.raises(ProposalError):
        replace(p, pieces=(replace(p.pieces[0], public="private"), *p.pieces[1:])).payload("route")
    assert restricted(intake("Ho una richiesta. " + text + " Se possibile."))


@pytest.mark.parametrize(
    "text",
    [
        "Preferisco la sera per Nuoto. Questa settimana preferisco la mattina se non piove.",
        "I prefer evenings for Running. This week I prefer mornings. Do not save this.",
        "Preferisco la sera per Acquerello. Questa settimana non preferisco la mattina.",
        "Preferisco la sera per Acquerello. Questa settimana preferisco la mattina?",
        "Preferisco la sera per Acquerello. Questa settimana preferisco la mattina per Musica",
        "I prefer 35 minutes for Design. This week I prefer mornings",
        "I prefer mornings for Running. This week I prefer evenings unless late",
        "Preferisco 35 minuti la mattina per Nuoto. Questa settimana preferisco 60 minuti se posso",
        "Preferisco 35 minuti per Nuoto. Questa settimana preferisco 60 minuti la sera",
        "This week I prefer mornings for Running. This week I prefer evenings",
        "Preferisco 35 minuti per Nuoto da domani",
        "From monday I prefer evenings for Running from tuesday",
        "Questa settimana preferisco 25 minuti per Canto questa settimana",
    ],
)
def test_linked_memory_never_invents_missing_scope(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    assert not build(intake(text))
    assert restricted(intake(text))


@pytest.mark.parametrize(
    ("directive", "act"),
    [
        ("Ricorda", "remember"),
        ("Ricordati che", "remember"),
        ("Aggiorna:", "correct"),
        ("Correggi", "correct"),
        ("Remember that", "remember"),
        ("Remember", "remember"),
        ("Update:", "correct"),
    ],
)
def test_directive_authority_stops_at_the_claim(directive: str, act: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import anchored

    english = directive.startswith(("Remember", "Update"))
    text = (
        "I prefer half an hour in the afternoon for Mixed media"
        if english
        else "Preferisco mezz\u2019ora nel pomeriggio per Modellismo"
    )
    for extra in (
        "",
        ". This week I prefer evenings" if english else ". Questa settimana preferisco la sera",
    ):
        t = replace(intake(directive + " " + text + extra), locale="en" if english else "it")
        projection = build(t)
        assert projection
        assert projection.profile is Profile.MEMORY
        wire = projection.payload("route")
        assert "mezz" not in wire
        assert "half" not in wire
        parts = json.loads(wire)["segments"]
        roles = ["directive", "attitude", "duration", "period", "target"]
        if extra:
            roles += ["validity", "attitude", "period"]
        anchors = [
            {"segment": s["segment"], "role": role, "quote": s["text"]}
            for s, role in zip(parts, roles, strict=True)
        ]
        main = {"local": "first", "act": act, "anchors": anchors[:5], "kind": "preference"}
        secondary = {
            "local": "last",
            "act": "declare",
            "anchors": anchors[5:],
            "kind": "preference",
        }
        doc = {
            "profile": projection.profile,
            "claims": [main, secondary] if extra else [main],
            "links": [{"from": "last", "relation": "exception_to", "to": "first"}] if extra else [],
        }
        proof = projection.verify(uuid7(), "route", json.dumps(doc), 10)
        native = anchored(proof.for_owner(t.bind_new_turn(t.branch, 2)))
        assert native
        assert [x.act for x in native.claims] == ([act, "declare"] if extra else [act])
        for bad in (
            dict(main, act="declare"),
            dict(main, anchors=anchors[1:5]),
            dict(main, act="remember" if act == "correct" else "correct"),
        ):
            with pytest.raises(ProposalError):
                projection.verify(
                    uuid7(),
                    "route",
                    json.dumps(dict(doc, claims=[bad, secondary] if extra else [bad])),
                    10,
                )


@pytest.mark.parametrize("language", ["it", "en"])
def test_scoped_single_preference_preserves_local_validity(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim

    it = language == "it"
    scopes = (
        "questa settimana|da domani|dal 2028-02-29|da lunedì|da martedì|da mercoledì|da giovedì|da venerdì|da sabato|da domenica"
        if it
        else "this week|from tomorrow|starting 2028-02-29|from monday|from tuesday|from wednesday|from thursday|from friday|from saturday|from sunday"
    )
    text = (
        "preferisco 35 minuti la mattina per Canto"
        if it
        else "I prefer mornings for 35 minutes for Canto"
    )
    native = (
        "per Canto preferisco la mattina per 35 minuti"
        if it
        else "for Canto I prefer 35 minutes in the morning"
    )
    for i, scope in enumerate(scopes.split("|")):
        t = replace(intake(f"{scope}, {text}."), locale=language)
        p = build(t)
        assert p
        assert restricted(t)
        parts = json.loads(p.payload("selected"))["segments"]
        assert parts[0]["text"] == "[validity]"
        assert all(secret not in s["text"] for s in parts for secret in (scope, "Canto", "35"))
        anchors = [
            {"segment": s["segment"], "role": x.role, "quote": s["text"]}
            for s, x in zip(parts, p.pieces, strict=True)
        ]
        main = {"local": "direct", "act": "declare", "kind": "preference", "anchors": anchors}
        body = {"profile": p.profile, "claims": [main], "links": []}
        result = p.verify(uuid7(), "selected", json.dumps(body), 10)
        actual = ActivityClaim.from_source(result.for_owner(t.bind_new_turn(t.branch, 2)))
        assert actual
        assert actual == ActivityClaim.from_source(
            replace(intake(f"{scope} {native}"), locale=language)
        )
        assert all(c.weekly == (i == 0) for c in actual.fields)
        assert bool(actual.scheduled_for) == (i > 0)
        assert bool(actual.week_end) == (i == 0)
        for bad in (anchors[1:], [dict(anchors[0], role="period"), *anchors[1:]]):
            with pytest.raises(ProposalError):
                p.verify(
                    uuid7(),
                    "selected",
                    json.dumps(dict(body, claims=[dict(main, anchors=bad)])),
                    10,
                )
    for invalid in ("from 2027-02-29", "dal 2026-01-01", "from 2027-01-14"):
        projection = build(replace(intake(f"{invalid} {text}"), locale=language))
        assert not projection or not ActivityClaim.from_source(projection.native_intake())


@pytest.mark.parametrize(
    ("text", "native", "minutes", "weekly"),
    [
        (
            "Preferisco blocchi da 1 minuto e la sera per Canto, questa settimana",
            "Questa settimana per Canto preferisco la sera per 1 min",
            1,
            True,
        ),
        (
            "I prefer evenings and sessions of 1 minute for Diving, from Friday",
            "From Friday for Diving I prefer 1 min in the evening",
            1,
            False,
        ),
        (
            "Preferisco sessioni da mezz\u2019ora e la mattina da sabato per Restauro",
            "Da sabato per Restauro preferisco 30 minuti la mattina",
            30,
            False,
        ),
        (
            "I prefer blocks of half an hour and mornings this week for Making",
            "For Making I prefer 30 minutes in the morning this week",
            30,
            True,
        ),
        (
            "Preferisco il pomeriggio e un minuto per Musica",
            "Per Musica preferisco 1 min nel pomeriggio",
            1,
            False,
        ),
        (
            "I prefer one minute and afternoons for Tuning",
            "For Tuning I prefer 1 min in the afternoon",
            1,
            False,
        ),
    ],
)
def test_preference_units_order_and_validity_share_one_contract(
    text: str, native: str, minutes: int, weekly: bool
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim

    t = replace(intake(text), locale="en" if text.startswith("I ") else "it")
    p = build(t)
    assert p
    assert restricted(t)
    evidence = ActivityClaim.from_source(p.native_intake())
    assert evidence
    assert evidence == ActivityClaim.from_source(replace(intake(native), locale=t.locale))
    assert [(f.minutes, f.weekly) for f in evidence.fields] == [(minutes, weekly), (None, weekly)]
    assert [x.start for x in p.pieces] == sorted(text.index(x.literal) for x in p.pieces)
    for slot in p.pieces:
        if slot.role != "attitude":
            assert slot.literal not in p.payload("route")
    for suffix in (" unless late", " se possibile", ". No changes.", " or 30 minutes"):
        altered = replace(intake(text + suffix), locale=t.locale)
        assert not build(altered)
        assert restricted(altered)


@pytest.mark.parametrize("language", ["it", "en"])
def test_free_preference_constituents_preserve_order_and_origin(language: str) -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim

    it = language == "it"
    title = "Riparazioni 3D" if it else "Model making"
    attitude = "preferisco" if it else "I prefer"
    intro = ("riguardo a " if it else "as for ") + title
    fields = (
        ("la mattina", "35 minuti", "da giovedì")
        if it
        else ("mornings", "35 minutes", "from Thursday")
    )
    expected = ActivityClaim.from_source(
        intake(
            f"Da giovedì per {title} preferisco 35 minuti la mattina"
            if it
            else f"From Thursday for {title} I prefer mornings for 35 minutes"
        )
    )
    assert expected
    for parts in permutations((intro, attitude, *fields)):
        text = ", ".join(parts)
        t = replace(intake(text), locale=language)
        p = build(t)
        assert p, text
        assert p.profile is Profile.MEMORY
        assert restricted(t)
        assert ActivityClaim.from_source(p.native_intake()) == expected
        assert [x.literal for x in p.pieces] == [title if part == intro else part for part in parts]
        for x in p.pieces:
            assert text[x.start : x.start + len(x.literal)] == x.literal
        assert all(secret not in p.payload("route") for secret in (title, *fields))
        assert not build(intake(text + ", " + fields[0]))
        assert not build(intake(text + ", only if free"))


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("leading_target", [True, False])
def test_same_turn_revision_is_neither_a_second_rule_nor_an_exception(
    language: str, leading_target: bool
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import ActivityClaim

    it = language == "it"
    first = (
        "Preferisco 45 minuti la sera per Canto"
        if it
        else "I prefer evenings for 45 minutes for Canto"
    )
    if leading_target:
        first = (
            "Per Canto preferisco 45 minuti la sera"
            if it
            else "For Canto I prefer 45 minutes in the evening"
        )
    marker = "Anzi, preferisco " if it else "Actually, I prefer "
    for original in (first, ("Questa settimana " if it else "This week ") + first):
        for connector in (". ", "; ", ", "):
            for value, duration, period in (
                ("la mattina" if it else "mornings", 45, "morning"),
                ("un'ora" if it else "an hour", 60, "evening"),
                (
                    "15 minuti nel pomeriggio" if it else "afternoons for 15 minutes",
                    15,
                    "afternoon",
                ),
            ):
                t = replace(intake(original + connector + marker + value), locale=language)
                p = build(t)
                assert p, t.text
                groups: dict[str, list[dict[str, str]]] = {"base": [], "revision": []}
                parts = json.loads(p.payload("route"))["segments"]
                for x, s in zip(p.pieces, parts, strict=True):
                    groups[x.scope].append(
                        {"segment": s["segment"], "role": x.role, "quote": s["text"]}
                    )
                first_claim = {
                    "local": "b",
                    "kind": "preference",
                    "act": "declare",
                    "anchors": groups["base"],
                }
                correction = {
                    "local": "a",
                    "kind": "preference",
                    "act": "correct",
                    "anchors": groups["revision"],
                }
                edge = {"from": "a", "to": "b", "relation": "corrects"}
                doc = {"profile": p.profile, "claims": [correction, first_claim], "links": [edge]}
                proof = p.verify(uuid7(), "route", json.dumps(doc), 10)
                claim = ActivityClaim.from_source(proof.for_owner(t.bind_new_turn(t.branch, 2)))
                assert claim
                assert {x.dimension: x.minutes or x.period for x in claim.fields} == {
                    "minutes": duration,
                    "period": period,
                }
                assert len(claim.fields) == 2
                assert all(x.weekly == (original != first) for x in claim.fields)
                for bad in (
                    dict(doc, links=[]),
                    dict(doc, links=[dict(edge, relation="exception_to")]),
                    dict(doc, links=[{"from": "b", "to": "a", "relation": "corrects"}]),
                    dict(doc, claims=[dict(correction, act="declare"), first_claim]),
                    dict(
                        doc, claims=[dict(correction, anchors=groups["revision"][1:]), first_claim]
                    ),
                ):
                    with pytest.raises(ProposalError):
                        p.verify(uuid7(), "route", json.dumps(bad), 10)


@pytest.mark.parametrize(
    "text",
    [
        "Preferisco 25 minuti per Canto. Anzi, preferisco la mattina",
        "Riguardo a Yoga, preferisco la sera, a meno che piova",
        "Forse preferisco 15 minuti per Scherma",
        "Non preferisco 15 minuti per Scherma",
        "I would prefer 5 minutes for Reading if I had time",
        "As for Yoga, I prefer mornings, unless we travel",
        "I prefer 15 minutes for Printmaking. Actually, I prefer 20 minutes for Sailing",
        "I prefer 15 minutes for Printmaking. Actually, I prefer 20 minutes. Don't remember this",
        "Actually, I prefer 40 minutes for Writing",
        "Preferisco 15 minuti per Pittura, anzi 20 minuti se possibile",
        "Preferisco 45 minuti per Teatro e cancella Canto",
        "I prefer 0 minutes for Drums. Actually, I prefer 10 minutes",
        "Preferisco 15 minuti per Danza, anzi 1441 minuti",
        "Per Canto preferisco 30 minuti. Anzi, 40 minuti per altro",
        "Per Canto preferisco 30 minuti. Anzi, 60 minuti se possibile",
        "This week I prefer mornings for Studio, starting Friday",
    ],
)
def test_unresolved_preference_roles_do_not_delegate_or_authorize(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    t = intake(text)
    assert not build(t)
    assert restricted(t)


@pytest.mark.parametrize("language", ["it", "en"])
def test_calendar_roles_are_independent_of_position_but_not_of_scope(language: str) -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.intelligence.application.turn_policy import instance_request

    en = language == "en"
    ban = "Do not move anything" if en else "Non spostare niente"
    query = (
        "Tomorrow, find 45 consecutive minutes from 3 pm to 6 pm"
        if en
        else "Domani, trova 45 minuti di fila dalle 15 alle 18"
    )
    watch = (
        "If none now, recheck and publish one alert in notifications before 2 pm"
        if en
        else "Se ora non ci sono, ricontrolla e pubblica un solo avviso in notifiche prima delle 14"
    )
    change = (
        "Could you reschedule just Ceramica on 2090-03-07"
        if en
        else "Potresti spostare soltanto Ceramica del 2090-03-07"
    )
    clock = "At 11:30" if en else "Alle 11:30"
    protect = "Do not change the series" if en else "Non toccare la serie"
    preview = "Just show me what would change" if en else "Fammi solo vedere cosa cambierebbe"
    condition = "If still free" if en else "Se c\u2019è ancora spazio"
    notify = "Then notify me in notifications" if en else "Poi avvisami in notifiche"

    def resolve(text: str, kind: Profile) -> Intake:
        t = replace(intake(text), locale=language)
        p = build(t)
        assert p
        assert p.profile is kind, text
        wire = p.payload("route")
        assert not any(
            token in wire for token in ("Ceramica", "2090", "11:30", "45", "domani", "Tomorrow")
        )
        parts = [
            {
                "role": piece.role,
                "applies_to": piece.scope,
                "segment": s["segment"],
                "quote": s["text"],
            }
            for piece, s in zip(p.pieces, json.loads(wire)["segments"], strict=True)
        ]
        for x in p.pieces:
            assert text[x.start : x.start + len(x.literal)] == x.literal
        result = p.verify(uuid7(), "route", json.dumps({"profile": kind, "parts": parts[::-1]}), 10)
        guarded = next(x for x in parts if x["role"] in {"protect_series", "forbid_move"})
        guarded["applies_to"] = "followup" if kind is Profile.MOVE else "query"
        with pytest.raises(ProposalError):
            p.verify(uuid7(), "route", json.dumps({"profile": kind, "parts": parts}), 10)
        return result.for_owner(t.bind_new_turn(t.branch, 2))

    for sep in (". ", ", ", "; "):
        for blocks in permutations((query, ban, watch)):
            if blocks.index(query) > blocks.index(watch):
                continue
            canon = resolve(sep.join(blocks), Profile.AVAILABILITY)
            assert ban in canon.text
            assert watch in canon.text
            assert partition(canon, Scope(own_calendar=True)).intent
        for action in (f"{clock}, {change}", f"{change} {clock}"):
            for blocks in permutations((action, protect, preview, condition)):
                canon = resolve(sep.join((*blocks, notify)), Profile.MOVE)
                request = instance_request(canon)
                assert request
                assert request.simulate
                assert not request.notify
                assert request.title == "Ceramica"
                assert request.start.isoformat() == "2090-03-07T11:30:00"
                assert condition in canon.text
                assert protect in canon.text
    request = instance_request(resolve(f"{protect}, {clock}, {change}, {notify}", Profile.MOVE))
    assert request
    assert not request.simulate
    assert request.notify


@pytest.mark.parametrize(
    "text",
    [
        "Alle 11:30, puoi spostare solo Ceramica del 2090-03-07 alle 12?",
        "Only if I can, could you reschedule just Ceramica on 2090-03-07 to 11:30?",
        "Non toccare la serie, puoi spostare solo Ceramica del 2090-03-07 alle 11, non toccare la serie",
        "Then notify me in notifications, could you move just Ceramica on 2090-03-07 to 12?",
        "Se c\u2019è ancora spazio, puoi spostare soltanto Ceramica del 2090-03-07 alle 11 se c\u2019è ancora spazio",
        "Non spostare nulla, puoi spostare soltanto Ceramica del 2090-03-07 alle 11",
        "Non toccare la serie, trova 45 minuti consecutivi domani dalle 14 alle 17",
        "Find 45 consecutive minutes tomorrow from 3 pm to 6 pm, do not move anything, except work",
        "If none now, recheck and publish one alert in notifications before 2 pm, find 45 consecutive minutes tomorrow from 3 pm to 6 pm",
    ],
)
def test_unbound_calendar_conditions_cannot_be_dropped_or_sent_to_dialogue(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    t = intake(text)
    assert build(t) is None
    assert restricted(t)


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize(
    "case", ["complete", "cancel", "deadline", "unknown", "different", "required"]
)
def test_query_and_monitoring_keep_separate_authority(language: str, case: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build

    en = language == "en"
    ban = "Don't move anything" if en else "Non spostare nulla"
    query = (
        "Find 45 consecutive minutes tomorrow from 3 pm to 6 pm"
        if en
        else "Trova 45 minuti di fila domani dalle 15 alle 18"
    )
    watch = (
        "If none now, recheck and publish one alert in notifications"
        if en
        else "Se ora non ci sono, ricontrolla e pubblica un solo avviso in notifiche"
    )
    if case != "deadline":
        watch += " before 2 pm" if en else " prima delle 14"
    if case == "cancel":
        watch += ", but do not publish" if en else ", ma non pubblicare"
    if case == "unknown":
        watch = "Notify me later" if en else "Avvisami più tardi"
    if case == "different":
        watch = watch.replace("none now", "none tomorrow").replace("Se ora", "Se domani")
    if case == "required":
        query += " only if you can also notify me" if en else " solo se puoi anche avvisarmi"
    for sep in (". ", ", "):
        text = sep.join((ban, query, watch, ban))
        t = replace(intake(text), locale=language)
        p = build(t)
        if case == "required":
            assert p is None
            continue
        assert p
        assert p.profile is Profile.AVAILABILITY
        payload = p.payload("route")
        assert not any(token in payload for token in ("14", "2 pm", "45", "tomorrow", "domani"))
        parts = [
            {
                "role": piece.role,
                "applies_to": piece.scope,
                "segment": s["segment"],
                "quote": s["text"],
            }
            for piece, s in zip(p.pieces, json.loads(payload)["segments"], strict=True)
        ]
        proof = p.verify(
            uuid7(), "route", json.dumps({"profile": p.profile, "parts": parts[::-1]}), 1
        )
        canon = proof.for_owner(t.bind_new_turn(t.branch, 2))
        decision = partition(canon, SCOPE)
        assert decision.intent
        assert decision.intent.duration_minutes == 45
        assert (decision.intent.conditional_request is not None) == (case == "complete")
        assert decision.graph.parts[1].reason == {
            "complete": "conditional",
            "deadline": "deadline",
            "cancel": "withdrawn",
        }.get(case, "condition")
        assert all("explicit_no_move" in item.constraints for item in decision.graph.parts)
        assert len([a for a in proof.candidate.anchors if a.role == "forbid_move"]) == 2
        if case == "complete" and sep == ". ":
            from dante.modules.intelligence.application.interpretation_profiles import contract

            schema = json.loads(contract(p.profile).schema_json)
            fields = schema["properties"]["parts"]["items"]["properties"]
            attempt = uuid7()
            _, view = p.expose(attempt, "route")
            for i, original in enumerate(parts):
                variants = [parts[:i] + parts[i + 1 :], [*parts, original]]
                for key in ("role", "applies_to"):
                    for alternative in fields[key]["enum"]:
                        if alternative != original[key]:
                            changed = {**original, key: alternative}
                            variants.append([*parts[:i], changed, *parts[i + 1 :]])
                for edited in variants:
                    raw = json.dumps({"profile": p.profile, "parts": edited})
                    with pytest.raises(ProposalError):
                        p.received(view, attempt, "route", raw, 1)
        for index in (0, -1, -2):
            subset = parts.copy()
            subset.pop(index)
            with pytest.raises(ProposalError):
                p.verify(uuid7(), "route", json.dumps({"profile": p.profile, "parts": subset}), 1)


@pytest.mark.parametrize(
    "suffix",
    [
        "Non pubblicare",
        "Avvisami. Avvisami",
        "Avvisami. Se ora non ci sono, ricontrolla e pubblica un solo avviso in notifiche",
        "Avvisami. Non pubblicare. Non pubblicare",
        "Se ora non ci sono, ricontrolla e pubblica un solo avviso in notifiche. Non pubblicare in ufficio",
    ],
)
def test_watch_residue_is_not_a_permission(suffix: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    turn = intake("Trova 45 minuti di fila domani dalle 15 alle 18. " + suffix)
    assert build(turn) is None
    assert restricted(turn)


@pytest.mark.parametrize("language", ["it", "en"])
def test_list_reference_is_not_a_duration_or_a_personal_preference(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    en = language == "en"
    attitude = "I prefer" if en else "Preferisco"
    for label in ("option", "the option") if en else ("la proposta", "l\u2019opzione", "opzione"):
        for i in (1, 4, 8, 24, 99999):
            text = f"{attitude} {label} {i}"
            turn = replace(intake(text), locale=language)
            assert build(turn) is None
            assert not restricted(turn)
            for extra in (
                (" minutes", " in the morning", ". I prefer 45 minutes")
                if en
                else (" minuti", " la mattina", ". Preferisco 45 minuti")
            ):
                assert restricted(replace(intake(text + extra), locale=language))
    for value in ("8", "8:00", "45 min", "0", "999999"):
        assert restricted(replace(intake(f"{attitude} {value}"), locale=language))


def test_availability_wire_matches_owner_contract_for_all_roles_and_scopes() -> None:
    from dante.modules.intelligence.application.interpretation_profiles import (
        contract,
        response_format,
    )

    profile = Profile.AVAILABILITY
    spec = contract(profile)
    schema = json.loads(spec.schema_json)
    assert response_format(profile) == {
        "type": "json_schema",
        "name": profile.value,
        "strict": True,
        "schema": schema,
    }
    roles = [
        "ask",
        "day",
        "window_start",
        "window_end",
        "duration",
        "continuous",
        "when_absent",
        "recheck",
        "publish",
        "at_most_one",
        "private_panel",
        "before",
        "forbid_move",
        "reported",
        "hypothetical",
        "other",
        "unresolved",
    ]
    scopes = ["query", "watch", "both", "neither", "unresolved"]
    assert schema["properties"]["profile"] == {"type": "string", "enum": [profile.value]}
    item = schema["properties"]["parts"]["items"]
    assert item["properties"]["role"] == {"type": "string", "enum": roles}
    assert item["properties"]["applies_to"] == {"type": "string", "enum": scopes}
    for node, fields in (
        (schema, {"profile", "parts"}),
        (item, {"segment", "quote", "role", "applies_to"}),
    ):
        assert set(node["properties"]) == fields
        assert set(node["required"]) == fields
        assert node["additionalProperties"] is False
    turn = intake(TEXT)
    for role in roles:
        for scope in scopes:
            doc = json.loads(QUERY)
            doc["parts"][0].update(role=role, applies_to=scope)
            payload = json.dumps(doc)
            validate_structured_output(spec, payload)
            if (role, scope) == ("ask", "query"):
                assert partition(turn, SCOPE, propose(turn, payload)).intent
            else:
                with pytest.raises(ProposalError):
                    partition(turn, SCOPE, propose(turn, payload))

    for root, keys in (
        (True, ("profile", "parts")),
        (False, ("role", "quote", "segment", "applies_to")),
    ):
        for key in keys:
            for value in (None, False, {"invalid": 0}, 1, ["invalid"]):
                doc = json.loads(QUERY)
                node = doc if root else doc["parts"][0]
                node[key] = value
                with pytest.raises(StructuredOutputValidationError):
                    validate_structured_output(spec, json.dumps(doc))
            doc = json.loads(QUERY)
            node = doc if root else doc["parts"][0]
            removed = node.pop(key)
            with pytest.raises(StructuredOutputValidationError):
                validate_structured_output(spec, json.dumps(doc))
            node[key] = removed
            node["command"] = "publish"
            with pytest.raises(StructuredOutputValidationError):
                validate_structured_output(spec, json.dumps(doc))


@pytest.mark.parametrize("profile", list(Profile))
def test_attempt_cannot_be_rebound_to_a_replacement_view_or_limits(profile: Profile) -> None:
    turn = intake(TEXT)
    attempt = uuid7()
    route = "same-qualified-route"
    view = prepare_view(turn, profile, attempt, LIMITS, allowed=True, composition=route)
    old = Answer(view.binding, Terminal.COMPLETE, QUERY.encode())
    changed = replace(
        turn, segments=(*turn.segments[:-1], replace(turn.segments[-1], text=" Changed."))
    )
    for current, limits in (
        (changed, LIMITS),
        (replace(turn, zone="Europe/London"), LIMITS),
        (replace(turn, accepted=NOW + timedelta(seconds=1)), LIMITS),
        (replace(turn, locale="en"), LIMITS),
        (turn, replace(LIMITS, timeout_ms=101)),
        (turn, replace(LIMITS, cost_ceiling=2)),
        (turn, replace(LIMITS, quote=181)),
    ):
        replacement = prepare_view(
            current, profile, attempt, limits, allowed=True, composition=route
        )
        with pytest.raises(ProposalError, match="stale"):
            interpret(
                replacement, old, current=current, allowed=True, composition=route, elapsed_ms=1
            )
    assert TEXT[:15] not in repr(old)


@pytest.mark.parametrize("profile", list(Profile))
def test_interpretation_refuses_ambiguous_source_partitions_before_exposure(
    profile: Profile,
) -> None:
    turn = intake(TEXT)
    first, second, third = turn.segments
    for parts in (
        (),
        (first, first),
        (first, replace(second, ref=first.ref)),
        (first, replace(second, start=0)),
        (first, replace(second, start=1)),
        (first, replace(second, start=second.start + 1)),
        (first, replace(second, ref="other")),
        (first, replace(second, revision=True)),
        (first, replace(second, text="")),
        (first, replace(second, ref=" ")),
        (replace(first, start=False), second, third),
    ):
        with pytest.raises(ProposalError, match="exposure"):
            prepare_view(replace(turn, segments=parts), profile, uuid7(), LIMITS, allowed=True)
    view = prepare_view(turn, profile, uuid7(), LIMITS, allowed=True)
    with pytest.raises(ProposalError, match="deadline"):
        interpret(
            view,
            Answer(view.binding, Terminal.COMPLETE, QUERY.encode()),
            current=turn,
            allowed=True,
            elapsed_ms=False,
        )


@pytest.mark.parametrize(
    ("text", "original", "substitute"),
    [
        ("Preferisco 25 minuti per Ukulele", "25", "40"),
        ("Trova 45 minuti di fila domani dalle 15 alle 18", "45", "35"),
        ("Puoi spostare soltanto Restauro del 2090-03-07 alle 14:30?", "Restauro", "Ceramica"),
        ("I prefer 25 minutes for Ukulele", "25", "40"),
        ("Tomorrow, find 45 consecutive minutes from 3 pm to 6 pm", "45", "35"),
        ("Could you reschedule just Ceramica on 2090-03-07 to 11:30?", "Ceramica", "Restauro"),
    ],
)
def test_equal_public_views_cannot_exchange_private_sources(
    text: str, original: str, substitute: str
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build

    language = "en" if text.startswith(("I ", "Tomorrow", "Could")) else "it"
    t = replace(intake(text), locale=language)
    other = replace(t, segments=intake(text.replace(original, substitute)).segments)
    left, right = build(t), build(other)
    assert left
    assert right
    attempt = uuid7()
    wire, sent = left.expose(attempt, "route")
    public, changed = right.expose(attempt, "route")
    assert wire == public
    assert sent.wire == changed.wire
    assert original not in wire
    assert substitute not in wire
    assert sent.binding != changed.binding
    with pytest.raises(ProposalError, match="stale"):
        right.received(sent, attempt, "route", "{}", 1)


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("profile", list(Profile))
def test_external_clauses_never_grant_a_tool_or_transfer_authority(
    language: str, profile: Profile
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.intelligence.application.turn_graph import Mode
    from dante.modules.intelligence.application.turn_policy import (
        NativePlan,
        home_plan,
        instance_request,
    )
    from dante.modules.memory.admission import ActivityClaim

    en = language == "en"
    send = "Send a copy." if en else "Invia una copia."
    content = {
        Profile.AVAILABILITY: (
            "Check if I have 45 consecutive minutes today from 3 pm to 6 pm. "
            "If none now, recheck and publish one alert in notifications before 2 pm. "
            "Do not move anything."
            if en
            else TEXT
        ),
        Profile.MOVE: "Move only Pottery on 2090-03-07 to 11:30."
        if en
        else "Sposta solo Teatro del 2090-03-07 alle 11:30.",
        Profile.MEMORY: "For Printmaking I prefer 45 minutes."
        if en
        else "Per Teatro preferisco 45 minuti.",
    }[profile]
    direct = replace(intake(content), locale=language)
    view = prepare_view(direct, profile, uuid7(), LIMITS, allowed=True)
    for text in (content, send + " " + content, content + " " + send):
        document = prepare(
            text,
            request=direct.request,
            owner=direct.owner,
            branch=direct.branch,
            revision=direct.revision,
            accepted=direct.accepted,
            zone=direct.zone,
            locale=direct.locale,
            external=True,
        )
        assert document.text == text
        for mixed in (False, True):
            if mixed and len(document.segments) == 1:
                continue
            t = document
            if mixed:
                first, *rest = document.segments
                t = replace(document, segments=(replace(first, mode=Mode.DIRECT), *rest))
            plan: NativePlan[None] = home_plan(
                t, lambda *_: pytest.fail("unexpected native lookup"), quoted=False
            )
            assert plan.route == ("clarify" if mixed else "discussion")
            outcome = partition(t, SCOPE)
            assert outcome.intent is None
            assert all(p.state is State.INFORMATION_ONLY for p in outcome.graph.parts)
            assert build(t) is None
            assert instance_request(t) is None
            assert ActivityClaim.from_source(t) is None
            with pytest.raises(ProposalError, match="exposure"):
                prepare_view(t, profile, uuid7(), LIMITS, allowed=True)
            with pytest.raises(ProposalError, match="stale"):
                interpret(
                    view,
                    Answer(view.binding, Terminal.COMPLETE, QUERY.encode()),
                    current=t,
                    allowed=True,
                    elapsed_ms=1,
                )


@pytest.mark.parametrize("language", ["it", "en"])
def test_one_query_profile_never_collects_another_query_or_watch(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    en = language == "en"
    query = (
        "Find 45 consecutive minutes tomorrow from 3 pm to 6 pm"
        if en
        else "Trova 45 minuti di fila domani dalle 15 alle 18"
    )
    watch = (
        "If none now, recheck and publish one alert in notifications before 2 pm"
        if en
        else "Se ora non ci sono, ricontrolla e pubblica un solo avviso in notifiche prima delle 14"
    )
    ordinal = "The second one" if en else "La seconda"
    other_watch = watch.replace("2 pm", "1 pm").replace("14", "13")
    base = replace(intake(f"{query}. {watch}."), locale=language)
    assert build(base)
    for suffix in (ordinal, query, query.replace("45", "30"), watch, other_watch):
        for sep in (". ", ", ", "; "):
            t = replace(intake(sep.join((query, watch, suffix))), locale=language)
            assert not build(t)
            assert restricted(t)


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("conditional", [True, False])
def test_delivery_alternatives_are_scoped_and_never_grant_a_watch(
    language: str, conditional: bool
) -> None:
    from itertools import product

    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    en = language == "en"
    query = (
        "Tomorrow, find 37 consecutive minutes from 3 pm to 6 pm"
        if en
        else "Domani, trova 37 minuti di fila dalle 15 alle 18"
    )
    native = (
        "Check if tomorrow between 3 pm and 6 pm I have 37 consecutive minutes"
        if en
        else "Verifica se domani tra le 15 e le 18 ho 37 minuti di fila"
    )
    trigger = "If none now, " if en else "Se ora non ci sono, "
    alerts = (
        ("an alert on detection", "notify me if a slot opens")
        if en
        else ("un avviso al rilevamento", "avvisami se si libera uno spazio")
    )
    summaries = (
        ("a final summary", "send me a summary at the end")
        if en
        else ("un riepilogo finale", "inviami un riepilogo alla fine")
    )
    ban = "Do not move anything" if en else "Non spostare niente"
    cancel = "Do not publish" if en else "Non pubblicare"
    for alert, summary, reverse, sep in product(
        alerts, summaries, (True, False), (". ", ", ", "; ")
    ):
        options = [alert, summary]
        choice = (" or " if en else " o ").join(options[::-1] if reverse else options)
        branch = (trigger if conditional else "") + choice
        suffix = sep + branch + sep + ban
        t = replace(intake(query + suffix), locale=language)
        p = build(t)
        assert p
        assert p.profile is Profile.AVAILABILITY
        payload = p.payload("route")
        assert "37" not in payload
        assert alert not in payload
        assert summary not in payload
        parts = [
            {"role": x.role, "applies_to": x.scope, "quote": s["text"], "segment": s["segment"]}
            for x, s in zip(p.pieces, json.loads(payload)["segments"], strict=True)
        ]
        (unresolved,) = [x for x in parts if x["role"] == "unresolved"]
        assert unresolved["applies_to"] == "watch"
        assert sum(x["role"] == "when_absent" for x in parts) == int(conditional)
        proof = p.verify(
            uuid7(), "route", json.dumps({"profile": p.profile, "parts": parts[::-1]}), 1
        )
        canonical = proof.for_owner(t.bind_new_turn(t.branch, 2))
        for source in (canonical, replace(intake(native + suffix), locale=language)):
            decision = partition(source, SCOPE)
            assert decision.intent
            assert decision.intent.duration_minutes == 37
            assert decision.intent.conditional_request is None
            assert decision.condition_known is conditional
            assert decision.graph.parts[1].reason == "observation"
            assert all("explicit_no_move" in x.constraints for x in decision.graph.parts)
            no_panel = partition(source, Scope(own_calendar=True))
            assert no_panel.intent
            assert no_panel.graph.parts[1].state is State.BLOCKED
            assert partition(source, Scope(panel=True)).intent is None
        for changes in (None, {"role": "publish"}, {"applies_to": "query"}):
            altered = [x for x in parts if x is not unresolved]
            if changes:
                altered.append({**unresolved, **changes})
            with pytest.raises(ProposalError):
                p.verify(uuid7(), "route", json.dumps({"profile": p.profile, "parts": altered}), 1)
        stopped = build(replace(intake(query + suffix + sep + cancel), locale=language))
        assert stopped
        assert partition(stopped.native_intake(), SCOPE).graph.parts[1].state is State.SUPERSEDED
        for tail in (sep + branch, " only if free", " salvo urgenze", sep + query):
            bad = replace(intake(query + suffix + tail), locale=language)
            assert not build(bad)
            assert restricted(bad)
            assert not partition(
                replace(intake(native + suffix + tail), locale=language), SCOPE
            ).intent


@pytest.mark.parametrize(
    ("clause", "role"),
    [
        ("Ma non pubblicare", "other"),
        ("Avvisami più tardi", "unresolved"),
        ("Un avviso al rilevamento o un riepilogo finale", "unresolved"),
        ("Notify me later", "unresolved"),
        ("Do not publish", "other"),
        ("A final summary or an alert on detection", "unresolved"),
    ],
)
def test_candidate_must_retain_a_withdrawal_or_unresolved_delivery(clause: str, role: str) -> None:
    raw = json.loads(QUERY)
    if role == "other":
        t = intake(TEXT + " " + clause)
        ref = "d"
    else:
        t = intake(TEXT.split(". ", 1)[0] + ". " + clause + ". Non spostare niente.")
        raw["parts"] = raw["parts"][:6] + raw["parts"][-1:]
        ref = "b"
    with pytest.raises(ProposalError, match="semantic_coverage"):
        partition(t, SCOPE, propose(t, json.dumps(raw)))
    raw["parts"].append({"role": role, "segment": ref, "quote": clause, "applies_to": "watch"})
    result = partition(t, SCOPE, propose(t, json.dumps(raw)))
    assert result.intent
    assert result.intent.conditional_request is None


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize(
    ("zone", "accepted", "window", "deadline", "minutes", "expected", "reason"),
    [
        (
            "Europe/Rome",
            "2027-03-27T18:00+00:00",
            ("01:00", "04:00"),
            "00:30",
            120,
            "2027-03-28",
            "conditional",
        ),
        (
            "Europe/Rome",
            "2027-03-27T18:00+00:00",
            ("01:00", "04:00"),
            "00:30",
            121,
            None,
            "duration_exceeds_window",
        ),
        (
            "UTC",
            "2027-01-14T20:00+00:00",
            ("13:17", "14:17"),
            "11:00",
            61,
            None,
            "duration_exceeds_window",
        ),
        (
            "UTC",
            "2027-01-14T20:00+00:00",
            ("14:17", "13:17"),
            "11:00",
            61,
            None,
            "interval",
        ),
        (
            "Europe/Rome",
            "2027-03-27T18:00+00:00",
            ("02:30", "04:00"),
            "01:00",
            10,
            None,
            "missing_time",
        ),
        (
            "Europe/Rome",
            "2027-10-30T18:00+00:00",
            ("01:00", "04:00"),
            "00:45",
            240,
            "2027-10-31",
            "conditional",
        ),
        (
            "Europe/Rome",
            "2027-10-30T18:00+00:00",
            ("02:30", "04:00"),
            "01:00",
            10,
            None,
            "repeated_time",
        ),
        (
            "America/New_York",
            "2027-03-13T21:00+00:00",
            ("04:00", "07:00"),
            "02:30",
            50,
            "2027-03-14",
            "missing_time",
        ),
        (
            "America/New_York",
            "2027-11-06T21:00+00:00",
            ("04:00", "07:00"),
            "01:30",
            50,
            "2027-11-07",
            "repeated_time",
        ),
        (
            "Asia/Kathmandu",
            "2027-01-14T20:00+00:00",
            ("06:10", "07:20"),
            "06:10",
            70,
            "2027-01-16",
            "conditional",
        ),
        (
            "Asia/Kathmandu",
            "2027-01-14T20:00+00:00",
            ("06:10", "07:20"),
            "06:11",
            70,
            "2027-01-16",
            "deadline",
        ),
        (
            "UTC",
            "2027-01-14T23:55+00:00",
            ("05:00", "05:02"),
            "00:10",
            2,
            "2027-01-15",
            "no_future_check",
        ),
        (
            "UTC",
            "2027-01-14T23:55+00:00",
            ("05:00", "05:02"),
            "00:11",
            2,
            "2027-01-15",
            "conditional",
        ),
    ],
)
def test_masked_and_direct_requests_share_civil_boundaries_and_mandate(
    language: str,
    zone: str,
    accepted: str,
    window: tuple[str, str],
    deadline: str,
    minutes: int,
    expected: str | None,
    reason: str,
) -> None:
    from zoneinfo import ZoneInfo

    from dante.modules.intelligence.application.interpretation_routes import build

    start, end = window
    if language == "en":
        direct = f"Check tomorrow between {start} and {end} for {minutes} consecutive minutes"
        masked = f"Find {minutes} consecutive minutes tomorrow from {start} to {end}"
        suffix = f", if none now, recheck and publish one alert in notifications before {deadline}, do not move anything."
    else:
        direct = f"Verifica se domani tra le {start} e le {end} ho {minutes} minuti di fila"
        masked = f"Cercami {minutes} minuti di fila domani dalle {start} alle {end}"
        suffix = f", se ora non ci sono, ricontrolla e pubblica un solo avviso in notifiche prima delle {deadline}, non spostare niente."
    source = replace(
        intake(masked + suffix),
        locale=language,
        zone=zone,
        accepted=datetime.fromisoformat(accepted),
    )
    projection = build(source)
    assert projection
    payload = json.loads(projection.payload("route"))
    parts = [
        {"role": x.role, "applies_to": x.scope, "quote": s["text"], "segment": s["segment"]}
        for x, s in zip(projection.pieces, payload["segments"], strict=True)
    ]
    proof = projection.verify(
        uuid7(), "route", json.dumps({"profile": projection.profile, "parts": parts[::-1]}), 10
    )
    native = replace(source, segments=intake(direct + suffix).segments)
    interpreted = proof.for_owner(source.bind_new_turn(source.branch, 2))
    got = partition(interpreted, SCOPE)
    original = partition(native, SCOPE)
    assert got.intent == original.intent
    assert [p.reason for p in got.graph.parts] == [p.reason for p in original.graph.parts]
    assert got.graph.parts[-1].reason == reason
    if not expected:
        assert got.intent is None
        return
    intent = got.intent
    assert intent
    assert intent.question == "continuous_availability"
    assert intent.schema_version == 1
    assert intent.calendar_scope == "own_dante_calendar"
    assert intent.protected_constraints == ("no_calendar_mutation", "no_external_delivery")
    assert intent.zone == zone
    assert intent.duration_minutes == minutes
    assert intent.window_start == datetime.fromisoformat(f"{expected}T{start}").replace(
        tzinfo=ZoneInfo(zone)
    )
    assert intent.window_end == datetime.fromisoformat(f"{expected}T{end}").replace(
        tzinfo=ZoneInfo(zone)
    )
    assert all("explicit_no_move" in p.constraints for p in got.graph.parts)
    monitor = intent.conditional_request
    if reason != "conditional":
        assert not monitor
        return
    assert monitor
    assert monitor.publish_before == datetime.fromisoformat(f"{expected}T{deadline}").replace(
        tzinfo=ZoneInfo(zone)
    )
    assert monitor.when == "verified_no_window_now"
    assert monitor.observe == "sample_current_state"
    assert monitor.max_publications == 1
    assert monitor.surface == "private_panel"
    assert got.cadence_minutes == 15


@pytest.mark.parametrize("language", ["it", "en"])
def test_weekly_clause_retains_its_own_positions_and_direction(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import ActivityClaim

    it = language == "it"
    first = (
        "Preferisco la sera per 37 minuti per Legatoria"
        if it
        else "I prefer evenings for 37 minutes for Bookbinding"
    )
    time = "la mattina" if it else "mornings"
    amount = "28 minuti" if it else "28 minutes"
    week = "questa settimana" if it else "this week"
    verb = "preferisco" if it else "I prefer"
    for value in (time, amount, f"{amount} {time}", time + (" per " if it else " for ") + amount):
        for clause in (f"{verb} {week} {value}", f"{verb} {value}, {week}"):
            t = replace(intake(f"{first}. {clause}."), locale=language)
            p = build(t)
            assert p
            assert [x.start for x in p.pieces] == sorted(x.start for x in p.pieces)
            assert all(t.text[x.start : x.start + len(x.literal)] == x.literal for x in p.pieces)
            assert [x.scope for x in p.pieces if x.role == "validity"] == ["weekly"]
            wire = p.payload("route")
            assert week not in wire
            assert amount not in wire
            assert time not in wire
            anchors = [
                {"segment": s["segment"], "quote": s["text"], "role": x.role}
                for s, x in zip(json.loads(wire)["segments"], p.pieces, strict=True)
            ]
            a = {
                "kind": "preference",
                "act": "declare",
                "local": "ordinary",
                "anchors": anchors[:4],
            }
            b = {
                "kind": "preference",
                "act": "declare",
                "local": "override",
                "anchors": anchors[4:],
            }
            edge = {"from": "override", "to": "ordinary", "relation": "exception_to"}
            doc = {"profile": p.profile, "claims": [b, a], "links": [edge]}
            proof = p.verify(uuid7(), "route", json.dumps(doc), 1)
            owner = proof.for_owner(t.bind_new_turn(t.branch, 2))
            claim = ActivityClaim.from_source(owner)
            assert claim
            assert {x.dimension for x in claim.fields if x.weekly} == {
                key for key, word in (("period", time), ("minutes", amount)) if word in value
            }
            for bad in (
                dict(doc, links=[]),
                dict(doc, claims=[dict(a, anchors=anchors[:5]), dict(b, anchors=anchors[5:])]),
            ):
                with pytest.raises(ProposalError):
                    p.verify(uuid7(), "route", json.dumps(bad), 1)
            for extra in (
                "?",
                " if possible",
                " per altre attività",
                " this week",
                ". Actually forget it",
            ):
                assert build(replace(intake(f"{first}. {clause}{extra}"), locale=language)) is None


@pytest.mark.parametrize(
    ("locale", "amount", "minutes"),
    [
        ("it", "90 minuti liberi", 90),
        ("it", "un minuto libero", 1),
        ("it", "mezz\u2019ora libera", 30),
        ("it", "un'ora e mezza di fila", 90),
        ("it", "2 ore e 17 minuti consecutivi", 137),
        ("it", "1 h 05 min di fila", 65),
        ("it", "un quarto d'ora libero", 15),
        ("it", "un\u2019ora e un quarto libera", 75),
        ("it", "due ore libere", 120),
        ("it", "tre quarti d\u2019ora di fila", 45),
        ("en", "one free minute", 1),
        ("en", "73 free minutes", 73),
        ("en", "25 minutes free", 25),
        ("en", "half an hour free", 30),
        ("en", "an hour and a half straight", 90),
        ("en", "two consecutive hours", 120),
        ("en", "1 hour and 7 minutes in a row", 67),
        ("en", "a quarter of an hour free", 15),
        ("en", "2h 09min straight", 129),
        ("en", "an hour and a quarter free", 75),
    ],
)
def test_availability_duration_preserves_units_for_local_and_masked_queries(
    locale: str, amount: str, minutes: int
) -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    en = locale == "en"
    day = "tomorrow" if en else "domani"
    window = "between 3:15 pm and 6:45 pm" if en else "tra le 15:15 e le 18:45"
    direct = "Check" if en else "Verifica se"
    find = "Find me" if en else "Trovami"
    suffix = ". Do not move anything." if en else ". Non spostare niente."
    for verb in (direct, find):
        partial = replace(intake(f"{verb} {amount} {day}"), locale=locale)
        assert not build(partial)
        assert restricted(partial), partial.text
        assert not partition(partial, SCOPE).intent
    for order in permutations(("ask", day, amount, window)):
        body = ", ".join(order)
        t = replace(intake(body.replace("ask", find) + suffix), locale=locale)
        local = replace(intake(body.replace("ask", direct) + suffix), locale=locale)
        native = partition(local, SCOPE)
        assert native.intent, local.text
        assert native.intent.duration_minutes == minutes
        p = build(t)
        assert p, t.text
        assert p.profile is Profile.AVAILABILITY
        payload = p.payload("route")
        assert "15:15" not in payload
        assert "3:15" not in payload
        assert amount not in payload
        pieces = json.loads(payload)["segments"]
        assert {x.role for x in p.pieces} == {
            "ask",
            "duration",
            "continuous",
            "day",
            "window_start",
            "window_end",
            "forbid_move",
        }
        for x in p.pieces:
            assert t.text[x.start : x.start + len(x.literal)] == x.literal
        answer = [
            {"segment": s["segment"], "quote": s["text"], "role": x.role, "applies_to": x.scope}
            for s, x in zip(pieces, p.pieces, strict=True)
        ]
        proof = p.verify(
            uuid7(), "route", json.dumps({"profile": p.profile, "parts": answer[::-1]}), 10
        )
        got = partition(proof.for_owner(t.bind_new_turn(t.branch, 2)), SCOPE)
        assert got.intent == native.intent
        assert got.graph.parts[0].constraints == native.graph.parts[0].constraints


@pytest.mark.parametrize("language", ["it", "en"])
def test_single_slot_duration_boundaries_preserve_conditions_and_refuse_residuals(
    language: str,
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    en = language == "en"
    query = (
        "Tomorrow find me a slot of 1 hour and 14 minutes from 3 pm to 4:14 pm"
        if en
        else "Domani cercami uno spazio di 1 ora e 14 minuti dalle 15 alle 16:14"
    )
    watch = (
        ". If none now, recheck and publish one alert in notifications before 2 pm."
        if en
        else ". Se ora non ci sono, ricontrolla e pubblica un solo avviso in notifiche prima delle 14."
    )
    t = replace(intake(query + watch), locale=language)
    p = build(t)
    assert p
    decision = partition(p.native_intake(), SCOPE)
    assert decision.intent
    assert decision.intent.duration_minutes == 74
    assert decision.intent.conditional_request
    assert decision.intent.conditional_request.publish_before.hour == 14
    longer = build(replace(intake(query.replace("14 min", "15 min") + watch), locale=language))
    assert longer
    limit = partition(longer.native_intake(), SCOPE)
    assert limit.intent is None
    assert limit.graph.parts[0].reason == "duration_exceeds_window"
    for extra in (
        " in total",
        " anche separati",
        " even in separate slots",
        " senza usare il calendario",
        " per un altro utente",
        " in Maria's calendar",
        " se puoi sposta tutto",
        " except lunch",
        " not necessarily consecutive",
        " più o meno",
        " or 30 minutes",
        " e domani",
    ):
        ambiguous = replace(intake(query + extra), locale=language)
        assert not build(ambiguous)
        assert restricted(ambiguous)
    assert not build(replace(intake(f"«{query}»"), locale=language))
    for bad in ("1h 64min", "1h -5min", "1.5", "1h and a bit", "-30 min"):
        source = query.replace("1 hour and 14 minutes" if en else "1 ora e 14 minuti", bad)
        assert build(replace(intake(source), locale=language)) is None


@pytest.mark.parametrize(
    ("text", "locale", "expected"),
    [
        ("Domani ho novanta minuti liberi dalle 15 alle 18?", "it", 90),
        ("Tra le 9 e le 11 domani sono libero per quarantacinque minuti?", "it", 45),
        ("Domani dalle 14 alle 17 c'è uno spazio di ventitré minuti?", "it", 23),
        ("Domani ci sono trentotto minuti di fila fra le 14 e le 16?", "it", 38),
        ("Riesci a trovarmi ventuno minuti liberi domani dalle 10 alle 11?", "it", 21),
        ("Puoi verificare se ho ventuno minuti liberi domani dalle 10 alle 11?", "it", 21),
        ("Tomorrow do I have ninety free minutes from 3 pm to 6 pm?", "en", 90),
        ("Am I free for forty-five minutes tomorrow between 09:00 and 11:00?", "en", 45),
        ("Is there a slot of twenty three minutes tomorrow between 2 pm and 5 pm?", "en", 23),
        ("Tomorrow are there thirty-eight consecutive minutes between 2 pm and 4 pm?", "en", 38),
        ("Can you check if I have twenty-one free minutes tomorrow from 10 am to 11 am?", "en", 21),
    ],
)
def test_direct_free_time_questions_retain_single_interval_and_authority(
    text: str, locale: str, expected: int
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    def turn(body: str) -> Intake:
        return replace(intake(body), locale=locale)

    t = turn(text)
    projection = build(t)
    assert projection
    assert projection.profile is Profile.AVAILABILITY
    assert restricted(t)
    decision = partition(projection.native_intake(), SCOPE)
    assert decision.intent
    assert decision.intent.duration_minutes == expected
    assert decision.intent.conditional_request is None
    wire = json.loads(projection.payload("route"))
    for s, piece in zip(wire["segments"], projection.pieces, strict=True):
        if piece.role == "ask" and piece.literal.casefold() in {
            "ho",
            "sono",
            "ci sono",
            "c'è",
            "do i have",
            "am i",
            "is there",
            "are there",
        }:
            assert s["text"].endswith("?")
            assert piece.literal in s["text"]
        if piece.role in ("duration", "day", "window_start", "window_end"):
            assert piece.literal.casefold() not in s["text"].casefold()
    assert not build(turn("«" + text + "»"))
    assert not build(turn("Explain " + text))
    for extra in (" Se non piove.", " Except before lunch.", " Anche a pezzi.", " In total."):
        extended = turn(text + extra)
        assert not build(extended)
        assert restricted(extended)


@pytest.mark.parametrize(
    "text",
    [
        "Domani ho novanta minuti liberi dalle 15 alle 18.",
        "Ho novanta minuti liberi tra le 10 e le 16 domani.",
        "Trovami qualche minuto libero domani tra le 10 e le 16.",
        "Do I have several free minutes tomorrow from 3 pm to 6 pm?",
        "Sono libero per 25 minuti domani tra le 14 e le 17.",
        "Ci sono trenta minuti liberi domani tra le 10 e le 12.",
        "Tomorrow I have twenty free minutes from 3 pm to 6 pm.",
        "Domani ho un'ora libera tra le 14 e le 17. E tu?",
        "Domani ho 27 minuti liberi dalle 15 alle 18 e posso spostare tutto?",
        "Tomorrow do I have twenty free minutes in total between 2 pm and 5 pm?",
    ],
)
def test_availability_never_derives_permission_from_declarations_or_disjoint_time(
    text: str,
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build

    assert not build(intake(text))


@pytest.mark.parametrize(
    ("locale", "window"),
    [
        ("it", "dalle quindici e quindici alle diciassette e quaranta"),
        ("it", "tra le quindici e un quarto e le diciassette e quaranta"),
        ("it", "fra le tre e un quarto pm e le cinque e quaranta pm"),
        ("it", "dalle quindici e un quarto fino alle 17:40"),
        ("en", "from THREE FIFTEEN PM until FIVE FORTY PM"),
        ("en", "between three fifteen pm and 5:40pm"),
        ("it", "tra le 15:15 e le 17:40"),
        ("it", "fra 15:15 e 17:40"),
        ("it", "dalle 15.15 fino alle 17.40"),
        ("it", "dalle ore 15:15 alle ore 17:40"),
        ("it", "15:15\u201317:40"),
        ("it", "15:15 - 17:40"),
        ("en", "from 3:15pm until 5:40pm"),
        ("en", "between 3:15 PM and 5:40 PM"),
        ("en", "3:15pm\u20135:40pm"),
        ("en", "15:15\u201417:40"),
        ("en", "15:15 to 17:40"),
    ],
)
def test_requested_window_source_order_and_civil_endpoints(locale: str, window: str) -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    en = locale == "en"
    day = "tomorrow" if en else "domani"
    amount = "an hour and a half free" if en else "un'ora e mezza libera"
    ask = "Could you find me" if en else "Mi trovi"
    command = "Check" if en else "Verifica se"
    ban = ". Do not move anything." if en else ". Non spostare niente."
    for order in permutations(("ASK", amount, day, window)):
        text = ", ".join(order) + ban
        source = replace(intake(text.replace("ASK", ask)), locale=locale)
        native = replace(intake(text.replace("ASK", command)), locale=locale)
        projection = build(source)
        assert projection, source.text
        assert restricted(source)
        wire = json.loads(projection.payload("route"))
        assert [p["text"] for p in wire["segments"] if "[time]" in p["text"]] == [
            "from [time]",
            "until [time]",
        ]
        for piece in projection.pieces:
            assert source.text[piece.start : piece.start + len(piece.literal)] == piece.literal
        for turn in (native, projection.native_intake()):
            decision = partition(turn, SCOPE)
            assert decision.intent
            assert decision.intent.window_start.isoformat() == "2027-01-15T15:15:00+01:00"
            assert decision.intent.window_end.isoformat() == "2027-01-15T17:40:00+01:00"
            assert decision.intent.duration_minutes == 90
            assert decision.intent.conditional_request is None
            assert "explicit_no_move" in decision.graph.parts[0].constraints
            assert partition(turn, Scope(panel=True)).intent is None


@pytest.mark.parametrize(
    "text",
    [
        "Mi trovi 23 minuti liberi domani dopo le 11?",
        "Find me a free slot tomorrow before 11 am.",
        "Domani ho mezz\u2019ora libera? Tra le 10 e le 13 solo se in sede.",
        "Check if I have 37 free minutes tomorrow from 10:15.",
        "Controlla se domani ho un buco di mezz'ora.",
        "Find 20 free minutes tomorrow 08:00-11:00 unless busy",
        "Domani, verifica se ho 35 minuti liberi dalle 15 alle 26",
        "Am I free tomorrow? Between 9 am and 10 am if possible.",
        "Trovami domani una mezz'ora libera",
        "Domani dalle 14 in poi sono libero per venti minuti?",
        "Can you find me 25 free minutes tomorrow 3 to 5 pm?",
        "Tra le 9 e le 10. Domani trovami 20 minuti liberi.",
        "Domani mi cerchi un intervallo libero?",
        "I need a free slot. Can you find one tomorrow?",
        "Could you check whether I'm free tomorrow after 3 pm?",
        "Domani ho uno spazio libero?",
        "Tomorrow 15:15\u201317:40, find 20 free minutes in total",
        "Tomorrow, find 30 free minutes from 3 to 6 pm.",
        "Tomorrow find 30 free minutes from 13pm to 5pm",
        "Tomorrow find 30 free minutes from 12pm to 6.",
        "Tomorrow find 30 free minutes from three to six pm.",
        "Tomorrow find 30 free minutes from three pm to six.",
        "Tomorrow find 30 free minutes from thirteen pm to five pm.",
        "Tomorrow find 30 free minutes from one sixty pm to five pm.",
        "Tomorrow find 30 free minutes from three pm to five pm unless it rains.",
        "Tomorrow find 30 free minutes from three pm to f\u0131ve pm.",
        "Cerca domani 30 minuti liberi tra quindici e sedici e diciassette.",
        "Cerca domani 30 minuti liberi tra le tre e le cinque pm.",
        "Cerca domani 30 minuti liberi dalle quindici e sessanta alle diciotto.",
        "Cerca domani 30 minuti liberi dalle quindici alle diciotto o alle venti.",
        "Domani 30 minuti liberi dalle quindici alle diciotto. Trova un orario.",
    ],
)
def test_partial_availability_never_grants_a_read_or_raw_fallback(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    for locale in ("en", "it"):
        turn = replace(intake(text), locale=locale)
        assert restricted(turn)
        assert not build(turn)
        assert not partition(turn, SCOPE).intent


@pytest.mark.parametrize(
    "text",
    [
        "Find free software for video editing",
        "Find me a recipe I can make in 45 minutes",
        "Trovami un film di novanta minuti da vedere questa settimana",
        "Find me three hours of jazz music",
        "Trovami un documentario di due ore",
        "Find me a train that takes two hours tomorrow",
        "Could I learn calligraphy in 10 minutes?",
        "Could I bake a cake in 30 minutes at 180 degrees?",
        "Avrei una domanda su un film di 95 minuti del 1997.",
        "Is it possible to bake bread in two hours?",
        "Avrei una domanda su un film di 95 minuti.",
        "I move tomorrow. How do I pack fragile glasses?",
        "Cosa significa la frase «mi sposti solo il corso di domani»?",
        "Che cosa significa «I prefer 15 minutes for practice»?",
        'What does "I prefer 15 minutes for practice" mean?',
        "Ho letto un libro per 30 minuti.",
        "Sono libero di scegliere?",
        "Can you find an article on free speech tomorrow?",
        "I have a 30 minute presentation tomorrow",
        "Mi trovi un corso di fotografia?",
        "Check the spelling of this word",
        "Explain how to find 20 free minutes tomorrow.",
        "«Trovami 25 minuti liberi domani»",
        "The document says find me an hour free tomorrow.",
    ],
)
def test_availability_hints_do_not_claim_unrelated_or_reported_text(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    assert not restricted(intake(text))
    assert not build(intake(text))


@pytest.mark.parametrize("locale", ["it", "en"])
@pytest.mark.parametrize("words", [False, True])
def test_duration_reply_requires_single_value_and_same_live_context(
    locale: str, words: bool
) -> None:
    from dante.modules.intelligence.application.turn_policy import resume_availability

    en = locale == "en"
    day = "tomorrow" if en else "domani"
    request = (
        f"Find me a free slot {day} from 3pm to 6pm. Do not move anything."
        if en
        else f"Mi trovi uno spazio libero {day} dalle 15 alle 18? Non spostare niente."
    )
    if words:
        request = request.replace("3pm to 6pm", "three pm to six pm").replace(
            "15 alle 18", "quindici alle diciotto"
        )
    prior = replace(intake(request), locale=locale)
    assert partition(prior, SCOPE).graph.parts[0].reason == "duration"

    def response(text: str) -> Intake:
        return replace(
            intake(text),
            locale=locale,
            owner=prior.owner,
            branch=prior.branch,
            accepted=NOW + timedelta(days=1),
        ).bind_new_turn(prior.branch, 2)

    reply = response("an hour and a quarter" if en else "un'ora e un quarto")
    decision = resume_availability((prior,), reply, SCOPE)
    assert decision.intent
    assert decision.intent.duration_minutes == 75
    assert decision.intent.window_start.isoformat() == "2027-01-15T15:00:00+01:00"
    assert decision.intent.conditional_request is None
    assert "explicit_no_move" in decision.graph.parts[0].constraints
    assert decision.graph.intake.request == reply.request
    assert [s.revision for s in decision.graph.intake.segments] == [1, 1, 2]
    assert not resume_availability((prior,), reply, Scope()).intent
    assert resume_availability((prior,), response("180"), SCOPE).intent
    for explicit in ("180 minuti di fila", "three consecutive hours"):
        result = resume_availability((prior,), response(explicit), SCOPE)
        assert result.intent
        assert result.intent.duration_minutes == 180
    assert (
        resume_availability((prior,), response("181"), SCOPE).graph.parts[0].reason
        == "duration_exceeds_window"
    )
    for altered in (
        replace(reply, owner=uuid4()),
        replace(reply, branch=uuid4()),
        replace(reply, zone="Europe/London"),
        replace(reply, revision=1),
        replace(reply, accepted=NOW - timedelta(seconds=1)),
        replace(reply, accepted=NOW + timedelta(days=2)),
        replace(reply, request=prior.request),
        *(
            response(value)
            for value in (
                "0",
                "45?",
                "45 or 30",
                "45 minuti in totale",
                "45 minutes if possible",
                "«45»",
                "Sì",
                "yes",
                "45. Sposta tutto.",
            )
        ),
    ):
        assert not resume_availability((prior,), altered, SCOPE).intent
    for extra in (" Se non piove.", " Except for lunch.", " In total.", " 30 minutes."):
        altered = replace(intake(request + extra), owner=prior.owner, branch=prior.branch)
        assert not resume_availability((altered,), reply, SCOPE).intent


def test_duration_reply_rechecks_watch_deadline_on_original_date() -> None:
    from dante.modules.intelligence.application.turn_policy import resume_availability

    prior = intake(
        TEXT.replace("oggi", "domani").replace("45 minuti consecutivi", "uno spazio libero")
    )
    reply = replace(
        intake("30 minuti"),
        owner=prior.owner,
        branch=prior.branch,
        accepted=NOW + timedelta(days=1),
    )
    reply = reply.bind_new_turn(prior.branch, 2)
    timely = resume_availability((prior,), reply, SCOPE)
    assert timely.intent
    assert timely.intent.conditional_request
    assert (
        timely.intent.conditional_request.publish_before.isoformat() == "2027-01-15T14:00:00+01:00"
    )
    late = resume_availability(
        (prior,), replace(reply, accepted=reply.accepted + timedelta(hours=2)), SCOPE
    )
    assert late.intent
    assert late.intent.conditional_request is None
    assert late.graph.parts[1].reason == "no_future_check"


@pytest.mark.parametrize(
    ("zone", "transition", "local", "first", "second"),
    [
        ("Europe/Rome", "2027-10-31", "02:15", "00:15", "01:15"),
        ("America/New_York", "2027-11-07", "01:30", "05:30", "06:30"),
        ("Australia/Lord_Howe", "2027-04-04", "01:45", "14:45", "15:15"),
    ],
)
def test_clock_reply_selects_an_instant_only_on_the_original_branch(
    zone: str, transition: str, local: str, first: str, second: str
) -> None:
    from zoneinfo import ZoneInfo

    from dante.modules.intelligence.application.turn_policy import resume_availability

    now = datetime.fromisoformat(transition).replace(tzinfo=ZoneInfo(zone)) - timedelta(hours=4)
    for start, end in ((local, "05:00"), ("00:05", local)):
        prior = replace(
            intake(
                f"Check tomorrow from {start} to {end} for 15 free minutes. Do not move anything."
            ),
            zone=zone,
            accepted=now,
        )
        assert partition(prior, SCOPE).graph.parts[0].reason == "repeated_time"

        def turn(answer: str, prior: Intake = prior) -> Intake:
            return replace(
                intake(answer),
                owner=prior.owner,
                branch=prior.branch,
                zone=zone,
                accepted=now + timedelta(minutes=15),
            ).bind_new_turn(prior.branch, 2)

        for choice, expected in (
            ("la prima", first),
            ("second", second),
            ("the first one", first),
            ("la seconda volta", second),
        ):
            reply = turn(choice)
            result = resume_availability((prior,), reply, SCOPE)
            assert result.intent
            instant = result.intent.window_start if start == local else result.intent.window_end
            assert instant.astimezone(UTC).strftime("%H:%M") == expected
            assert instant.date().isoformat() == transition
            assert result.intent.conditional_request is None
            assert "explicit_no_move" in result.graph.parts[0].constraints
            assert not resume_availability((prior,), reply, Scope()).intent
        for rejected in (
            turn("yes"),
            turn("prima o seconda"),
            turn("second if possible"),
            turn("«la prima»"),
            turn("03:45"),
            turn("la prima. Sposta tutto."),
            replace(turn("second"), owner=uuid4()),
            replace(turn("second"), branch=uuid4()),
            replace(turn("second"), zone="UTC"),
            replace(turn("first"), accepted=now + timedelta(days=2)),
        ):
            assert not resume_availability((prior,), rejected, SCOPE).intent


@pytest.mark.parametrize(
    ("source", "expected_start", "expected_end"),
    [
        ("from twelve oh five am to twelve pm", "00:05", "12:00"),
        ("from one twenty-three am until two fifty nine pm", "01:23", "14:59"),
        ("between eleven thirty am and one oh one pm", "11:30", "13:01"),
        ("dalle dodici e mezza alle ventitré e tre quarti", "12:30", "23:45"),
        ("tra le sedici e sedici e le ventuno e ventitré", "16:16", "21:23"),
        ("dalle diciannove alle ventitre e cinquantanove", "19:00", "23:59"),
    ],
)
def test_word_clocks_preserve_civil_minutes_in_both_locales(
    source: str, expected_start: str, expected_end: str
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build

    for locale in ("it", "en"):
        masked = replace(intake(f"Tomorrow find 43 free minutes {source}."), locale=locale)
        direct = replace(intake(f"Verifica se domani ho 43 minuti liberi {source}."), locale=locale)
        projection = build(masked)
        assert projection
        for turn in (direct, projection.native_intake()):
            intent = partition(turn, SCOPE).intent
            assert intent
            assert intent.window_start.strftime("%H:%M") == expected_start
            assert intent.window_end.strftime("%H:%M") == expected_end
            assert intent.duration_minutes == 43
            assert not intent.conditional_request


@pytest.mark.parametrize(
    ("month", "day", "reason"), [(3, 27, "missing_time"), (10, 30, "repeated_time")]
)
def test_word_clocks_retain_dst_clarification(month: int, day: int, reason: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.intelligence.application.turn_policy import resume_availability

    now = datetime(2027, month, day, 19, tzinfo=UTC)
    for window in (
        "from two fifteen am to five thirty am",
        "dalle due e un quarto am alle cinque e mezza am",
    ):
        source = replace(intake(f"Find 20 free minutes tomorrow {window}."), accepted=now)
        projection = build(source)
        assert projection
        prior = projection.native_intake()
        assert partition(prior, SCOPE).graph.parts[0].reason == reason
        answer = "at three fifteen am" if month == 3 else "the second one"
        reply = replace(
            intake(answer),
            owner=prior.owner,
            branch=prior.branch,
            accepted=now + timedelta(minutes=1),
        ).bind_new_turn(prior.branch, 2)
        intent = resume_availability((prior,), reply, SCOPE).intent
        assert intent
        assert intent.window_start.astimezone(UTC).strftime("%H:%M") == "01:15"
        assert not intent.conditional_request


def test_clock_reply_cannot_select_two_endpoints_or_shift_a_missing_time() -> None:
    from dante.modules.intelligence.application.turn_policy import resume_availability

    for month, day, left, right, choice in (
        (10, 30, "02:05", "02:55", "la seconda"),
        (3, 27, "02:15", "05:30", "la prima"),
        (3, 27, "02:15", "05:30", "02:45"),
        (3, 27, "02:15", "05:30", "03:45 se non piove"),
        (3, 27, "02:15", "05:30", "06:00"),
        (3, 27, "02:15", "05:30", "03:15 oppure 03:30"),
    ):
        prior = replace(
            intake(f"Verifica se domani dalle {left} alle {right} ho 10 minuti liberi."),
            accepted=datetime(2027, month, day, 19, tzinfo=UTC),
        )
        reply = replace(
            intake(choice),
            owner=prior.owner,
            branch=prior.branch,
            accepted=prior.accepted + timedelta(minutes=1),
        ).bind_new_turn(prior.branch, 2)
        assert not resume_availability((prior,), reply, SCOPE).intent


@pytest.mark.parametrize(
    "sentence",
    [
        "Ho letto un libro alle 17.",
        "Alle 14:30 sono arrivato alla stazione.",
        "La mostra inizia alle 11. Ho comprato il biglietto.",
        "Ci sono dei musicisti dopo le 19. Che genere suonano?",
        "Voglio correre, mangio alle 12, ho comprato una fotocamera",
        "I arrived after 8. I bought a ticket.",
    ],
)
def test_a_clock_and_an_assertion_do_not_make_an_availability_question(sentence: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    for locale in ("it", "en"):
        turn = replace(intake(sentence), locale=locale)
        assert not restricted(turn)
        assert not build(turn)
        assert not partition(turn, SCOPE).intent


@pytest.mark.parametrize(
    "sentence",
    [
        "Ho tempo alle 17",
        "Domani sono libero dopo le 12",
        "Ho un impegno alle 11?",
        "Ho 20 minuti liberi dopo le 10.",
        "Domani sono disponibile dalle 9 alle 11.",
        "Puoi verificare se ho tempo dopo le 12",
        "Do I have time after 11",
        "Do I have time after three fifteen pm?",
        "Would I have time tomorrow before five pm?",
        "Ho tempo dopo le quattordici e mezza?",
        "Potresti trovarmi tempo domani dalle quindici?",
        "I need time. After three pm.",
        "Am I free before 10",
        "Are there any openings after 10?",
        "Trova uno spazio. Dopo le 18.",
    ],
)
def test_an_incomplete_availability_request_remains_local(sentence: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    for locale in ("it", "en"):
        turn = replace(intake(sentence), locale=locale)
        assert restricted(turn)
        assert not build(turn)
        assert not partition(turn, SCOPE).intent


@pytest.mark.parametrize(
    ("profile", "text"),
    [
        (Profile.MEMORY, "Preferisco 35 minuti per Restauro"),
        (Profile.AVAILABILITY, "Cercami domani dalle 15 alle 18 37 minuti consecutivi"),
        (
            Profile.MOVE,
            "Potresti spostare soltanto Ceramica del 2090-03-07 alle 11:30. Non toccare la serie",
        ),
    ],
)
def test_masked_proof_checks_exact_metadata_at_delivery_and_adoption(
    profile: Profile, text: str
) -> None:
    from typing import Any
    from zoneinfo import ZoneInfo

    from dante.modules.intelligence.application.interpretation_routes import build

    first = datetime(2027, 10, 31, 2, 15, tzinfo=ZoneInfo("Europe/Rome"))
    t = replace(intake(text), accepted=first)
    p = build(t)
    assert p
    assert p.profile is profile
    payload, view = p.expose(uuid7(), "test")
    entries = [
        {
            "role": x.role,
            "segment": s["segment"],
            "quote": s["text"],
            **({} if profile is Profile.MEMORY else {"applies_to": x.scope}),
        }
        for x, s in zip(p.pieces, json.loads(payload)["segments"], strict=True)
    ]
    doc = (
        {
            "claims": [{"local": "x", "kind": "preference", "act": "declare", "anchors": entries}],
            "links": [],
        }
        if profile is Profile.MEMORY
        else {"parts": entries}
    )
    body = json.dumps({"profile": profile, **doc})
    proof = p.received(view, view.binding.attempt, "test", body, 1)
    owner = t.bind_new_turn(t.branch, 2)
    assert proof.for_owner(owner).text == p.canonical
    second = first.replace(fold=1)
    raw: Any = profile.value
    from dante.modules.intelligence.application.interpretation import MaskedIntake

    masked = proof.candidate.intake
    assert isinstance(masked, MaskedIntake)
    raw_digest: Any = bytearray(masked.source_digest)
    head, *tail = masked.segments
    raw_mode: Any = head.mode.value
    for changed in (
        replace(masked, accepted=second),
        replace(masked, source_digest=raw_digest),
        replace(masked, revision=True),
        replace(masked, segments=(replace(head, mode=raw_mode), *tail)),
        replace(masked, segments=(replace(head, revision=True), *tail)),
    ):
        with pytest.raises(ProposalError):
            replace(proof, candidate=replace(proof.candidate, intake=changed)).for_owner(owner)
        with pytest.raises(ProposalError):
            p.received(replace(view, intake=changed), view.binding.attempt, "test", body, 1)
    with pytest.raises(ProposalError):
        replace(proof, candidate=replace(proof.candidate, profile=raw)).for_owner(owner)
    with pytest.raises(ProposalError):
        replace(p, profile=raw).expose(uuid7(), "test")
    anchor, *others = proof.candidate.anchors
    if anchor.start == 0:
        with pytest.raises(ProposalError):
            replace(
                proof,
                candidate=replace(proof.candidate, anchors=(replace(anchor, start=False), *others)),
            ).for_owner(owner)
        with pytest.raises(ProposalError):
            replace(p, pieces=(replace(p.pieces[0], start=False), *p.pieces[1:])).expose(
                uuid7(), "test"
            )
    seg, *rest = owner.segments
    for altered_owner in (
        replace(owner, accepted=second),
        replace(owner, segments=(replace(seg, start=False), *rest)),
        replace(owner, segments=(replace(seg, mode=raw_mode), *rest)),
    ):
        with pytest.raises(ProposalError):
            proof.for_owner(altered_owner)
    assert proof.for_owner(replace(owner, accepted=first.astimezone(UTC))).text == p.canonical


@pytest.mark.parametrize(
    ("locale", "condition"),
    [
        ("it", "quando smette di piovere"),
        ("it", "o Lettura"),
        ("it", "a   patto che sia aperto"),
        ("it", "finché rimane aperto"),
        ("it", "a meno che cambi il turno"),
        ("it", "nel caso in cui ci sia posto"),
        ("it", "ma prima controlla il meteo"),
        ("it", "a partire da lunedì"),
        ("en", "when the doors open"),
        ("en", "or Reading"),
        ("en", "depending   on the weather"),
        ("en", "while the studio is open"),
        ("en", "until the season ends"),
        ("en", "as soon as the venue opens"),
        ("en", "but check the weather first"),
        ("en", "depending on the weather"),
    ],
)
def test_conditions_are_not_subjects_across_native_and_masked_paths(
    locale: str, condition: str
) -> None:
    from dante.modules.intelligence.application import timeline_intent
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.intelligence.application.turn_policy import instance_request
    from dante.modules.memory.admission import declaration

    for subject in ("Radio 24", "Officina mobile", "Raku"):

        def commands(title: str) -> tuple[str, ...]:
            if locale == "it":
                return (
                    f"Per {title} preferisco 47 minuti",
                    f"Preferisco 47 minuti per {title}",
                    f"Sposta solo {title} del 2090-03-07 alle 12",
                    f"Puoi spostare soltanto {title} del 2090-03-07 alle 12?",
                    f"Crea evento {title} domani alle 12 per 47 minuti",
                )
            return (
                f"For {title} I prefer 47 minutes",
                f"I prefer 47 minutes for {title}",
                f"Move only {title} on 2090-03-07 to 12",
                f"Could you move just {title} on 2090-03-07 to 12?",
                f"Create event {title} tomorrow at 12 for 47 minutes",
            )

        native, preference, move, masked, create = commands(subject)
        assert declaration(native)
        assert build(intake(preference))
        assert instance_request(intake(move))
        assert build(intake(masked))
        assert timeline_intent.parse(create, NOW.date())
        native, preference, move, masked, create = commands(f"{subject} {condition}")
        assert not declaration(native)
        assert not timeline_intent.parse(create, NOW.date())
        assert not timeline_intent.extraction(create, NOW.date())
        assert not instance_request(intake(move))
        for source in (preference, masked, native, move):
            turn = replace(intake(source), locale=locale)
            assert not build(turn)
            assert restricted(turn)


@pytest.mark.parametrize(
    ("locale", "request_word", "watch", "move", "claim"),
    [
        ("it", "Mi puoi trovare", "Non spostare niente", "Mi sposti solo", "In merito a"),
        (
            "it",
            "Riusciresti a cercarmi",
            "Non spostare nulla",
            "Potresti spostarmi soltanto",
            "Quanto a",
        ),
        (
            "en",
            "Would you find me",
            "Do not move anything",
            "Would you move just",
            "With regard to",
        ),
        (
            "en",
            "Could you please find",
            "Don't move anything",
            "Can you please reschedule only",
            "As regards",
        ),
    ],
)
def test_direct_requests_keep_scope_across_unseen_word_orders(
    locale: str, request_word: str, watch: str, move: str, claim: str
) -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.intelligence.application.turn_policy import instance_request
    from dante.modules.memory.admission import declaration

    it = locale == "it"
    day, window, length = (
        ("domani", "dalle 10 alle 12", "57 minuti liberi")
        if it
        else ("tomorrow", "between 10 am and 12 pm", "57 free minutes")
    )
    for parts in permutations((request_word, day, window, length)):
        source = " ".join(parts) + ". " + watch
        turn = replace(intake(source), locale=locale)
        projection = build(turn)
        assert projection, source
        assert projection.profile is Profile.AVAILABILITY
        assert restricted(turn)
        assert "57" not in projection.payload("route")
        decision = partition(projection.native_intake(), SCOPE)
        assert decision.intent
        assert decision.intent.duration_minutes == 57
        assert not decision.intent.conditional_request
        for extra in (
            " salvo imprevisti",
            " unless I call",
            ". Even in separate slots",
            ". Solo se piove",
        ):
            unknown = replace(intake(source + extra), locale=locale)
            assert not build(unknown)
            assert restricted(unknown)
    date_time = "del 2090-03-07 alle 11:30" if it else "on 2090-03-07 to 11:30"
    value = "preferisco 53 minuti" if it else "I prefer 53 minutes"
    for subject in ("Laboratorio 42", "Pratica serale"):
        for source, profile in (
            (f"{move} {subject} {date_time}?", Profile.MOVE),
            (f"{claim} {subject}, {value}", Profile.MEMORY),
        ):
            turn = replace(intake(source), locale=locale)
            projection = build(turn)
            assert projection, source
            assert projection.profile is profile
            assert restricted(turn)
            assert subject not in projection.payload("route")
            canonical = projection.native_intake()
            if profile is Profile.MOVE:
                resolved = instance_request(canonical)
                assert resolved
                assert resolved.title == subject
                assert not resolved.notify
            else:
                saved = declaration(canonical.text)
                assert saved
                assert saved.minutes == 53


@pytest.mark.parametrize(
    "source",
    [
        "Quando avrei del tempo libero domani se il turno finisce presto?",
        "Any chance of a free slot tomorrow before 11 am?",
        "Avrei 43 minuti domani dalle 12 alle 16 se non piove?",
        "Any chance of 27 minutes tomorrow from 3 pm to 5 pm?",
        "Would I have half an hour tomorrow? 12:15\u201314:00.",
        "Tra le 9 e le 11. Quando potrei fare 25 minuti di pratica?",
        "Can you fit me in for 42 minutes tomorrow after 3 pm?",
        "C'è modo di ritagliarmi mezz'ora domani in mattinata?",
        "Per Fotografia preferisco. 50 minuti ma solo in ferie.",
        "I prefer this for cycling. In the morning when it's dry.",
        "Se cambia il turno. Potresti spostarmi la lezione di domani alle 9?",
        "After school. Would you reschedule the rehearsal tomorrow unless I call?",
    ],
)
def test_fragmented_or_out_of_profile_requests_are_local_only(source: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    for language in ("it", "en"):
        turn = replace(intake(source), locale=language)
        assert restricted(turn)
        assert not build(turn)
        assert not partition(turn, SCOPE).intent
        for example in ("Explain " + source.replace(". ", " "), "«" + source + "»"):
            quoted = replace(intake(example), locale=language)
            assert not build(quoted)
            assert not restricted(quoted)


@pytest.mark.parametrize(
    "source",
    [
        'What does "move" mean? Any chance of 27 minutes tomorrow from 3 pm to 5 pm?',
        "Cosa significa «sposta»? Per Lettura preferisco 47 minuti.",
    ],
)
def test_discussion_cannot_swallow_a_direct_request(source: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.intelligence.application.turn_policy import home_plan

    turn = intake(source)
    assert restricted(turn)
    assert not build(turn)
    assert home_plan(turn, lambda *_: None, quoted=False).route == "clarify"


@pytest.mark.parametrize(
    ("command", "title"),
    [
        ("Crea evento «Teatro o cinema» domani alle 12 per 47 minuti", "Teatro o cinema"),
        ('Create event "Theatre or cinema" tomorrow at 12 for 47 minutes', "Theatre or cinema"),
    ],
)
def test_explicit_title_preserves_a_literal_alternative(command: str, title: str) -> None:
    from dante.modules.intelligence.application import timeline_intent

    intent = timeline_intent.parse(command, NOW.date())
    assert intent
    assert intent.title == title


@pytest.mark.parametrize(
    ("language", "expression", "expected"),
    [
        ("it", "una ventina di minuti", None),
        ("en", "roughly one hour", None),
        ("it", "due ore e sessanta minuti", None),
        ("en", "one hour and sixty minutes", None),
        ("it", "un\u2019ora e venti minuti", 80),
        ("en", "one hour and thirty-five minutes", 95),
        ("it", "tre quarti d\u2019ora", 45),
        ("en", "a quarter of an hour", 15),
        ("it", "due ore e mezza", 150),
        ("en", "two hours and a half", 150),
        ("it", "ventitré minuti", 23),
        ("en", "ninety nine minutes", 99),
        ("it", "1h05min", 65),
        ("en", "24 hours", 1440),
        ("it", "24 ore e un minuto", None),
        ("en", "1 hour or 2 hours", None),
        ("it", "25 m", None),
        ("en", "25", None),
        ("en", "1.5 hours", None),
        ("it", "0 min", None),
    ],
)
def test_preference_and_series_use_the_complete_duration_or_abstain(
    language: str, expression: str, expected: int | None
) -> None:
    from dante.modules.chat.series_suggestion import recognize
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim, detail_minutes

    it = language == "it"
    title = "Riparazioni 3D" if it else "Book binding"
    direct = (
        f"Per {title} preferisco {expression} la sera"
        if it
        else f"For {title} I prefer {expression} in the evening"
    )
    deferred = (
        f"Preferisco la sera per {expression} per {title}"
        if it
        else f"I prefer evenings for {expression} for {title}"
    )
    original = (
        f"Quando posso aggiungere una sessione della serie {title} domani"
        if it
        else f"When can I add a session for the series {title} tomorrow"
    )
    inline = original + (" per " if it else " for ") + expression + "?"

    def source(text: str) -> Intake:
        return replace(intake(text), locale=language)

    assert not build(source(direct))
    native = ActivityClaim.from_source(source(direct))
    masked = build(source(deferred))
    assert restricted(source(deferred))
    request = recognize(source(inline))
    reply = recognize(source(expression), original)
    if expected is None:
        assert native is None
        assert masked is None
        assert request is None
        if expression.isdecimal():
            assert reply
            assert reply.minutes == int(expression)
        else:
            assert not reply
            assert detail_minutes(expression) is None
        return
    assert native
    assert masked
    assert masked.profile is Profile.MEMORY
    assert native == ActivityClaim.from_source(masked.native_intake())
    assert [f.minutes for f in native.fields] == [expected, None]
    assert request
    assert request == reply
    assert request.minutes == expected
    assert expression not in masked.payload("route")
    assert title not in masked.payload("route")
    (slot,) = (x for x in masked.pieces if x.role == "duration")
    assert deferred[slot.start : slot.start + len(expression)] == slot.literal == expression
    for extra in (" unless it rains", " se possibile", ". Non salvarlo"):
        assert not build(source(deferred + extra))
        assert not ActivityClaim.from_source(source(direct + extra))


@pytest.mark.parametrize("language", ["it", "en"])
def test_duration_blocks_keep_scope_under_correction_and_weekly_exception(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import ActivityClaim

    it = language == "it"
    for h in (1, 2, 12, 23):
        for m in (1, 17, 59):
            amount = f"{h}h{m}min"
            value = "sessioni da " + amount if it else "blocks of " + amount
            base = (
                f"Riguardo a Scrittura, preferisco {value} la sera"
                if it
                else f"As for Writing, I prefer evenings for {value}"
            )
            for scope, tail in (
                (
                    "weekly",
                    "Questa settimana preferisco un quarto d\u2019ora"
                    if it
                    else "This week I prefer a quarter hour",
                ),
                ("revision", "Anzi, un quarto d\u2019ora" if it else "Actually, a quarter hour"),
            ):
                p = build(replace(intake(base + ". " + tail), locale=language))
                assert p
                assert [(x.scope, x.literal) for x in p.pieces if x.role == "duration"] == [
                    ("base", value),
                    (scope, "un quarto d\u2019ora" if it else "a quarter hour"),
                ]
                evidence = ActivityClaim.from_source(p.native_intake())
                assert evidence
                assert [(f.minutes, f.weekly) for f in evidence.fields if f.minutes] == (
                    [(h * 60 + m, False), (15, True)] if scope == "weekly" else [(15, False)]
                )


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize(
    "title",
    [
        "Riparazioni 3D",
        "UX/UI",
        "C++",
        "Arte & Design",
        "1984",
        "Ricerca (A)",
        "Happy Hours",
        "Le ore",
        "Ora Blu",
    ],
)
def test_preference_prefix_is_not_a_complete_native_declaration(language: str, title: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim

    it = language == "it"
    subject = ("Per " if it else "For ") + title
    attitude = "preferisco" if it else "I prefer"
    period = "la mattina" if it else "in the morning"
    length = "un\u2019ora e mezza" if it else "one hour and a half"
    validity = "questa settimana" if it else "this week"

    def source(text: str) -> Intake:
        return replace(intake(text), locale=language)

    direct = source(f"{subject}, {attitude} {length} {period} {validity}")
    expected = ActivityClaim.from_source(direct)
    assert expected
    assert not build(direct)
    for statement in (
        f"{subject}, {period} {attitude} {length} {validity}",
        f"{subject}, {attitude} {validity} {length} {period}",
        f"{subject}, {validity}, {attitude} {period} {length}",
        f"{length}, {subject}, {attitude} {validity} {period}",
    ):
        t = source(statement)
        p = build(t)
        assert p, statement
        assert p.profile is Profile.MEMORY
        assert restricted(t)
        assert ActivityClaim.from_source(p.native_intake()) == expected
        assert [x.literal for x in p.pieces if x.role == "target"] == [title]
        assert title not in p.payload("route")
        for suffix in (" solo se possibile", " unless I change my mind", "?", ". Do not save this"):
            assert not build(source(statement + suffix))


@pytest.mark.parametrize("language", ["it", "en"])
def test_preference_units_keep_the_source_when_clarifying_a_namesake(language: str) -> None:
    from dante.modules.memory.admission import clarified_declaration, declaration

    original = (
        "Per Rilegatura preferisco un\u2019ora e mezza la sera"
        if language == "it"
        else "For Binding I prefer one hour and a half in the evening"
    )
    expected = declaration(original)
    assert expected
    for selector in ("la routine", "the recurring event"):
        rebuilt = clarified_declaration(original, selector, ())
        assert rebuilt
        confirmed = declaration(rebuilt)
        assert confirmed
        assert expected.fields() == confirmed.fields()
        assert confirmed.minutes == 90


@pytest.mark.parametrize("language", ["it", "en"])
def test_series_duration_with_incomplete_prefix_is_private(language: str) -> None:
    from dante.modules.chat.series_suggestion import addressed, recognize

    it = language == "it"
    prefix = "Quando posso aggiungere una sessione" if it else "When can I add a session"
    for marker in (
        ("della serie", "della routine", "dell'evento ricorrente")
        if it
        else ("for the series", "for the routine", "for the recurring event")
    ):
        for title in ("Le ore", "Happy Hours", "1984", "Ora Blu"):
            tail = f"{marker} {title} " + ("domani" if it else "tomorrow")
            source = replace(intake(f"{prefix} {tail}?"), locale=language)
            parsed = recognize(source)
            assert parsed
            assert parsed.subject.title == title.casefold()
            assert parsed.minutes is None
            for extra in ("da circa trenta minuti", "for roughly two hours", "for 45 m"):
                uncertain = replace(intake(f"{prefix} {extra} {tail}?"), locale=language)
                assert addressed(uncertain)
                assert not recognize(uncertain)


@pytest.mark.parametrize("language", ["it", "en"])
def test_preference_separators_preserve_exact_evidence(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim

    text = (
        "In   merito a Vetro  e Metallo, la  mia preferenza è un\u2019ora e  mezza"
        if language == "it"
        else "As  for Glass  and Metal, I  prefer one  hour and a half"
    )
    for ending in (
        "",
        ". Questa  settimana preferisco un quarto  d\u2019ora"
        if language == "it"
        else ". This  week I  prefer a quarter  hour",
        ", mi   correggo, venti minuti" if language == "it" else ", I   mean, twenty minutes",
    ):
        original = text + ending
        source = replace(intake(original), locale=language)
        assert restricted(source)
        masked = build(source)
        assert masked
        equivalent = build(replace(intake(" ".join(original.split())), locale=language))
        assert equivalent
        assert masked.payload("route") == equivalent.payload("route")
        for piece in masked.pieces:
            assert original[piece.start : piece.start + len(piece.literal)] == piece.literal
        evidence = ActivityClaim.from_source(masked.native_intake())
        assert evidence
        assert evidence == ActivityClaim.from_source(equivalent.native_intake())


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("validity", ["weekly", "future"])
def test_temporal_qualification_has_one_owner_across_preference_routes(
    language: str, validity: str
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim, declaration

    it = language == "it"
    title = "Incisione" if it else "Etching"
    subject = ("Per " if it else "For ") + title
    attitude = "preferisco la mattina" if it else "I prefer mornings"
    when = (
        ("questa settimana" if it else "this week")
        if validity == "weekly"
        else ("da domani" if it else "from tomorrow")
    )

    def source(text: str) -> Intake:
        return replace(intake(text), locale=language)

    assert not build(source(f"{attitude} {subject} {when}"))
    expected = ActivityClaim.from_source(source(f"{subject} {attitude} {when}"))
    assert expected
    for statement in (
        f"{subject} {when} {attitude}",
        f"{attitude} {subject}, {when}",
        f"{subject} {when}, {attitude}",
    ):
        t = source(statement)
        assert not declaration(statement)
        assert restricted(t)
        p = build(t)
        assert p
        assert ActivityClaim.from_source(p.native_intake()) == expected
        assert [(a.role, a.literal) for a in p.pieces if a.role in {"target", "validity"}] == [
            ("target", title),
            ("validity", when),
        ]
        for duplicate in (f"{when} {statement}", f"{statement} {when}"):
            assert not declaration(duplicate)
            assert not build(source(duplicate))


@pytest.mark.parametrize("language", ["it", "en"])
def test_series_start_selector_is_not_the_start_of_a_preference(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import ActivityClaim, declaration

    it = language == "it"
    for marker in (
        ("la routine", "la serie", "l'evento ricorrente")
        if it
        else ("the series", "the routine", "the recurring event")
    ):
        target = marker + (" Arte dal " if it else " Art from ") + "2090-05-01"
        subject = ("Per " if it else "For ") + target
        attitude = "preferisco la sera" if it else "I prefer evenings"
        direct = declaration(f"{subject} {attitude}")
        assert direct
        assert direct.title == target.casefold()
        assert not direct.date_phrase
        indirect = f"{attitude} {subject}"
        p = build(replace(intake(indirect), locale=language))
        assert p
        assert [x.literal for x in p.pieces if x.role == "target"] == [target]
        assert not any(x.role == "validity" for x in p.pieces)
        actual = ActivityClaim.from_source(p.native_intake())
        assert actual
        assert actual.title == direct.title
        assert actual.scheduled_for is None


def test_long_preposition_cannot_identify_a_different_activity_in_memory() -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import declaration

    text = "Per quanto riguarda Tessitura, preferisco quaranta minuti"
    assert not declaration(text)
    p = build(intake(text))
    assert p
    assert [a.literal for a in p.pieces if a.role == "target"] == ["Tessitura"]


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("order", ["target-first", "target-last"])
@pytest.mark.parametrize("change", ["minutes", "period", "both"])
def test_coordination_keeps_the_weekly_claim_on_its_own_source(
    language: str, order: str, change: str
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim, declaration

    it = language == "it"
    title = "Scultura e mosaico" if it else "Sketching and printmaking"
    target = ("per " if it else "for ") + title
    attitude = "preferisco" if it else "I prefer"
    remember = "Ricordati che" if it else "Remember that"
    base = "la sera per tre quarti d\u2019ora" if it else "evenings for forty-five minutes"
    duration = "mezz\u2019ora" if it else "half an hour"
    period = "al mattino" if it else "in the morning"
    when = "questa settimana" if it else "this week"
    modifiers = {"minutes": duration, "period": period, "both": f"{duration} {period}"}
    extra = modifiers[change]
    native = f"{remember} {target} {attitude} {base}"
    first = native if order == "target-first" else f"{remember} {attitude} {base} {target}"
    conjunction = "ma" if it else "but"
    alternative = "però" if it else "however"

    def source(text: str) -> Intake:
        return replace(intake(text), locale=language)

    for clause in (
        f"{when} {attitude} {extra}",
        f"{attitude} {when} {extra}",
        f"{attitude} {extra}, {when}",
    ):
        expected = ActivityClaim.from_source(source(f"{native}. {clause}"))
        assert expected
        for separator in (f". {conjunction} ", f"; {alternative}, "):
            part = source(first + separator + clause)
            if order == "target-first":
                assert ActivityClaim.from_source(part) == expected
                assert not build(part)
            else:
                projected = build(part)
                assert projected
                assert ActivityClaim.from_source(projected.native_intake()) == expected
        for separator in (", ", f" {conjunction} ", f", {conjunction} ", f", {alternative}, "):
            raw = f"  {first}{separator}{clause}.".replace(" ", " \t")
            t = source(raw)
            assert not declaration(raw)
            assert restricted(t)
            p = build(t)
            assert p
            assert p.profile is Profile.MEMORY
            assert ActivityClaim.from_source(p.native_intake()) == expected
            assert [x.scope for x in p.pieces if x.role == "directive"] == ["base"]
            assert [x.scope for x in p.pieces if x.role == "attitude"] == ["base", "weekly"]
            assert [x.scope for x in p.pieces if x.role == "validity"] == ["weekly"]
            assert [x.start for x in p.pieces] == sorted(x.start for x in p.pieces)
            for x in p.pieces:
                assert raw[x.start : x.start + len(x.literal)] == x.literal
                if x.role not in {"directive", "attitude"}:
                    assert x.literal not in p.payload("masked")
            assert not build(source(raw + " " + clause))
    for suffix in (
        f"{when} {attitude} {extra} {target}",
        f"{when} {attitude} {extra} " + ("se posso" if it else "when available"),
        f"{when} {attitude} {extra}?",
        f"{when} {attitude} {extra}, {when}",
        f"{when} {attitude} {extra}. " + ("Non salvare." if it else "Do not save."),
        f"{when} " + ("mia sorella preferisce " if it else "my sister prefers ") + extra,
        f"{when} {attitude} {extra}, " + ("anzi " if it else "actually ") + duration,
    ):
        t = source(f"{first}, {conjunction} {suffix}")
        assert not build(t)
        assert restricted(t)
        assert not ActivityClaim.from_source(t)


@pytest.mark.parametrize("language", ["it", "en"])
def test_weekly_dimension_requires_a_base_only_for_masked_links(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim, declaration

    it = language == "it"
    title = "Per Animazione" if it else "For Animation"
    attitude = "preferisco" if it else "I prefer"
    when = "questa settimana" if it else "this week"
    duration = "20 minuti" if it else "20 minutes"
    period = "la mattina" if it else "mornings"
    for base, override in (
        (duration, period),
        (period, duration),
        (duration, f"{duration} {period}"),
    ):
        for separator in (". ", "; ", ", ", " ma " if it else " but "):
            text = f"{title} {attitude} {base}{separator}{when} {attitude} {override}"
            t = replace(intake(text), locale=language)
            if separator in (". ", "; "):
                # Native declarations may explicitly state a weekly field
                # even if no corresponding standing rule was given.
                direct = ActivityClaim.from_source(t)
                assert direct
                assert {f.dimension for f in direct.fields if not f.weekly} == {
                    "minutes" if base == duration else "period"
                }
                assert {f.dimension for f in direct.fields if f.weekly} == {
                    name
                    for name, value in (("minutes", duration), ("period", period))
                    if value in override
                }
            else:
                assert not declaration(text)
                assert not ActivityClaim.from_source(t)
            assert restricted(t)
            assert not build(t)


@pytest.mark.parametrize("language", ["it", "en"])
def test_first_person_preference_does_not_change_the_target(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim, anchored

    it = language == "it"
    attitudes = (
        (
            "io preferisco",
            "di solito preferisco",
            "io in genere preferisco",
            "normalmente preferisco",
        )
        if it
        else ("I usually prefer", "I generally prefer", "I normally prefer", "usually I prefer")
    )
    subject = "Per Vetro 3D" if it else "For Glass 3D"
    value = "venti minuti la sera" if it else "twenty minutes in the evening"
    simple = "preferisco" if it else "I prefer"

    def source(text: str) -> Intake:
        return replace(intake(text), locale=language)

    expected = ActivityClaim.from_source(source(f"{subject} {simple} {value}"))
    assert expected
    for attitude in attitudes:
        raw = f"{subject} {attitude} {value}".replace(" ", "  ")
        direct = source(raw)
        assert not build(direct)
        assert ActivityClaim.from_source(direct) == expected
        profile = anchored(direct)
        assert profile
        assert profile.grounded(direct)
        proof = {a.role: a.quote for a in profile.claims[0].anchors}
        assert proof["target"] == subject.split(" ", 1)[1].replace(" ", "  ")
        assert proof["attitude"] == attitude.replace(" ", "  ")
        reversed_order = source(f"{attitude} {value} {subject}")
        assert restricted(reversed_order)
        p = build(reversed_order)
        assert p
        assert ActivityClaim.from_source(p.native_intake()) == expected


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("target_kind", ["activity", "routine", "event"])
def test_time_allocation_keeps_source_roles_and_scope(language: str, target_kind: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim, declaration

    it = language == "it"
    title = {
        "activity": "Legno e metallo" if it else "Wood & Metal",
        "routine": "routine Stampa 3D" if it else "routine 3D Printing",
        "event": "evento ricorrente Lab (A)" if it else "recurring event Lab (A)",
    }[target_kind]
    predicates = (
        (("Di solito preferisco dedicare", "a"), ("Io preferisco riservare", "a"))
        if it
        else (
            ("I usually prefer to spend", "on"),
            ("I prefer devoting", "to"),
            ("I generally prefer to allocate", "to"),
            ("I prefer to set aside", "for"),
            ("I prefer dedicating", "to"),
        )
    )
    value = "tre quarti d\u2019ora" if it else "three quarters of an hour"
    period = "la sera" if it else "in the evening"
    override = "questa settimana preferisco la mattina" if it else "this week I prefer mornings"
    revise = "anzi, venti minuti" if it else "actually, twenty minutes"
    native = f"Per {title} preferisco" if it else f"For {title} I prefer"
    shorter = "venti minuti" if it else "twenty minutes"
    future = "da domani" if it else "from tomorrow"

    def source(text: str) -> Intake:
        return replace(intake(text), locale=language)

    for predicate, connector in predicates:
        core = f"{predicate} {value} {connector} {title}"
        for base in (
            f"{core} {period}",
            f"{period}, {core}",
            f"{core}, {period}",
            f"{predicate} {value} {period} {connector} {title}",
            f"{'Per' if it else 'For'} {title}, {predicate} {value} {period}",
            f"{'Per' if it else 'For'} {title} {period} {predicate} {value}",
            f"{period}, {'per' if it else 'for'} {title} {predicate} {value}",
        ):
            for prefix, suffix, current, extra in (
                ("", "", value, ""),
                ("", ", " + revise, shorter, ""),
                ("", ", " + override, value, ". " + override),
                (future + ", ", "", value, ""),
            ):
                text = f"  {prefix}{base}{suffix}.".replace(" ", " \t")
                t = source(text)
                assert not declaration(text)
                assert restricted(t)
                p = build(t)
                assert p
                assert p.profile is Profile.MEMORY
                expected = ActivityClaim.from_source(
                    source(f"{prefix}{native} {current} {period}{extra}")
                )
                assert expected
                assert ActivityClaim.from_source(p.native_intake()) == expected
                wire = p.payload("opaque")
                assert not any(x in wire for x in (title, value, period, future, shorter))
                assert [x.start for x in p.pieces] == sorted(x.start for x in p.pieces)
                for x in p.pieces:
                    assert text[x.start : x.start + len(x.literal)] == x.literal
                roles = {x.role: " ".join(x.literal.split()) for x in p.pieces if x.scope == "base"}
                assert roles["target"] == title
                assert roles["duration"] == value
                assert roles["attitude"] == predicate
                assert roles["period"] == period
        for suffix in (
            "?",
            " se possibile",
            " unless free",
            " o altro",
            ". Non salvarlo.",
            " 12 min",
            " la sera la mattina",
        ):
            assert not build(source(core + suffix))
        for intro in ("Traduci: ", "Suppose ", "Lei dice: ", "They said: "):
            assert not build(source(intro + core))
        assert not build(source(f"«{core}»"))


@pytest.mark.parametrize(
    "text",
    [
        "Preferirei dedicare venti minuti a Vetro, se possibile",
        "Per Vetro di solito non preferisco la sera",
        "For Wood I don't prefer mornings",
        "For Wood I might prefer mornings",
        "For Wood I no longer prefer mornings",
        "For Wood I would usually prefer twenty minutes",
        "I might prefer to spend time on Wood. Twenty minutes, if possible.",
        "Per Vetro mia sorella dice che io preferisco la sera",
        "For Wood my sister says I prefer mornings",
        "Per Vetro ogni tanto preferisco la sera",
        "Per Vetro e memorizza il nome preferisco la sera",
        "For Wood and forget my name I prefer mornings",
        "For Wood I sometimes prefer mornings",
        "I prefer to spend 3 m on Wood",
        "For Wood, I prefer to set aside 40 minutes for Maps",
        "Per Rame, preferisco dedicare venti minuti a Legno",
        "Per Musica preferisco dedicare la sera",
        "For Glass I prefer to spend 45 minutes, unless I am busy",
        "I prefer to spend 33 minutes on Wood if I can",
        "Preferisco dedicare 30 minuti a Vetro e cancella Musica",
        "I prefer to spend 35 minutes on Wood, but only on Fridays",
        "I usually prefer to spend 33 minutes on Wood, actually 40 minutes unless busy",
    ],
)
def test_unresolved_personal_predicate_stays_local(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim, declaration

    t = intake(text)
    assert restricted(t)
    assert not build(t)
    assert not declaration(text)
    assert not ActivityClaim.from_source(t)


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("title", ["Archivio 3D", "C++", "1984", "Happy Hours", "Lab (A)"])
def test_temporal_value_before_predicate_keeps_independent_anchors(
    language: str, title: str
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim, declaration

    it = language == "it"
    subject = ("Per " if it else "For ") + title
    attitude = "io preferisco" if it else "I usually prefer"
    period = "la sera" if it else "in the evening"
    duration = "tre quarti d\u2019ora" if it else "three quarters of an hour"

    def source(text: str) -> Intake:
        return replace(intake(text), locale=language)

    expected = ActivityClaim.from_source(source(f"{subject} {attitude} {duration} {period}"))
    assert expected
    for role, first, last in (("duration", duration, period), ("period", period, duration)):
        t = source(f"{subject} {first} {attitude} {last}".replace(" ", "   "))
        assert restricted(t)
        assert not declaration(t.text)
        p = build(t)
        assert p
        assert ActivityClaim.from_source(p.native_intake()) == expected
        assert [(x.role, " ".join(x.literal.split())) for x in p.pieces[:2]] == [
            ("target", title),
            (role, first),
        ]
        for piece in p.pieces:
            assert t.text[piece.start : piece.start + len(piece.literal)] == piece.literal
        for invalid in (
            f"{subject} {first} {attitude} {first}",
            f"{subject} {first} {attitude} {last} {first}",
            f"{subject} {first} {attitude} {last}?",
            f"{subject} {first} {attitude} {last} unless free",
            f"{subject} {first} {attitude} {last}. Non memorizzare.",
        ):
            assert not declaration(invalid)
            assert not build(source(invalid))


@pytest.mark.parametrize(
    "text",
    [
        "Per Studio 1500 minuti io preferisco la mattina",
        "Per Studio 30 m preferisco la mattina",
        "For Wood 0 minutes I prefer mornings",
        "For Wood in the evening during winter I prefer 45 minutes",
        "Per Studio la sera solo in ferie preferisco 45 minuti",
        "For Wood I sometimes prefer to spend 45 minutes on Reading",
        "Per Studio 15 minuti o 30 minuti preferisco la sera",
    ],
)
def test_title_residue_cannot_hide_a_limit_or_conflict(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import declaration

    assert not declaration(text)
    assert not build(intake(text))
    assert restricted(intake(text))


@pytest.mark.parametrize(
    "text",
    [
        "Vorrei 3 idee per la cena",
        "Vorrei leggere 4 libri",
        "I would rather see 2 examples",
    ],
)
def test_ordinary_numeric_dialogue_does_not_signal_a_preference(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    assert not build(intake(text))
    assert not restricted(intake(text))


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("validity", ["future", "weekly", "ordinary", "exception"])
def test_named_action_uses_the_same_preference_scope(language: str, validity: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import (
        ActivityClaim,
        anchored,
        clarified_declaration,
        declaration,
    )

    it = language == "it"
    title = "Impaginazione" if it else "Book design"
    plain = f"Per {title} preferisco" if it else f"For {title} I prefer"
    verbs = ("fare", "studiare") if it else ("doing", "studying", "to do", "to study")
    attitude = "io di solito preferisco" if it else "I usually prefer"
    week = "questa settimana" if it else "this week"
    future = "da domani" if it else "from tomorrow"
    exception = (
        ". Questa settimana preferisco venti minuti."
        if it
        else ". This week I prefer twenty minutes."
    )
    prefix = {"future": future + " ", "weekly": week + " "}.get(validity, "")
    suffix = exception if validity == "exception" else ""
    length = "tre quarti d'ora" if it else "three quarters of an hour"
    period = "la sera" if it else "in the evening"
    link = "per" if it else "for"

    def source(text: str) -> Intake:
        return replace(intake(text), locale=language)

    for verb in verbs:
        predicate = f"{attitude} {verb}"
        for current, standard in (
            (f"{link} {length}", length),
            (f"{link} {length} {period}", f"{length} {period}"),
            (f"{period} {link} {length}", f"{period} {length}"),
            (period, period),
        ):
            original = f"{prefix}{predicate} {title} {current}{suffix}"
            t = source(original)
            base = source(f"{prefix}{plain} {standard}{suffix}")
            claim = ActivityClaim.from_source(base)
            assert claim
            assert ActivityClaim.from_source(t) == claim
            assert not build(t)
            evidence = anchored(t)
            assert evidence
            assert {a.role: a.quote for a in evidence.claims[0].anchors}["target"] == title
            resolved = clarified_declaration(original, "la routine" if it else "the routine")
            assert resolved
            updated = declaration(resolved)
            assert updated
            assert updated.fields() == claim.fields
            assert updated.title == "routine " + title.lower()
            assert not declaration(original + "?")


@pytest.mark.parametrize(
    "text",
    [
        "Da domani preferisco fare Disegno per 20 minuti per 45 minuti",
        "From tomorrow I prefer doing Design for 20 minutes for 45 minutes",
        "Da domani preferisco studiare Disegno se possibile per 30 minuti",
        "I prefer doing Design only if free for 25 minutes",
        "Preferisco fare Fotografia la sera la mattina",
        "I prefer doing Design for 3 m",
        "I prefer doing Design for 5 minutes unless away",
    ],
)
def test_named_action_cannot_absorb_extra_values_or_guards(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim, declaration

    assert not declaration(text)
    assert not build(intake(text))
    assert restricted(intake(text))
    assert not ActivityClaim.from_source(intake(text))


@pytest.mark.parametrize("language", ["it", "en"])
def test_unresolved_memory_directives_restrict_only_direct_speech(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    for command in (
        "Tieni a mente che il mio colore preferito è il verde",
        "Please remember my preferred material is linen",
        "Memorizza la mia taglia solo quando te lo confermerò",
        "Non salvare il mio indirizzo se cambio casa",
        "Please do not store my postcode",
        "Don\u2019t keep this in memory unless I ask again",
        "Non ricordare dove ho parcheggiato",
        "Non tenerlo in memoria",
        "Save this in memory for me",
        "Never remember that name",
        "Aggiorna la mia preferenza per le consegne",
        "Forget what I told you about my neighbour",
    ):
        for context in ("", "Un dettaglio. ", "Thanks, and ", "Poi "):
            turn = replace(intake(context + command), locale=language)
            assert restricted(turn), turn.text
            assert not build(turn)
        for discussion in ("Explain ", "Traduci: ", "The document says "):
            assert not restricted(replace(intake(discussion + command), locale=language))
        assert not restricted(replace(intake("«" + command + "»"), locale=language))
    for ordinary in (
        "I remember that movie",
        "Come faccio a memorizzare il vocabolario?",
        "Save time by walking",
        "My laptop is low on memory",
        "Quanto costa aggiornare un telefono?",
        "Do you remember that movie?",
        "Remind me tomorrow",
        "Ricordami di comprare il pane",
        "I prefer option 2",
        "Preferisco la proposta 1",
    ):
        assert not restricted(replace(intake(ordinary), locale=language)), ordinary


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("validity", [False, True])
def test_separate_corrections_require_disjoint_dimensions_and_the_same_base(
    language: str, validity: bool
) -> None:
    from itertools import permutations, product

    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim

    it = language == "it"
    prefix = ("Questa settimana " if it else "This week ") if validity else ""
    first = prefix + (
        "Per Stampa 3D preferisco 47 minuti la sera"
        if it
        else "For Printmaking I prefer 47 minutes in the evening"
    )
    fixes = (
        ("Anzi,  venticinque minuti", "Mi correggo, la mattina")
        if it
        else ("Actually,  twenty-five minutes", "I mean, in the morning")
    )
    for (a, b), (gap1, gap2) in product(permutations(fixes), product((". ", ", ", "; "), repeat=2)):
        text = first + gap1 + a + gap2 + b
        turn = replace(intake(text), locale=language)
        p = build(turn)
        assert p, text
        assert p.profile is Profile.MEMORY
        wire = p.payload("route")
        assert "47" not in wire
        assert "Stampa" not in wire
        assert "Printmaking" not in wire
        assert wire.count("[correction]") == 2
        groups: dict[str, list[dict[str, str]]] = {}
        for item, exposed in zip(p.pieces, json.loads(wire)["segments"], strict=True):
            assert text[item.start : item.start + len(item.literal)] == item.literal
            groups.setdefault(item.scope, []).append(
                {"segment": exposed["segment"], "role": item.role, "quote": exposed["text"]}
            )
        assert len(groups) == 3
        claims = [
            {
                "local": k,
                "kind": "preference",
                "act": "declare" if k == "base" else "correct",
                "anchors": v,
            }
            for k, v in groups.items()
        ]
        links = [{"from": k, "to": "base", "relation": "corrects"} for k in groups if k != "base"]
        doc = {"profile": p.profile, "claims": claims[::-1], "links": links[::-1]}
        proof = p.verify(uuid7(), "route", json.dumps(doc), 10)
        result = ActivityClaim.from_source(proof.for_owner(turn.bind_new_turn(turn.branch, 2)))
        assert result
        assert len(result.fields) == 2
        assert all(field.weekly == validity for field in result.fields)
        assert {field.dimension: field.minutes or field.period for field in result.fields} == {
            "minutes": 25,
            "period": "morning",
        }
        for broken in (
            links[:1],
            [links[0], links[0]],
            [links[0], dict(links[1], to=links[0]["from"])],
            [links[0], dict(links[1], relation="exception_to")],
        ):
            with pytest.raises(ProposalError):
                p.verify(uuid7(), "route", json.dumps(dict(doc, links=broken)), 10)
    for conflict in (
        fixes[0],
        "Anzi, 10 minuti" if it else "Actually, 10 minutes",
        fixes[1] + (" se posso" if it else " if possible"),
        fixes[1] + (" per Danza" if it else " for Cycling"),
        "Questa settimana preferisco la mattina" if it else "This week I prefer mornings",
    ):
        t = replace(intake(f"{first}. {fixes[0]}. {conflict}"), locale=language)
        assert not build(t)
        assert restricted(t)


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("kind", ["activity", "routine", "event"])
def test_fronted_modifiers_keep_the_named_or_referenced_subject_and_source(
    language: str, kind: str
) -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.memory.admission import ActivityClaim, referenced_choice

    it = language == "it"
    title, pointer = {
        "activity": ("Studio 3D", "la stessa attività" if it else "the previous activity"),
        "routine": ("routine Uno", "la stessa routine" if it else "that routine"),
        "event": (
            "evento ricorrente Alba" if it else "recurring event Dawn",
            "lo stesso evento ricorrente" if it else "the same recurring event",
        ),
    }[kind]
    prefix = "Per " if it else "For "
    attitude = "io preferisco" if it else "I prefer"
    length = "un\u2019ora e mezza" if it else "one hour and a half"
    period = "la mattina" if it else "in the morning"
    when = "questa settimana" if it else "this week"

    def source(text: str) -> Intake:
        return replace(intake(text), locale=language)

    canonical = f"{prefix}{title} {attitude} {length} {period} {when}"
    expected = ActivityClaim.from_source(source(canonical))
    assert expected
    for order in permutations((when, length, period)):
        for count in (1, 2):
            before = " ".join(order[:count])
            after = " ".join(order[count:])
            for space in (" ", "  ", ", "):
                raw = f"{prefix}{title} {before}{space}{attitude} {after}"
                turn = source(raw)
                assert restricted(turn)
                projection = build(turn)
                assert projection, raw
                assert ActivityClaim.from_source(projection.native_intake()) == expected
                proof = {f.role: f.literal for f in projection.pieces}
                assert proof == {
                    "target": title,
                    "attitude": attitude,
                    "validity": when,
                    "period": period,
                    "duration": length,
                }
                for f in projection.pieces:
                    assert raw[f.start : f.start + len(f.literal)] == f.literal
                masked = projection.payload("route")
                assert not any(token in masked for token in (title, when, length, period))
                segments = json.loads(masked)["segments"]
                anchors = [
                    {"segment": s["segment"], "role": piece.role, "quote": s["text"]}
                    for piece, s in zip(projection.pieces, segments, strict=True)
                ]
                claim = {"local": "p", "act": "declare", "kind": "preference"}
                doc = {"profile": projection.profile, "links": []}
                proposal = dict(doc, claims=[dict(claim, anchors=anchors[::-1])])
                result = projection.verify(uuid7(), "route", json.dumps(proposal), 10)
                bound = result.for_owner(turn.bind_new_turn(turn.branch, 2))
                assert ActivityClaim.from_source(bound) == expected
                for index in range(len(anchors)):
                    partial = anchors[:index] + anchors[index + 1 :]
                    bad = dict(doc, claims=[dict(claim, anchors=partial)])
                    with pytest.raises(ProposalError):
                        projection.verify(uuid7(), "route", json.dumps(bad), 10)

                indirect = raw.replace(title, pointer, 1)
                ref = source(indirect)
                assert not build(ref)
                assert not ActivityClaim.from_source(ref)
                choice = referenced_choice(indirect, source=ref)
                assert choice, indirect
                assert choice.title == pointer
                assert choice.minutes == 90
                assert choice.period == "morning"
                assert choice.weekly
                assert not referenced_choice(indirect, source=turn)
            for problem in (
                when,
                length,
                period,
                "solo se posso" if it else "only if free",
                "2h80min",
                "10000 min",
            ):
                changed = raw.replace(title, title + " " + problem, 1)
                assert not build(source(changed)), changed
                assert not ActivityClaim.from_source(source(changed))


@pytest.mark.parametrize(
    ("locale", "ask", "length", "minutes", "period", "next_week"),
    [
        ("it", "Trovami", "due ore", 120, "questa settimana", False),
        ("it", "Ritagliami", "un'ora e mezza", 90, "durante questa settimana", False),
        ("en", "Fit me in for", "three quarters of an hour", 45, "during next week", True),
        ("en", "Could you find me", "an hour and a quarter", 75, "this week", False),
        ("it", "Mi cerchi", "trentatré minuti liberi", 33, "la prossima settimana", True),
        ("en", "Look for", "forty-seven consecutive minutes", 47, "next week", True),
        ("it", "Puoi cercarmi", "un buco di mezz\u2019ora", 30, "settimana prossima", True),
        ("en", "Find", "a free slot of 1h23m", 83, "this week", False),
    ],
)
def test_whole_week_slot_keeps_requested_length_and_local_week(
    locale: str, ask: str, length: str, minutes: int, period: str, next_week: bool
) -> None:
    from itertools import permutations
    from zoneinfo import ZoneInfo

    from dante.modules.chat.ask import parse_ask
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.intelligence.application.turn_policy import home_plan

    for parts in permutations((ask, length, period)):
        for zone in ("Pacific/Kiritimati", "America/Los_Angeles", "Europe/Rome"):
            now = datetime(2026, 12, 27, 16, 23, 12, tzinfo=UTC)
            turn = replace(intake(", ".join(parts) + "?"), accepted=now, locale=locale, zone=zone)
            assert (
                home_plan(turn, lambda q, d: parse_ask(q, d, None), quoted=False).route
                == "availability"
            )
            assert build(turn) is None
            assert not partition(turn, Scope()).intent
            decision = partition(turn, SCOPE)
            assert decision.part("watch") is None
            intent = decision.intent
            assert intent, turn.text
            assert intent.duration_minutes == minutes
            assert intent.conditional_request is None
            local = ZoneInfo(zone)
            monday = datetime(2026, 12, 28, tzinfo=local)
            if zone == "Pacific/Kiritimati":
                monday += timedelta(days=7)
            assert intent.window_start == (
                monday if next_week else now.replace(second=0) + timedelta(minutes=1)
            )
            assert intent.window_end == monday + timedelta(days=7 if next_week else 0)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Trovami domani 1 ora e 37 minuti dalle 11 alle 15", 97),
        ("Tomorrow from 9 am to 3 pm find me ninety-three minutes", 93),
        ("Tra le 13 e le 16, mi trovi domani tre quarti d\u2019ora?", 45),
        ("Find tomorrow from nine am to eleven am half an hour", 30),
    ],
)
def test_plain_duration_in_a_complete_slot_query_keeps_its_unit(source: str, expected: int) -> None:
    from dante.modules.intelligence.application.turn_policy import home_plan

    turn = intake(source)
    decision = partition(turn, SCOPE)
    assert decision.intent
    assert decision.intent.duration_minutes == expected
    assert decision.intent.conditional_request is None
    assert home_plan(turn, lambda *_: None, quoted=False).route == "availability"


@pytest.mark.parametrize(
    "source",
    [
        "Trovami due ore questa settimana se non piove.",
        "Could you find me an hour next week on Wednesday?",
        "Questa settimana trovami due ore in totale per raggiungere il mio obiettivo",
        "Find 82 minutes this week. Only after lunch.",
        "Look for three hours this week, in separate slots",
        "Trovami 27 minuti la prossima settimana e avvisami se si libera qualcosa",
        "Trovami 15 minuti questa settimana. Sposta l\u2019appuntamento.",
        "Could you find me 32 minutes this week? If not, let me know.",
        "Find me 47 minutes this week from 4 pm to 6 pm",
        "Trovami un\u2019ora e venti minuti questa settimana solo se è libero Marco",
        "Trovami un\u2019ora questa settimana e anche la prossima settimana",
        "This week find me 35m",
        "Next week find me 1 hour and 60 minutes",
    ],
)
def test_unresolved_slot_qualifiers_never_authorize_an_unqualified_search(source: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    turn = intake(source)
    assert not partition(turn, SCOPE).intent
    assert not build(turn)
    assert restricted(turn)


@pytest.mark.parametrize("locale", ["it", "en"])
@pytest.mark.parametrize("clock", ["08:25-10:35", "dalle 14 alle 16", "tra le 11 e le 13"])
def test_declared_comparison_does_not_infer_calendar_authority(locale: str, clock: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    for instruction in (
        "Confronta le opzioni.",
        "Compare both alternatives.",
        "Metti a confronto le proposte.",
    ):
        statement = f"Ho solo {clock}. Posso disegnare o correre."
        for text in (f"{statement} {instruction}", f"{instruction} {statement}"):
            turn = replace(intake(text), locale=locale)
            assert not restricted(turn)
            assert not build(turn)
            assert not partition(turn, SCOPE).intent
            for extra in (
                "Ho tempo?",
                "Are there any openings?",
                "Trova un intervallo.",
                "Sposta la riunione alle 14.",
                "Ho una fascia disponibile dalle 12 alle 15.",
                "Domani 08:15\u201310:00.",
                "Tomorrow from nine am to ten am.",
                "Fra le otto e le nove.",
            ):
                mixed = replace(intake(f"{text} {extra}"), locale=locale)
                assert restricted(mixed), extra
                assert not build(mixed)
            assert restricted(replace(intake(f"Ho solo {clock}? {instruction}"), locale=locale))


@pytest.mark.parametrize("role_key", ['"role"', r'"r\u006fle"'])
@pytest.mark.parametrize("insert_first", [False, True])
def test_duplicate_role_cannot_be_resolved_by_property_order(
    role_key: str, insert_first: bool
) -> None:
    original = '"role": "ask"'
    competing = f'{role_key}: "other"'
    fields = (competing, original) if insert_first else (original, competing)
    payload = QUERY.replace(original, ", ".join(fields), 1)
    assert payload != QUERY
    with pytest.raises(ProposalError, match="invalid_json") as failure:
        propose(intake(TEXT), payload)
    assert failure.value.args == ("invalid_json",)


@pytest.mark.parametrize("lang", ["it", "en"])
def test_middle_subject_keeps_independent_duration_and_band_without_exposure(lang: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import ActivityClaim

    for subject in ("Legatoria", "Orto comune", "Danza moderna"):
        for minutes in (25, 45, 75):
            raw = (
                f"Preferisco {minutes} minuti per {subject} la mattina"
                if lang == "it"
                else f"I prefer {minutes} minutes for {subject} in the morning"
            )
            t = replace(intake(raw), locale=lang)
            projection = build(t)
            assert projection, raw
            assert projection.profile is Profile.MEMORY, raw
            assert subject not in projection.payload("route")
            assert [x.role for x in projection.pieces] == [
                "attitude",
                "duration",
                "target",
                "period",
            ]
            assert [x.literal for x in projection.pieces if x.role == "target"] == [subject]
            assert ActivityClaim.from_source(projection.native_intake())
            for residue in (" se possibile", " unless busy", "?", " e cambia il calendario"):
                assert not build(replace(intake(raw + residue), locale=lang))


@pytest.mark.parametrize("lang", ["it", "en"])
@pytest.mark.parametrize("gap", ["  ", "\t", " \u00a0 "])
def test_projection_restores_source_spans_and_masks_each_constituent(lang: str, gap: str) -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    en = lang == "en"
    blocks = (
        ("could you find me", "tomorrow", "43 free minutes", "from 2 pm to 6 pm")
        if en
        else ("mi puoi trovare", "domani", "43 minuti liberi", "dalle 14 alle 18")
    )
    ban = "Do not move anything" if en else "Non spostare niente"
    protect = "Do not touch the series" if en else "Non toccare la serie"
    verb = "Would you reschedule" if en else "Mi riprogrammi"
    dest = "to 13:15" if en else "alle 13:15"
    subject = "only Clay and glass on 2092-04-04" if en else "solo Argilla e vetro del 2092-04-04"
    cases = [" ".join(order) + ". " + ban for order in permutations(blocks)]
    cases.extend(
        f"{protect}. {command}?"
        for command in (
            f"{verb} {subject} {dest}",
            f"{dest}, {verb} {subject}",
            f"{verb} {dest} {subject}",
        )
    )
    for text in cases:
        source = replace(intake(text.replace(" ", gap)), locale=lang)
        clean = build(replace(intake(text), locale=lang))
        projection = build(source)
        assert clean
        assert projection, text
        assert projection.canonical == clean.canonical
        assert projection.payload("route") == clean.payload("route")
        assert restricted(source)
        for part in projection.pieces:
            assert source.text[part.start : part.start + len(part.literal)] == part.literal
        extra = " Only if confirmed." if en else " Solo se confermato."
        qualified = replace(intake(source.text + extra), locale=lang)
        assert not build(qualified)
        assert restricted(qualified)
        cut = replace(intake(source.text.replace(gap, "\n", 1)), locale=lang)
        assert not build(cut)
    for prefix in (
        "The document says " if en else "Il documento dice ",
        "Show me how " if en else "Mostrami come ",
    ):
        assert not build(replace(intake((prefix + cases[0]).replace(" ", gap)), locale=lang))


def test_revisit_follows_only_the_open_premise_on_verified_adjacent_sources() -> None:
    from dante.modules.intelligence.application.turn_policy import resume_availability

    root = replace(
        intake(
            TEXT.replace(
                "oggi tra le 15 e le 18 ho 45 minuti consecutivi",
                "domani dalle 02:30 alle 04:00 ho uno spazio libero",
            ).replace("prima delle 14", "prima delle 02:15")
        ),
        accepted=datetime(2027, 10, 30, 20, tzinfo=UTC),
    )

    def step(text: str, rev: int) -> Intake:
        return replace(
            intake(text),
            owner=root.owner,
            branch=root.branch,
            accepted=root.accepted + timedelta(minutes=rev),
        ).bind_new_turn(root.branch, rev)

    amount, window, deadline = step("45 minuti", 2), step("la seconda", 3), step("la prima", 4)
    for prior in (
        replace(root, revision=True),
        replace(root, segments=(replace(root.segments[0], start=True), *root.segments[1:])),
    ):
        assert not resume_availability((prior,), amount, SCOPE).intent
        assert not resume_availability((prior, amount, window), deadline, SCOPE).intent
    first = resume_availability((root,), amount, SCOPE)
    assert first.open_question
    assert first.open_question.goal == "availability"
    pending = resume_availability((root, amount), window, SCOPE)
    assert pending.open_question
    assert pending.open_question.goal == "watch"
    resolved = resume_availability((root, amount, window), deadline, SCOPE)
    assert resolved.intent
    assert resolved.intent.conditional_request
    assert pending.intent
    assert pending.intent.window_start == resolved.intent.window_start
    read, monitor = resolved.graph.parts
    assert read.revision == 3
    assert monitor.revision == 4
    assert "reply2" not in read.sources
    assert "reply2" in monitor.sources
    assert not resolved.open_question
    for invalid in (
        step("la prima", 5),
        replace(deadline, segments=(replace(deadline.segments[0], ref="foreign"),)),
        step("45 minuti", 4),
    ):
        assert not resume_availability((root, amount, window), invalid, SCOPE).intent
    assert not resume_availability((root, amount, window), deadline, Scope(15, True, False)).intent
    completed = replace(intake(TEXT), owner=root.owner, branch=root.branch, accepted=root.accepted)
    assert not resume_availability((completed,), amount, SCOPE).intent


@pytest.mark.parametrize("lang", ["it", "en"])
def test_indirect_questions_bind_to_their_own_punctuation_and_whole_interval(lang: str) -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    en = lang == "en"
    questions = ("would I have", "would there be") if en else ("avrei", "ci sarebbero")
    details = (
        ("tomorrow", "43 free minutes", "from 2 pm to 6 pm")
        if en
        else ("domani", "43 minuti liberi", "dalle 14 alle 18")
    )
    for question in questions:
        for parts in permutations((*details, question)):
            body = ", ".join(parts)
            turn = replace(intake(body + "?"), locale=lang)
            projection = build(turn)
            assert projection
            (phrase,) = (piece for piece in projection.pieces if piece.role == "ask")
            assert phrase.literal == question
            assert phrase.public == f"[question] {question} ...?"
            intent = partition(projection.native_intake(), SCOPE).intent
            assert intent
            assert intent.duration_minutes == 43
            for suffix in (
                ".",
                ". Why?" if en else ". Perché?",
                " unless it rains?" if en else " salvo pioggia?",
            ):
                different = replace(intake(body + suffix), locale=lang)
                assert not build(different)
                assert restricted(different)
