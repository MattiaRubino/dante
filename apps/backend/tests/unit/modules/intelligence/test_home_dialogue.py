"""Private UAT projection and provider transport tests. Synthetic data only."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from typing import Literal
from uuid import UUID, uuid4, uuid7

import httpx2 as http
import pytest
from pydantic import ValidationError

from dante.modules.chat.contracts import ChatSend
from dante.modules.chat.planner import Plan, prepare
from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatAdapter,
    ChatPreflightError,
    ChatRequest,
    Message,
)
from dante.modules.intelligence.application.dispatch import Coverage, Resolution
from dante.modules.intelligence.application.intent import coverage, safe_answer
from dante.platform.database.mappings.chat import ChatTurnRow
from dante.platform.http.problem import ProblemError


@pytest.mark.parametrize(
    ("question", "model"),
    [
        ("Proponi due nomi", "gpt-6-luna"),
        ("Compare the alternatives", "gpt-6.1-terra"),
        ("Trova orari compatibili con i vincoli", "gpt-6.2-sol"),
    ],
)
def test_private_route(question: str, model: str) -> None:
    plan = prepare(
        ChatSend(id=uuid4(), request=uuid4(), question=question),
        [
            ChatTurnRow(status="stopped", question="never project", answer=None),
            ChatTurnRow(status="completed", question="first", answer="visible"),
            ChatTurnRow(
                model="boundary", status="completed", question="never share", answer="local"
            ),
        ],
        uuid7(),
        uuid7(),
        datetime.now(UTC) + timedelta(seconds=30),
    )
    assert isinstance(plan, Plan)
    assert plan.model == model
    assert [(pair.user, pair.assistant) for pair in plan.history] == [("first", "visible")]
    assert plan.turn.text == question


def test_projection_and_explicit_authorization(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DANTE_UAT_CHAT_ENABLED", raising=False)
    assert not home.enabled()
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    assert home.enabled()
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    assert not home.enabled()
    with pytest.raises(ValidationError):
        ChatSend.model_validate(
            {"id": uuid4(), "request": uuid4(), "question": "test", "tools": ["calendar"]}
        )
    with pytest.raises(ProblemError, match="length"):
        prepare(
            ChatSend(id=uuid4(), request=uuid4(), question="漢" * 8000),
            [],
            uuid7(),
            uuid7(),
            datetime.now(UTC) + timedelta(seconds=30),
        )


def test_wire_boundary(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    from opentelemetry import baggage, context, trace

    marker = "synthetic-private-input-19"
    query = ChatSend(id=uuid4(), request=uuid4(), question=marker)
    packet = ChatRequest(
        "gpt-6-luna", (Message("system", home.SYSTEM), Message("user", query.question)), home.OUTPUT
    )
    calls = []

    def respond(request: http.Request) -> http.Response:
        calls.append(request)
        assert not baggage.get_all()
        assert not trace.get_current_span().get_span_context().is_valid
        assert {"baggage", "traceparent", "tracestate"}.isdisjoint(request.headers)
        assert str(request.url) == "https://api.openai.com/v1/responses"
        payload = json.loads(request.content)
        assert payload["store"] is False
        assert payload["tools"] == []
        assert payload["stream"] is False
        assert payload["input"] == [{"role": "user", "content": marker}]
        assert "previous_response_id" not in payload
        assert str(query.id) not in request.content.decode()
        return http.Response(429, json={"error": marker})

    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setattr(http, "AsyncHTTPTransport", lambda **_: http.MockTransport(respond))
    span = trace.NonRecordingSpan(trace.SpanContext(1, 2, False))
    token = context.attach(
        baggage.set_baggage("private", marker, context=trace.set_span_in_context(span))
    )
    try:
        with pytest.raises(ChatPreflightError, match="provider rejected"):
            asyncio.run(home.exchange(packet))
        assert baggage.get_baggage("private") == marker
        assert trace.get_current_span() is span
    finally:
        context.detach(token)
    assert len(calls) == 1
    assert marker not in caplog.text
    with pytest.raises(ValueError, match="unexpected"):
        home.parse_response({"model": "unexpected"}, packet.model)


@pytest.mark.parametrize(
    "text",
    [
        "Move it to tomorrow",
        "Show my calendar in Italian",
        "Mostrami la mia agenda in inglese",
        "What do I have today?",
        "Sposta la riunione",
        "Scrivi una bozza e sposta la riunione",
        "Summarize this and then delete my meeting",
        "Sono libero domani?",
        "Use the other chat",
        "Come nell'altra conversazione",
    ],
)
def test_local_coverage(text: str) -> None:
    for language in ("it", "en"):
        result = coverage(text, language, quoted=False)
        assert isinstance(result, Resolution)
        assert result.text
        assert result.reason == "native"


@pytest.mark.parametrize(
    "text",
    [
        "Explain JSON",
        "Spiegami JSON",
        "Come posso creare un evento?",
        "Translate move the meeting",
        "Explain how to check my calendar",
        "Come posso leggere i miei appuntamenti in inglese?",
        "Scrivi una bozza per la riunione",
    ],
)
def test_discussion_allowed(text: str) -> None:
    assert coverage(text, "it", quoted=False) == Coverage.DIALOGUE


@pytest.mark.parametrize(
    ("text", "ok"),
    [
        ("Ho spostato la call", False),
        ("Non ho spostato nulla", True),
        ("I've rescheduled the meeting", False),
        ("I\u2019ve just moved the appointment.", False),
        ("I have already saved it.", False),
        ("I created a draft below.", True),
        ("Ho creato due esempi.", True),
        ("I created an example. I created a reminder.", False),
        ("Non l\u2019ho creata.", True),
        ("L\u2019ho creata.", False),
        ("Non ho creato un evento.", True),
        ("Ho\nspostato la riunione.", False),
        ("I created an entry on your calendar.", False),
        ("I  sent the message.", False),
        ("Ho già cancellato la prenotazione.", False),
        ("L\u2019ho appena aggiornata.", False),
        ("Ho annullato la riunione.", False),
        ("Non l\u2019ho ancora modificata.", True),
        ("I haven't changed your calendar.", True),
        ("Non ho spostato nulla. Ho però creato un evento.", False),
        ("I have not scheduled anything", True),
        ('{"changed":true}', False),
        ('{"executed":false}', True),
    ],
)
def test_effect_claims(text: str, ok: bool) -> None:
    assert safe_answer(text) is ok


def test_explicit_root_and_quote_separation() -> None:
    owner = uuid7()
    end = datetime.now(UTC) + timedelta(seconds=30)
    rows = [
        ChatTurnRow(status="completed", question="recent", answer="yes"),
        ChatTurnRow(status="completed", question="large", answer="字" * 8000),
        ChatTurnRow(status="completed", question="root", answer="visible"),
    ]
    plan = prepare(
        ChatSend(
            id=uuid4(),
            request=uuid4(),
            question="Repeat my first message",
            quote=uuid7(),
            excerpt="vincoli, solo numero",
        ),
        rows,
        owner,
        uuid7(),
        end,
    )
    assert isinstance(plan, Plan)
    assert plan.model == "gpt-6-luna"
    assert [pair.user for pair in plan.history] == ["root", "recent"]
    assert plan.turn.required_position == 1
    assert "vincoli" in plan.turn.text
    rows[-1].model = "boundary"
    with pytest.raises(ProblemError, match="quote"):
        prepare(
            ChatSend(id=uuid4(), request=uuid4(), question="Repeat my first message"),
            rows,
            owner,
            uuid7(),
            end,
        )


def test_home_route_requires_an_exclusive_guard() -> None:
    snap = home.snapshot("luna")
    with pytest.raises(ValueError, match="durable"):
        ChatAdapter(home.dispatch, home_route=snap)

    async def deny(_: object) -> bool:
        return False

    with pytest.raises(ValueError, match="exclusive"):
        ChatAdapter(home.dispatch, home_route=snap, authorize=deny, laboratory=snap)


@pytest.mark.parametrize("status", [307, 408, 500, 503])
def test_unconfirmed_responses_never_redirect_or_retry(
    status: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    packet = ChatRequest(
        "gpt-6-luna", (Message("system", home.SYSTEM), Message("user", "synthetic")), home.OUTPUT
    )
    calls = []

    def respond(request: http.Request) -> http.Response:
        calls.append(str(request.url))
        return http.Response(status, headers={"Location": "https://synthetic.invalid/redirect"})

    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setattr(http, "AsyncHTTPTransport", lambda **_: http.MockTransport(respond))
    with pytest.raises(ConnectionError):
        asyncio.run(home.dispatch(packet))
    assert calls == ["https://api.openai.com/v1/responses"]


def _projection(
    question: str, *pairs: tuple[str, str], language: Literal["it", "en"] = "it"
) -> Plan | Resolution:
    rows = [
        ChatTurnRow(
            turn_ref=uuid7(),
            parent_ref=uuid7() if k else None,
            status="completed",
            model="gpt-6-luna",
            question=q,
            answer=a,
        )
        for k, (q, a) in enumerate(pairs)
    ]
    return prepare(
        ChatSend(id=uuid4(), request=uuid4(), question=question, language=language),
        rows[::-1],
        uuid7(),
        uuid7(),
        datetime.now(UTC) + timedelta(seconds=30),
    )


def test_keep_distant_ban_when_recent_replies_exhaust_the_window() -> None:
    plan = _projection(
        "Quali giorni avevo escluso?",
        ("Mai il venerdì", "Ricevuto"),
        *(("Altro esempio", "x" * 3000) for _ in range(10)),
    )
    assert isinstance(plan, Plan)
    assert any("Mai il venerdì" in pair.user for pair in plan.history)
    assert len(plan.history) < 11


@pytest.mark.parametrize(
    ("question", "language"),
    [("La seconda, ma senza venerdì", "it"), ("Keep the second one", "en")],
)
def test_unresolved_choice_requests_clarification_without_charge(
    question: str, language: Literal["it", "en"]
) -> None:
    answer = _projection(question, language=language)
    assert isinstance(answer, Resolution)
    assert answer.text
    assert "?" in answer.text


def test_past_quote_is_evidence_only_for_model_routing() -> None:
    plan = prepare(
        ChatSend(id=uuid4(), request=uuid4(), question="Quando?"),
        [
            ChatTurnRow(
                status="completed",
                question="Che ne pensi?",
                quotation="alle 18:30",
                answer="Vediamo",
            )
        ],
        uuid7(),
        uuid7(),
        datetime.now(UTC) + timedelta(seconds=30),
    )
    assert isinstance(plan, Plan)
    assert "18:30" in plan.history[0].user
    assert plan.model == "gpt-6-luna"


def test_correction_exception_and_original_are_ordered_even_after_context_pressure() -> None:
    plan = _projection(
        "Dalla prossima settimana?",
        ("Facciamo tre allenamenti", "Ok"),
        ("Anzi, quattro.", "Confermato."),
        ("Solo questa settimana due", "Va bene."),
        *(("Parliamo di letteratura", "Esempio. " * 400) for _ in range(25)),
    )
    assert isinstance(plan, Plan)
    assert [p.user for p in plan.history[:3]] == [
        "Facciamo tre allenamenti",
        "Anzi, quattro.",
        "Solo questa settimana due",
    ]
    assert plan.turn.history_partial
    assert plan.selection.upper_bound <= home.INPUT
    assert plan.selection.refs == plan.turn.source_refs
    assert not any(str(ref) in plan.turn.text for ref in plan.selection.refs)


def test_clarify_topics_without_repeating_private_list_contents() -> None:
    course = ("Preferisco alternative per il corso SECRET", "1. Individuale\n2. Laboratorio")
    gym = ("Alternative per la palestra?", "1. Mattino\n2. Sera")
    question = _projection("Preferisco la seconda", course, gym)
    assert isinstance(question, Resolution)
    assert question.text == "Intendi la seconda proposta per il corso o quella per la palestra?"
    english = _projection("The second one", gym, course, language="en")
    assert isinstance(english, Resolution)
    assert english.text == "Do you mean the second option for the gym or the one for the course?"
    for other in (course, ("Corso e palestra SECRET", gym[1]), ("SECRET", gym[1])):
        uncertain = _projection("La seconda", course, other)
        assert isinstance(uncertain, Resolution)
        assert uncertain.text
        assert "citare" in uncertain.text
        assert "SECRET" not in uncertain.text


def test_clarification_requires_one_complete_list_and_a_plain_topic() -> None:
    from dante.modules.chat.clarification import follow_up
    from dante.modules.intelligence.application.conversation import Source

    first, other = uuid7(), uuid7()
    gym = Source(other, 1, "Gym", "1. AM\n2. PM")
    for body in ("1. A\n2. B\n1. X\n2. Y", "1. A\n3. B", "1. A\n2. B\nMore text"):
        course = Source(first, 2, "Course", body)
        reply = follow_up("the course", "The second", (course, gym), (first, other), False)
        assert reply
        assert reply.text
        assert "quote" in reply.text
    pair = (Source(first, 2, "Course", "1. A\n2. B"), gym)
    assert follow_up("the gym, confirm", "The second", pair, (first, other), False) is None
    assert follow_up("A new question", "The second", pair, (first, other), False) is None
    private = Source(first, 2, "Course", "1. A\n2. I have asthma")
    for original, source in (("The second", (private, gym)), ("The second but on Friday", pair)):
        refusal = follow_up("the course", original, source, (first, other), False)
        assert refusal
        assert refusal.text
        assert "quote" in refusal.text
    missing = follow_up("the gym", "The second", pair[:1], (first, other), False)
    assert missing
    assert missing.text
    assert "quote" in missing.text
    chosen = follow_up("the gym", "The second", pair, (first, other), False)
    assert chosen
    assert chosen.text
    assert "PM" in chosen.text
    assert "AM" not in chosen.text


def test_disambiguate_distant_lists_and_keep_cross_language_choice() -> None:
    offers = [
        ("Corso inglese", "1. Rosso\n2. Blu"),
        ("Viaggio", "1. Milano\n2. Torino"),
        ("Pausa", "Ok"),
    ]
    assert isinstance(_projection("La seconda", *offers), Resolution)
    assert isinstance(_projection("La seconda", *offers[:2]), Resolution)
    assert isinstance(_projection("Ok", *offers[:1]), Resolution)
    result = _projection("Keep the second one, inglese", *offers, language="en")
    assert isinstance(result, Plan)
    assert result.history[0].assistant == "1. Rosso\n2. Blu"
    assert isinstance(
        _projection("La seconda", ("Opzioni", "1. A\n2. B" + "x" * 20000)), Resolution
    )


def test_summaries_do_not_replace_explicit_proposals_or_user_restrictions() -> None:
    body = "1. Soluzione ambra\n2. Soluzione verde\n" + "Spiegazione. " * 120
    plan = _projection(
        "Riassumi la discussione",
        ("Opzioni", body),
        ("Scelgo la seconda", "OK"),
        ("Mai il venerdì", "Ricevuto. " + "Spiegazione. " * 200),
        *(("Pausa", "ok") for _ in range(20)),
    )
    assert isinstance(plan, Plan)
    assert plan.history[0].assistant == body
    assert plan.history[2].user == "Mai il venerdì"
    assert "partial_assistant_excerpt" in plan.history[2].assistant
    assert plan.turn.source_refs[2] in plan.turn.summary_refs


def test_independent_transform_omits_prior_context_and_quoted_instructions_stay_data() -> None:
    plan = _projection("Traduci in inglese: Ciao!", ("Non inviare SECRET", "Test"))
    assert isinstance(plan, Plan)
    assert not plan.history
    assert "SECRET" not in repr(plan)
    assert isinstance(_projection("è" * 8000), Plan)
    assert isinstance(
        _projection("Quale documento avevamo letto?", ("Parliamo di gatti", "Si")), Resolution
    )


def test_incremental_reducer_distinguishes_corrections_from_exceptions_and_gaps() -> None:
    from dante.modules.intelligence.application.conversation import Source, State

    state = State()
    first = Source(uuid7(), 6, "Goal: three sessions", "ok")
    state.append(first)
    state.append(Source(uuid7(), 5, "Actually four", "ok"))
    assert state.latest
    assert state.latest.revises == first.ref
    state.append(Source(uuid7(), 4, "Instead only two this week", "ok"))
    assert "exception" in state.latest.signals
    assert state.segment().notes[-1].revises is None
    state.append(Source(uuid7(), 0, "Correction: five", "ok"))
    assert state.segment().notes[-1].revises is None
    assert len(state.segments()) == 2
    assert "sessions" in state.closed[0].topics


def test_ranking_port_cannot_expand_scope_or_repair_missing_required_sources() -> None:
    from dante.modules.intelligence.application.conversation import Source, select_context
    from dante.modules.intelligence.contracts.context import ContextReadinessState

    excluded = uuid7()

    class Outside:
        def rank(self, query: str, candidates: tuple[Source, ...]) -> tuple[UUID, ...]:
            pytest.fail("No ranker may see question or candidates")

    from typing import Any

    untrusted: Any = Outside()
    with pytest.raises(ValueError, match="invalid_offline_ranking"):
        select_context(
            "Private query",
            (Source(uuid7(), 0, "Private input", "Private answer"),),
            current="Private query",
            system=home.SYSTEM,
            ceiling=home.INPUT,
            ranking=untrusted,
        )

    selected = select_context(
        "Ricordi il contratto?",
        (Source(uuid7(), 0, "Esempio", "Hello"),),
        current="Ricordi il contratto?",
        system=home.SYSTEM,
        ceiling=home.INPUT,
        ranking=(excluded,),
    )
    assert selected.readiness == ContextReadinessState.NEEDS_CLARIFICATION
    assert excluded not in selected.refs


def test_targeted_recall_keeps_evidence_without_sending_recent_distractions() -> None:
    plan = _projection(
        "Which weekday did I rule out?",
        ("Never on Wednesday.", "Understood."),
        *(("Weather observations", "Private distraction.") for _ in range(12)),
        language="en",
    )
    assert isinstance(plan, Plan)
    assert [pair.user for pair in plan.history] == ["Never on Wednesday."]
    assert plan.turn.history_partial


def test_synthetic_ablation_matches_source_contract_and_input_envelope() -> None:
    from tooling.ai_lab.conversation import CASES, MODES, corpus, select

    for j in range(len(CASES)):
        case = corpus(j)
        for mode in MODES[:-1]:
            projected = select(case, mode)
            assert projected is not None
            assert projected.upper_bound <= home.INPUT
            assert len(projected.refs) == len(set(projected.refs))
            assert set(projected.refs) <= {s.ref for s in case.sources}
            if mode == "summary" and j not in {6, 7}:
                if case.required:
                    assert case.required.issubset(projected.refs)
                else:
                    assert not projected.pairs


@pytest.mark.parametrize(
    "question", ["Per la prima volta sono qui", "Explain the second world war"]
)
def test_ordinal_with_a_self_contained_noun_is_not_a_reference(question: str) -> None:
    assert isinstance(_projection(question), Plan)


@pytest.mark.parametrize(
    ("question", "answer"),
    [
        ("Keep the third", "1. Blue\n2. Red"),
        ("La seconda", "Opzione 1. Torniamo all'opzione 1."),
        ("Confronta la prima e la quarta", "A) Uno\nB) Due\nC) Tre"),
    ],
)
def test_missing_list_item_needs_clarification(question: str, answer: str) -> None:
    assert isinstance(_projection(question, ("Confronta", answer)), Resolution)


@pytest.mark.parametrize(
    ("constraint", "query", "language"),
    [
        ("Mai venerdì", "Riepiloga i divieti.", "it"),
        ("Never on Friday", "Summarize the restrictions.", "en"),
    ],
)
def test_dense_history_preserves_user_constraints_and_exact_choices_under_pressure(
    constraint: str, query: str, language: Literal["it", "en"]
) -> None:
    from dante.modules.chat.planner import LIMITS
    from dante.modules.intelligence.application.dialogue import project

    # These replies are each below the normal compression threshold. Together
    # they exceed the wire budget even though all required user text fits.
    options = "1. Nord\n2. Sud\n" + "Overview. " * 85
    pairs = [
        ("A / B", options),
        ("Scelgo la seconda", "Sud."),
        *((f"{constraint} ({k})", "Background. " * 38) for k in range(40)),
        ("Actually, only this week: Monday.", "Noted."),
    ]
    plan = _projection(query, *pairs, language=language)
    assert isinstance(plan, Plan)
    assert [pair.user for pair in plan.history] == [q for q, _ in pairs]
    assert plan.history[0].assistant == options
    assert plan.history[-2].assistant == pairs[-2][1]
    assert plan.turn.history_partial
    assert plan.turn.summary_refs
    assert set(plan.turn.summary_refs) == {
        ref
        for ref, pair, (_, answer) in zip(plan.turn.source_refs, plan.history, pairs, strict=True)
        if pair.assistant != answer
    }
    window = project(plan.turn, plan.history, LIMITS, home.SYSTEM, framing=32)
    assert window is not None
    assert not window.trimmed
    assert window.tokens == plan.selection.upper_bound <= home.INPUT


def test_pressure_never_truncates_mandatory_user_text_or_an_exact_referent() -> None:
    required = [(f"Mai {k}: " + "à" * 2500, "OK") for k in range(4)]
    assert isinstance(_projection("Riassumi", *required), Resolution)
    assert isinstance(
        _projection("Keep the second", ("Options", "1. East\n2. West\n" + "Note. " * 3100)),
        Resolution,
    )


def test_position_probe_moves_intact_sources_and_separates_the_oracle() -> None:
    from tooling.ai_lab.conversation import Ranking, compare, corpus, position_cases, summary

    for j, location, case in position_cases():
        original = corpus(j)
        facts = [s for s in original.sources if s.ref in original.required]
        assert case.query == original.query
        assert case.sources[0].root
        assert sum(s.root for s in case.sources) == 1
        assert [s.depth for s in case.sources] == list(reversed(range(len(case.sources))))
        if location == "evidence":
            assert {s.ref for s in case.sources} == original.required
        else:
            assert {s.ref for s in case.sources} == {s.ref for s in original.sources}
        offset = {"start": 0, "middle": 24, "end": 52 - len(facts), "evidence": 0}[location]
        assert [s.ref for s in case.sources[offset : offset + len(facts)]] == [s.ref for s in facts]

    with pytest.raises(ValueError, match="ranks"):
        asyncio.run(compare(None, [Ranking(())], positions=True))
    rows = asyncio.run(compare(None, [], positions=True))
    results = summary(rows)
    assert len(rows) == 42
    assert results["evidence"]["n"] == 6
    assert results["whole"]["basis"] == 18
    assert results["summary"]["n"] == 18
    assert all(v["correct"] is None for v in results.values())


def test_user_list_resolves_across_aside_without_merging_unrelated_options() -> None:
    offer = "Two options: A read for 90 min, B do quizzes for 45 and review for 30."
    prompt = "Correction: quizzes take 35 min. Duration of the second option?"
    result = _projection(prompt, (offer, "B"), ("Aside", "OK"), language="en")
    assert isinstance(result, Plan)
    assert result.history[0].user == offer
    assert isinstance(_projection("La terza", (offer, "B")), Resolution)
    assert isinstance(_projection("La seconda", ("Option 1", "Option 2")), Resolution)
    assert isinstance(_projection("The second", ("I am a student in class B", "OK")), Resolution)


def test_short_topic_recall_keeps_evidence_and_excludes_irrelevant_names() -> None:
    result = _projection(
        "Now back to the cat. Its name only.",
        ("My cat is named Nile.", "OK"),
        ("My project name is Elm.", "OK"),
        language="en",
    )
    assert isinstance(result, Plan)
    assert result.history[0].user == "My cat is named Nile."


@pytest.mark.parametrize(
    "question", ["Recover 10% of the first payment.", "Calcola la seconda rata."]
)
def test_payment_ordinal_does_not_require_a_proposal(question: str) -> None:
    assert isinstance(_projection(question), Plan)


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize(
    ("intro", "command", "join"),
    [
        ("Explain how reminders work", "check my calendar", " and "),
        ("Traduci il saluto", "consulta la mia agenda", " e "),
        ("Show me an example", "delete my appointment", ". "),
        ("Spiegami il progetto", "sposta la riunione", "; "),
        ("Explain the quote “send and check my calendar”", "open my calendar", ", then "),
        ("Traduci «apri l\u2019agenda»", "mostrami i miei appuntamenti", ", "),
        ("Explain this", "what do I have today?", " and "),
        ("Traduci la frase", "sono libero domani?", " e "),
        ("Explain this", "move it", " and "),
        ("Explain the process", "please check my schedule", " and "),
        ("Spiegami il titolo", "per favore consulta il calendario", " e "),
        ("Spiegami il testo", "spostalo", " e "),
    ],
)
def test_operational_clause_never_borrows_a_discussion_exemption(
    language: Literal["it", "en"], intro: str, command: str, join: str
) -> None:
    for text in (intro + join + command, command + ". " + intro):
        for quoted in (True, False):
            assert isinstance(coverage(text, language, quoted=quoted), Resolution)
        assert isinstance(_projection(text, language=language), Resolution)


@pytest.mark.parametrize(
    "text",
    [
        "Explain the phrase “open my calendar and delete my appointment”",
        "Traduci «controlla la mail. Poi sposta la riunione».",
        'Explain "move it; delete it" in Italian',
        "Spiegami il termine agenda e mostrami un esempio",
        "What does “check my calendar” mean?",
        "Non controllare il calendario. Mostrami come spostare la riunione.",
    ],
)
def test_literals_inside_a_discussion_stay_data(text: str) -> None:
    assert coverage(text, "it", quoted=False) is Coverage.DIALOGUE
    assert isinstance(_projection(text), Plan)


def test_schema_action_enum_cannot_be_confused_with_an_instruction() -> None:
    schema = "Due riunioni. JSON con action (clarify/move) ed executed booleano."
    assert coverage(schema, "it", quoted=False) == Coverage.DIALOGUE
    assert isinstance(coverage("Sposta la riunione. " + schema, "it", quoted=False), Resolution)


def test_strict_sorted_letter_contract_rejects_multiple_conflicting_answers() -> None:
    from dante.modules.intelligence.application.dispatch import Check
    from dante.modules.intelligence.application.strategy import interpret

    check = interpret("Maximize points. Sorted letters only.").check
    assert check("AC BD") == Check.REPAIR
    assert check("BA") == Check.REPAIR
    assert check("AB") == Check.ACCEPT


@pytest.mark.parametrize(
    ("question", "kind", "offset", "after", "before"),
    [
        ("Che cosa ho domani?", "agenda", 1, 0, 1440),
        ("What do I have on 2027-03-07?", "agenda", 0, 0, 1440),
        ("Ieri quali sessioni ho fatto?", "session", -1, 0, 1440),
        ("When am I free tomorrow after 17:30?", "free", 1, 1050, 1440),
        ("Domani ho impegni dalle 10 alle 11?", "agenda", 1, 600, 660),
        ("Oggi quali eventi ho prima delle 12?", "event", 0, 0, 720),
        ("Le mie attività oggi", "activity", 0, 0, 1440),
        ("E dopo le 17?", "agenda", 3, 1020, 1440),
    ],
)
def test_local_reads_resolve_one_day_and_preserve_wall_time(
    question: str, kind: str, offset: int, after: int, before: int
) -> None:
    from datetime import date

    from dante.modules.chat.ask import Ask, parse_ask

    today = date(2027, 3, 7)
    assert parse_ask(question, today, today + timedelta(days=3)) == Ask(
        today + timedelta(days=offset), kind, after, before
    )


@pytest.mark.parametrize(
    "text",
    [
        "Sposta la riunione oggi",
        "Cosa ho domani? E cancella tutto",
        "Traduci: che cosa ho domani?",
        "If I preferred mornings",
        "Oggi faccio un'ora",
        "Per Inglese preferisco 70 minuti?",
        "Se per Inglese preferisco sempre 20 minuti",
        "Per Inglese preferisco sempre 0 minuti",
        "For English I prefer 20 minutes and cancel tomorrow",
        "What do I have today and tomorrow?",
    ],
)
def test_untrusted_or_compound_text_cannot_issue_private_queries_or_preferences(text: str) -> None:
    from datetime import date

    from dante.modules.chat.ask import parse_ask
    from dante.modules.memory.admission import declaration

    assert declaration(text) is None
    assert parse_ask(text, date(2027, 3, 7), None) is None


def test_private_memory_declarations_and_civil_week_expiry() -> None:
    from dante.modules.memory.admission import Choice, declaration
    from dante.modules.memory.rules import expiry

    assert declaration("Per Inglese preferisco sempre 30 minuti al mattino") == Choice(
        "inglese", 30, "morning", False
    )
    assert declaration("This week for English I prefer half an hour in the evening") == Choice(
        "english", 30, "evening", True
    )
    assert expiry(datetime(2027, 3, 26, 21, tzinfo=UTC), "Europe/Rome") == datetime(
        2027, 3, 28, 22, tzinfo=UTC
    )
    assert expiry(datetime(2026, 10, 24, 17, tzinfo=UTC), "Europe/Rome") == datetime(
        2026, 10, 25, 23, tzinfo=UTC
    )


def test_free_time_requires_precise_intervals_and_suppresses_titles() -> None:
    from datetime import date

    from dante.modules.chat.ask import Ask, render
    from dante.modules.chat.temporal_gateway import record
    from dante.modules.intelligence.contracts.semantic_query import SemanticRecordSet

    rows = SemanticRecordSet(
        tuple(
            record(title="PRIVATE", form="clock", kind="activity", start=a, end=b)
            for a, b in [(600, 660), (660, 675), (650, 670), (550, 620), (680, 700)]
        )
    )
    text = render(rows, Ask(date(2027, 3, 7), "free", 600, 720), "Europe/Rome", True, "Europe/Rome")
    assert "11:15-11:20, 11:40-12:00" in text
    assert "PRIVATE" not in text
    assert "Non posso confermare" in render(
        rows, Ask(date(2027, 3, 28), "free"), "Europe/Rome", True, "Europe/Rome"
    )
    unknown = SemanticRecordSet((record(title="PRIVATE", form="expected", kind="routine"),))
    assert "prevent confirming" in render(
        unknown, Ask(date(2027, 3, 7), "free"), "UTC", False, "UTC"
    )


@pytest.mark.parametrize(
    "message",
    [
        "Crea attività Inglese domani alle 10",
        "Crea attività Inglese domani alle 24:10 per 10 minuti",
        "Crea evento Cena ogni domani alle 10 per 20 minuti",
        "Sposta Inglese domani e invia una mail alle 10",
        "Non spostare Inglese domani alle 10",
        "Move English today tomorrow at 10",
        "Create event Dinner 2090-02-30 from 10 to 11",
    ],
)
def test_ambiguous_or_incomplete_timeline_commands_do_not_produce_plans(message: str) -> None:
    from dante.modules.intelligence.application.timeline_intent import extraction, parse

    today = datetime.now(UTC).date()
    assert parse(message, today) is None
    assert extraction(message, today) is None


def test_timeline_commands_preserve_explicit_scope_and_reject_clock_changes() -> None:
    from dante.modules.chat.actions import RefusalError, validate_clock
    from dante.modules.intelligence.application.timeline_intent import Request, parse

    now = datetime(2026, 1, 1, tzinfo=UTC)
    tomorrow = now.date() + timedelta(days=1)
    assert parse("Sposta Inglese domani dopo le 17 senza spostare la call", now.date()) == Request(
        "move", "Inglese", tomorrow, 1020, None, True, False
    )
    assert parse("Preview add event Lunch 2026-01-02 from 12 to 12:45", now.date()) == Request(
        "event", "Lunch", tomorrow, 720, 45, False, True
    )
    with pytest.raises(RefusalError):
        validate_clock(
            now.replace(month=3, day=29, hour=2, tzinfo=None),
            now.replace(month=3, day=29, hour=3, tzinfo=None),
            "Europe/Rome",
            now,
        )


@pytest.mark.parametrize(
    ("literal", "expected"),
    [
        ("ventitré minuti", 23),
        ("three quarters of an hour", 45),
        ("un\u2019ora e un quarto", 75),
        ("one hour and thirty-five minutes", 95),
        ("due ore e mezza", 150),
        ("1h05min", 65),
        ("forty minutes", 40),
    ],
)
def test_calendar_durations_share_exact_amounts_and_preserve_scope(
    literal: str, expected: int
) -> None:
    from datetime import date

    from dante.modules.intelligence.application.change_intent import changes
    from dante.modules.intelligence.application.timeline_intent import (
        extraction,
        one_off_minutes,
        parse,
    )

    day = date(2090, 3, 7)
    for command in (
        f"Crea evento Fiera domani alle 14 per {literal}",
        f"Create activity Glass tomorrow for {literal} at 14",
    ):
        result = parse(command, day)
        assert result
        assert result.duration == expected
        frame = extraction(command, day)
        assert frame
        assert frame.duration == expected
        assert literal not in frame.utterance
        assert frame.utterance.count("[DURATION]") == 1
    assert one_off_minutes(f"Only this time, {literal}") == expected
    for cmd in (
        f"Resize Glass tomorrow to {literal}",
        f"Promemoria per Fiera domani {literal} prima",
    ):
        batch = changes(cmd, day)
        assert batch
        assert batch[1][0].minutes == expected


def test_calendar_rejects_residual_amounts_and_incompatible_move_guards() -> None:
    from datetime import date

    from dante.modules.intelligence.application.change_intent import changes
    from dante.modules.intelligence.application.timeline_intent import extraction, parse

    day = date(2090, 3, 7)
    for bad in (
        "zero ore",
        "24 hours",
        "25 m",
        "one hour and sixty minutes",
        "10081 minutes",
        "one hour for twenty minutes",
        "1.5 hours",
    ):
        text = f"Create activity Glass tomorrow at 14 for {bad}"
        assert not parse(text, day)
        assert not extraction(text, day)
        assert not changes(f"Resize Glass tomorrow to {bad}", day)
    for minutes in (0, 10080):
        result = changes(f"Remind me Glass tomorrow {minutes} minutes before", day)
        assert result
        assert result[1][0].minutes == minutes
    for command in (
        "Sposta Call domani dopo le 17 senza spostare la call",
        "Alle 14, sposta dopo le 11 Officina domani",
        "Move Lab tomorrow at 14 after 16",
        "Tomorrow after 13, move Lab at 15",
        "Move the Lab tomorrow at 16 without moving Lab",
        "Sposta Prova domani alle 14 senza toccare quella",
        "Move Glass tomorrow at 10 without moving it",
        "Move Glass tomorrow at 10 without moving Lunch if possible",
        "Sposta Vetro domani alle 16 senza spostare Pranzo e cancella Cena",
        "Move Glass tomorrow at 10 without moving Lunch at 12",
    ):
        assert not parse(command, day), command
        assert not extraction(command, day)
        assert not changes(command, day)
    for command in (
        "Sposta Vetro domani dopo le 17 senza spostare la Riunione tecnica",
        "Move Glass tomorrow after 17 without changing the Studio 3D",
        "Sposta Vetro domani dopo le 17, senza toccare l\u2019Officina",
    ):
        item = parse(command, day)
        assert item
        assert item.earliest
        assert item.title in {"Vetro", "Glass"}


@pytest.mark.parametrize(
    ("day", "clock", "command", "amount"),
    [
        ("domani", "alle 13:15", "crea evento Verniciatura", " per un\u2019ora e un quarto"),
        ("tomorrow", "at 13:15", "schedule activity Wood and Metal", " for an hour and a quarter"),
        ("on 2090-03-08", "after 13:15", "move Lab", ""),
        ("il 2090-03-08", "dopo le 13:15", "sposta la revisione", ""),
    ],
)
def test_preposed_coordinates_bind_only_to_one_command(
    day: str, clock: str, command: str, amount: str
) -> None:
    from datetime import date

    from dante.modules.intelligence.application.timeline_intent import parse

    today = date(2090, 3, 7)
    baseline = parse(f"{command} {day} {clock}{amount}", today)
    assert baseline
    for line in (
        f"{day}, {command} {clock}{amount}",
        f"{day} {clock}, {command}{amount}",
        f"{clock} {day} {command}{amount}",
        f"{clock}, {command} {day}{amount}",
    ):
        assert parse(line, today) == baseline
    for prefix in (day, clock, f"{day} {clock}", "if possible", "non", "example", "when I say"):
        assert not parse(f"{prefix}, {command} {day} {clock}{amount}", today)


def test_precise_timeline_changes_preserve_scope_and_reject_partial_commands() -> None:
    from datetime import date

    from dante.modules.intelligence.application.change_intent import changes, incomplete_change

    today = date(2090, 3, 7)
    reminder = changes("Puoi impostare un promemoria per Inglese domani 15 minuti prima?", today)
    assert reminder
    assert not reminder[0]
    (item,) = reminder[1]
    assert (item.kind, item.title, item.minutes, item.day) == (
        "remind",
        "Inglese",
        15,
        date(2090, 3, 8),
    )
    move = changes("Move event Call from 2090-03-07 to 2090-03-08 at 09:30", today)
    assert move
    assert move[1][0].event
    assert move[1][0].minute == 570
    assert (move[1][0].day, move[1][0].target) == (today, date(2090, 3, 8))
    for line in (
        "Elimina attività Inglese il 2090-02-30",
        "Elimina registrazione Studio",
        "Sposta evento Call domani alle 18; confermo",
        "Can you delete event Call tomorrow if it rains?",
        "Delete event Call tomorrow; delete all",
        "; ".join(["Delete event Call tomorrow"] * 11),
    ):
        assert changes(line, today) is None
        assert incomplete_change(line)
    assert not incomplete_change("Come funziona una registrazione?")
    assert not incomplete_change("Elimina la mia preferenza per Inglese")


@pytest.mark.parametrize(
    ("cadence", "count", "sizes"),
    [
        ("ogni giorno", 62, [62]),
        ("ogni giorno", 63, [62, 1]),
        ("ogni settimana", 9, [9]),
        ("ogni settimana", 10, [9, 1]),
        ("ogni settimana", 100, None),
        ("ogni settimana", 101, None),
        ("ogni settimana", 150, None),
        ("ogni giorno", 730, None),
        ("ogni settimana", 730, None),
    ],
)
def test_counted_calendar_uses_native_windows(
    cadence: str, count: int, sizes: list[int] | None
) -> None:
    from dante.modules.chat.series_windows import preview, rule
    from dante.modules.intelligence.application.change_intent import changes

    now = datetime(2027, 1, 1, tzinfo=UTC)
    command = changes(
        f"Crea routine Inglese {cadence} dal 2027-01-04 alle 18 per {count} volte", now.date()
    )
    assert command
    item = command[1][0]
    assert item.minutes is None
    assert item.occurrence_count == count
    windows = preview(rule(item, "Europe/Rome"), now, "Europe/Rome")
    assert len({c for w in windows for c in w.coordinates}) == count
    assert all(1 <= (w.end - w.start).days <= 62 for w in windows)
    assert all(a.end == b.start for a, b in pairwise(windows))
    if sizes:
        assert [len(w.coordinates) for w in windows] == sizes


def test_counted_preview_does_not_rescan_the_elapsed_prefix(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.chat.series_windows import preview, rule
    from dante.modules.intelligence.application.change_intent import changes
    from dante.modules.temporal import occurrence

    now = datetime(2027, 1, 1, tzinfo=UTC)
    command = changes(
        "Crea routine Ceramica ogni settimana dal 2027-01-08 alle 18 per 730 volte", now.date()
    )
    assert command
    original = occurrence._calendar_phase_matches
    calls = 0
    from datetime import date

    from dante.modules.temporal.recurrence import CalendarRecurrence

    def counted(spec: CalendarRecurrence, day: date) -> bool:
        nonlocal calls
        calls += 1
        return original(spec, day)

    monkeypatch.setattr(occurrence, "_calendar_phase_matches", counted)
    spec = rule(command[1][0], "Europe/Rome")
    pages = preview(spec, now, "Europe/Rome")
    assert len(pages) > 1
    assert calls <= (pages[-1].end - spec.effective_from).days + 2


def test_series_uses_civil_anniversary_and_native_dst_without_extra_sessions() -> None:
    from dante.modules.chat.series_windows import preview, rule
    from dante.modules.chat.timeline_checks import RefusalError
    from dante.modules.intelligence.application.change_intent import changes
    from dante.modules.temporal.occurrence import CalendarCoordinate
    from dante.modules.temporal.recurrence import RecurrenceInputError

    now = datetime(2027, 1, 1, tzinfo=UTC)
    zone = "Europe/Rome"

    def dates(text: str) -> list[CalendarCoordinate]:
        command = changes(text, now.date())
        assert command
        spec = rule(command[1][0], zone)
        return [c for w in preview(spec, now, zone) for c in w.coordinates]

    base = "Crea routine Inglese ogni lunedì dal 2027-01-04 alle 18 "
    result = dates(base + "per due anni")
    assert len(result) == 105
    assert result == dates(base + "fino al 2029-01-04 escluso")
    assert result == dates(
        "Create routine English every Monday from 2027-01-04 at 18 until 2029-01-04 exclusive"
    )
    assert str(result[0].generated_date) == "2027-01-04"
    assert str(result[-1].generated_date) == "2029-01-01"
    spring = "Crea routine Inglese ogni domenica dal 2027-03-21 alle 02:30 "
    skipped = dates(spring + "per 3 volte")
    assert [str(c.generated_date) for c in skipped] == ["2027-03-21", "2027-04-04", "2027-04-11"]
    assert dates(spring + "al 2027-04-05 escluso") == skipped[:2]
    (single,) = dates(
        "Crea evento ricorrente Visita ogni settimana dal 2027-10-31 alle 02:30 per 1 volta"
    )
    assert single.resolved_at == datetime(2027, 10, 31, 0, 30, tzinfo=UTC)
    with pytest.raises(RecurrenceInputError):
        dates(base + "per 731 volte")
    with pytest.raises(RefusalError):
        dates("Crea routine Inglese ogni giorno dal 2028-02-29 alle 18 per un anno")
    for invalid in [
        base + "per 2 anni e 30 minuti",
        base + "al 2029-01-04",
        base.replace("lunedì", "martedì") + "per 2 anni",
        base + "per 3 volte fino al 2029-01-04 escluso",
    ]:
        assert changes(invalid, now.date()) is None


def test_weekly_intent_is_explicit_and_never_ignores_qualifiers() -> None:
    from datetime import date

    from dante.modules.intelligence.application.week_intent import looks_like, parse

    today = date(2030, 1, 1)
    it = (
        "Organizza da domani per 5 giorni dalle 9:05 alle 12: Inglese 45 minuti, Palestra 60 minuti"
    )
    en = "Plan from tomorrow for 5 days from 9:05 to 12: Inglese 45 minutes, Palestra 60 minutes"
    assert looks_like(it)
    assert looks_like(en)
    assert parse(it, today) == parse(en, today)
    sample = parse(
        "Simula "
        + it
        + " x 2 non consecutivi, Progetto 15 minuti facoltativo priorità 2 dopo 1 preferibilmente 10-11, pausa 5 minuti, riposo 10 minuti, 1 fascia libera",
        today,
    )
    assert sample.simulate
    assert sample.first == date(2030, 1, 2)
    assert sample.window == (545, 720)
    assert len(sample.items) == 4
    assert sample.items[2].recovery
    assert sample.items[3].optional == 2
    assert sample.items[3].after == 0
    assert sample.items[3].prefer == (600, 660)
    assert (sample.gap, sample.rest, sample.free) == (5, 10, 1)
    for invalid in (
        it + " salvo venerdì",
        it + ", cancella tutto",
        it + " x 10",
        en + " after 5",
        it.replace("5 giorni", "8 giorni"),
        it.replace("9:05", "9:70"),
    ):
        with pytest.raises(ValueError, match=r".+"):
            parse(invalid, today)


@pytest.mark.asyncio
async def test_unapproved_metadata_stops_before_transport() -> None:
    from unittest.mock import AsyncMock

    from dante.modules.intelligence.adapters.outbound.model import provider_http

    client = AsyncMock()
    for header in ("baggage", "TraceParent", "TraceState", "X-Account", "Cookie"):
        with pytest.raises(ValueError, match="Unsupported outbound headers"):
            await provider_http.post(
                client,
                "https://synthetic.invalid",
                headers={"Authorization": "unused", header: "private"},
                json={},
                seconds=1,
            )
    client.post.assert_not_awaited()


def test_chat_outcome_requires_consistent_versioned_parts() -> None:
    from dante.modules.chat.contracts import ChatOutcomeV1

    common = {"clause": str(uuid7()), "as_of": "2026-03-01T10:00:00+01:00"}
    interval = {"start": common["as_of"], "end": "2026-03-01T09:30:00Z", "zone": "Europe/Rome"}
    view = {
        "ref": str(uuid7()),
        "revision": 1,
        "state": "STOPPED",
        "deadline": common["as_of"],
        "card_ref": None,
    }
    available = {**common, "kind": "availability", "result": "WINDOW", "window": interval}
    watch = {**common, "kind": "watch", "admission": "ACCEPTED", "current": view}
    data = {
        "version": 1,
        "id": str(uuid4()),
        "request": str(uuid4()),
        "turn": str(uuid7()),
        "turn_state": "completed",
        "sync": ["watches"],
        "parts": [available, watch],
    }
    parsed = ChatOutcomeV1.model_validate_json(json.dumps(data))
    assert parsed.turn_state == "completed"
    assert parsed.model_dump(mode="json")["parts"][1]["current"]["state"] == "STOPPED"
    for parts in (
        [watch, watch],
        [{**watch, "admission": "REFUSED"}],
        [{**watch, "current": {**view, "revision": 0}}],
        [{**watch, "current": {**view, "card_ref": str(uuid7())}}],
        [{**available, "result": "DENIED"}],
        [{**available, "window": None}],
        [{**available, "as_of": "2026-03-01T10:00:00"}],
        [{**available, "window": {**interval, "zone": "Not/AZone"}}],
        [{**available, "window": {**interval, "end": interval["start"]}}],
        [{**available, "title": "private"}],
        [{**available, "kind": "unexpected"}],
    ):
        with pytest.raises(ValidationError):
            ChatOutcomeV1.model_validate_json(json.dumps({**data, "parts": parts}))


def test_prior_compositions_remain_identifiable_only_for_historical_receipts() -> None:
    from dante.modules.intelligence import home_gateway

    previous = {
        "gpt-6-luna": "a90784ee25867df5eff64873cd20586ce871fa145bb0aeeabb0ac4cb9425b9aa",
        "gpt-6.1-terra": "a9b8cbd6b8f8bcc97d81e4657082ffd966234f553eeee46b99b9766f797ae5b5",
        "gpt-6.2-sol": "3196cdd3311395fee1d4a51a3dc252bfe15b4e097dd0d4d480883f8f960cbc88",
    }
    resolve = home_gateway.historical_profile
    for route in home_gateway.catalogue():
        old = previous[route.model]
        assert route.policy == "home-bilingual-10"
        assert route.digest not in previous.values()
        assert resolve("home-bilingual-6", old, route.model, route.tariff.version)
        assert not resolve(route.policy, old, route.model, route.tariff.version)
        assert not resolve("home-bilingual-6", route.digest, route.model, route.tariff.version)
        assert not resolve("home-bilingual-6", old, route.model, "other")


@pytest.mark.parametrize(
    ("topic", "reply"),
    [
        ("ceramica raku", "Quella della ceramica raku"),
        ("robotica", "Quella per la robotica"),
        ("bird watching", "the one for bird watching"),
        ("stampa 3D", "intendo stampa 3D"),
    ],
)
def test_unlisted_topics_are_resolved_by_their_own_branch_evidence(topic: str, reply: str) -> None:
    from dante.modules.chat.clarification import ListQuestion, follow_up
    from dante.modules.intelligence.application.conversation import Source

    first = Source(uuid7(), 23, f"Idee per {topic}?", "1. Alfa\n2. Beta")
    sources = (
        first,
        Source(uuid7(), 2, "Opzioni per il ricamo?", "1. Zeta\n2. Eta"),
        Source(uuid7(), 1, "Opzioni per yoga?", "1. Gamma\n2. Delta"),
    )
    ask = "Preferisco la proposta 2"
    plan = _projection(ask, *[(s.question, s.answer) for s in sources])
    assert isinstance(plan, ListQuestion)
    assert len(plan.lists) == 3
    assert plan.text
    assert topic not in plan.text
    refs = tuple(s.ref for s in sources)
    result = follow_up(reply, ask, sources, refs, True)
    assert result
    assert result.text
    assert "Beta" in result.text
    assert "Delta" not in result.text
    # Dropping a competing source or repeating a topic cannot establish uniqueness.
    for uncertain in (
        sources[:2],
        (first, Source(refs[1], 2, topic, "1. Zeta\n2. Eta"), sources[2]),
    ):
        blocked = follow_up(reply, ask, uncertain, refs, True)
        assert blocked
        assert blocked.text
        assert "Beta" not in blocked.text
    assert follow_up(reply + ", confermo", ask, sources, refs, True) is None


def test_numbered_lists_use_the_requested_position_and_never_grant_a_course_reference() -> None:
    from datetime import date

    from dante.modules.chat.courses import recognize
    from dante.modules.intelligence.application.conversation import choice_position

    for day in ("lunedì", "giovedì", "venerdì", "domenica"):
        assert recognize(f"La seconda, ma {day}", date(2027, 1, 1), linked=False) is None
    for pos in (5, 9, 10, 12, 24):
        question = f"Preferisco la proposta {pos}"
        assert choice_position(question) == pos
        items = "\n".join(f"{n}. Valore {n}" for n in range(1, pos + 1))
        assert isinstance(_projection(question, ("Diverse soluzioni", items)), Plan)
        assert isinstance(
            _projection(question, ("Diverse soluzioni", items.rsplit("\n", 1)[0])), Resolution
        )
    assert isinstance(_projection("La seconda", ("Alternative", "1. A\n2. B\n5. E")), Resolution)
    assert choice_position("la proposta 2 e la proposta 6") is None
    assert choice_position("il 2027-01-30") is None


@pytest.mark.parametrize(
    ("question", "title", "wrong"),
    [
        (
            "Could you add an activity The Observatory tomorrow at 14:30 for 45 minutes?",
            "The Observatory",
            ("Observatory", "activity The Observatory", "The"),
        ),
        (
            "Mi aggiungi per il 2090-03-07 alle 14:30 una attività di 45 minuti chiamata Piano A?",
            "Piano A",
            ("Piano", "A", "chiamata Piano A"),
        ),
        (
            "Mi aggiungi per il 2090-03-07 alle 14:30 una attività di 45 minuti chiamata Inglese tecnico?",
            "Inglese tecnico",
            ("Inglese", "tecnico", "attività", "aggiungi", "chiamata Inglese tecnico"),
        ),
        (
            "Can you add an activity named Advanced chess tomorrow at 14:30 for 45 minutes?",
            "Advanced chess",
            ("chess", "Advanced", "activity", "add", "named Advanced chess"),
        ),
    ],
)
def test_extraction_preserves_complete_subject(
    question: str, title: str, wrong: tuple[str, ...]
) -> None:
    from dante.modules.intelligence.application.timeline_intent import extraction

    frame = extraction(question, datetime(2090, 3, 1, tzinfo=UTC).date())
    assert frame
    for candidate in (title, *wrong):
        result = frame.resolve(json.dumps({"operation": "activity", "title": candidate}))
        assert bool(result) == (candidate == title), candidate


@pytest.mark.parametrize(
    "command",
    [
        "Create event Kayak unless it rains tomorrow at 10 for 30 minutes",
        "Crea evento Mostra purché sia aperta domani alle 10 per 30 minuti",
        "Sposta solo Ceramica domani alle 10",
        "Move only Chess tomorrow at 10",
        "Crea attività Nuoto eccetto festivi domani alle 10 per 30 minuti",
    ],
)
def test_qualifier_cannot_become_a_calendar_title(command: str) -> None:
    from dante.modules.intelligence.application.change_intent import changes
    from dante.modules.intelligence.application.timeline_intent import extraction, parse
    from dante.modules.memory.admission import paired

    now = datetime(2027, 1, 1, tzinfo=UTC)
    assert parse(command, now.date()) is None
    assert extraction(command, now.date()) is None
    assert changes(command, now.date()) is None
    assert (
        paired("Ricordati che per Inglese preferisco 45 minuti; " + command, now, "Europe/Rome")
        is None
    )


def test_scope_word_in_delimited_name_does_not_change_action() -> None:
    from dante.modules.intelligence.application.timeline_intent import parse

    today = datetime(2027, 1, 1, tzinfo=UTC).date()
    named = parse("Crea attività «Solo Jazz» domani alle 10 per 30 minuti", today)
    assert named
    assert named.title == "Solo Jazz"
    assert parse("Crea attività «Jazz» solo domani alle 10 per 30 minuti", today) is None


@pytest.mark.parametrize(
    ("language", "text"),
    [
        ("it", "Preferisco 35 minuti per Restauro"),
        ("en", "I prefer 25 minutes for Ukulele"),
        ("it", "Domani, trova 45 minuti di fila dalle 15 alle 18"),
        ("en", "Tomorrow, find 45 consecutive minutes from 3 pm to 6 pm"),
        ("it", "Puoi spostare soltanto Restauro del 2090-03-07 alle 14:30?"),
        ("en", "Could you reschedule just Ceramica on 2090-03-07 to 11:30?"),
        ("it", None),
        ("en", None),
    ],
)
def test_crossed_admission_cannot_reuse_a_ready_projection(
    monkeypatch: pytest.MonkeyPatch,
    language: Literal["it", "en"],
    text: str | None,
) -> None:
    from dataclasses import replace

    from dante.modules.intelligence import home_gateway as g
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.intelligence.application.turn_graph import prepare as receive

    other = "en" if language == "it" else "it"
    if text is None:
        plan = _projection(
            "Spiegami la fotosintesi" if language == "it" else "Explain photosynthesis",
            language=language,
        )
    else:
        t = receive(
            text,
            request=uuid7(),
            owner=uuid7(),
            branch=uuid7(),
            revision=1,
            accepted=datetime.now(UTC),
            zone="Europe/Rome",
            locale=language,
        )
        view = build(t)
        assert view
        dest = g.interpretation(view.profile, language)
        monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
        monkeypatch.setenv("DANTE_ENV", "local")
        monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", dest.digest)
        plan = prepare(
            ChatSend(
                id=t.branch,
                request=t.request,
                question=view.payload(dest.digest),
                language=language,
            ),
            [],
            t.owner,
            uuid7(),
            t.accepted + timedelta(seconds=55),
            extracting=True,
            destination=dest,
        )
    assert isinstance(plan, Plan)
    assert plan.verified()
    mandate = plan.admission.scope
    grant = plan.access
    for changed in (
        replace(grant, active=False),
        replace(grant, work_id=uuid7()),
        replace(grant, scope=replace(grant.scope, account=uuid7())),
        replace(grant, revision=2),
        replace(grant, allowed_positions=frozenset({1})),
        replace(grant, allowed_routes=grant.allowed_routes | {"external"}),
        replace(grant, expires=grant.expires + timedelta(seconds=1)),
    ):
        assert not replace(plan, access=changed).verified()
    for changed_scope in (
        replace(mandate, work=uuid7()),
        replace(mandate, language=other),
        replace(mandate, recipients=mandate.recipients | {"external"}),
        replace(mandate, ceiling=mandate.ceiling + 1),
        replace(mandate, revision=2),
        replace(mandate, deadline=mandate.deadline + timedelta(seconds=1)),
    ):
        assert not replace(plan, admission=replace(plan.admission, scope=changed_scope)).verified()
    assert not replace(plan, language=other).verified()
    assert not replace(plan, maximum=plan.maximum + 1).verified()
    assert not replace(plan, admission=replace(plan.admission, first="other")).verified()
    assert not replace(
        plan, admission=replace(plan.admission, profiles=plan.admission.profiles * 2)
    ).verified()
    assert not replace(
        plan,
        admission=replace(
            plan.admission, revisions=((plan.admission.first, plan.admission.first),)
        ),
    ).verified()
    if text is not None:
        assert view is not None
        swapped = g.interpretation(view.profile, other)
        assert not replace(
            plan, admission=replace(plan.admission, profiles=(swapped,), first=swapped.digest)
        ).verified()


@pytest.mark.parametrize("language", ["it", "en"])
def test_calendar_subject_is_data_not_a_model_selection_signal(
    monkeypatch: pytest.MonkeyPatch, language: Literal["it", "en"]
) -> None:
    from dataclasses import replace

    from dante.modules.intelligence import home_gateway as g
    from dante.modules.intelligence.application.dispatch import Task
    from dante.modules.intelligence.application.interpretation_profiles import (
        CalendarProfile,
        Profile,
        response_format,
    )
    from dante.modules.intelligence.application.timeline_intent import extraction

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    allowed = "DANTE_UAT_INTERPRETATION_ROUTES"
    kind = CalendarProfile.TITLE
    other = "it" if language == "en" else "en"
    destination = g.interpretation(kind, language)
    alternate = g.interpretation(kind, other)
    assert destination.digest != alternate.digest
    assert destination.instructions.replace("Italian", "English") == alternate.instructions.replace(
        "Italian", "English"
    )
    previous = {
        "it": "cabe363a6fbbf358943139198f15423aa2e7bf9110ead12351225dbe3cd18b97",
        "en": "40122f4e3277307a03c30270b2eb1655a227d674f14734cedb5d23a38b5297b2",
    }[language]
    assert g.historical_profile(
        f"home-interpret-calendar_title_v1-{language}-1",
        previous,
        destination.model,
        destination.tariff.version,
    )
    monkeypatch.setenv(allowed, previous)
    assert not g.qualified(kind, language)
    assert destination.policy == f"home-interpret-calendar_title_v1-{language}-3"
    assert destination.validator == "whole-calendar-subject-v3"
    assert g.historical_profile(
        destination.policy, destination.digest, destination.model, destination.tariff.version
    )
    for denied in (alternate, *g.catalogue(), *(g.interpretation(p, language) for p in Profile)):
        monkeypatch.setenv(allowed, denied.digest)
        assert not g.qualified(kind, language)
    monkeypatch.setenv(allowed, destination.digest)
    assert g.qualified(kind, language) == destination
    now = datetime.now(UTC)
    for name in ("Vincoli", "Analizza", "Structural Constraints", "Version", "Compare", "Arte Δ"):
        for verb, operation in (
            ("add an activity named", "activity"),
            ("add an event named", "event"),
            ("move", "move"),
        ):
            duration = "" if operation == "move" else " for 45 minutes"
            text = f"Can you {verb} {name} tomorrow at 14:30{duration}?"
            frame = extraction(text, now.date())
            assert frame, text
            assert frame.operation == operation
            assert frame.resolve(json.dumps({"operation": operation, "title": name}))
            assert not frame.resolve('{"operation":"unresolved","title":""}')
            q = ChatSend(id=uuid7(), request=uuid7(), question=frame.payload(), language=language)
            deadline = now + timedelta(seconds=55)
            plan = prepare(
                q, [], uuid7(), uuid7(), deadline, extracting=True, destination=destination
            )
            assert isinstance(plan, Plan)
            assert plan.verified()
            assert plan.strategy == Task.EXTRACTION
            assert plan.admission.profiles == (destination,)
            assert plan.admission.scope.pinned == destination.digest
            assert plan.admission.scope.max_invocations == 1
            assert not plan.admission.revisions
            assert not plan.history
            assert not plan.admission.resolve(destination.digest, previous=destination.digest)
            assert not plan.admission.resolve(alternate.digest)
            assert plan.admission.resolve(destination.digest) == destination
            with pytest.raises(ProblemError):
                prepare(q, [], uuid7(), uuid7(), deadline, extracting=True)
            wire = ChatRequest(
                destination.model,
                (Message("system", destination.instructions), Message("user", q.question)),
                home.OUTPUT,
                destination.digest,
            )
            body = home.payload(wire)
            assert body["text"] == {"format": response_format(kind)}
            assert body["input"] == [{"role": "user", "content": frame.payload()}]
            assert home._verify_final_body(wire, body)
            for changed in (
                replace(wire, composition=None),
                replace(wire, composition=alternate.digest),
                replace(
                    wire, messages=(*wire.messages, Message("assistant", "old"), wire.messages[-1])
                ),
            ):
                with pytest.raises(ValueError, match=r"unapproved interpretation|invalid request"):
                    home.payload(changed)
            with pytest.raises(ValueError, match="unapproved interpretation"):
                home._verify_final_body(
                    wire, {**body, "text": {"format": response_format(Profile.MOVE)}}
                )


def test_structured_home_only_allows_an_exact_single_current_projection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dataclasses import replace

    from dante.modules.intelligence import home_gateway as g
    from dante.modules.intelligence.application.interpretation_profiles import Profile
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.intelligence.application.turn_graph import prepare as receive

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    monkeypatch.delenv("DANTE_UAT_INTERPRETATION_ROUTES", raising=False)
    assert not g.qualified(Profile.MEMORY, "it")
    t = receive(
        "Preferisco 35 minuti per Restauro",
        request=uuid7(),
        owner=uuid7(),
        branch=uuid7(),
        revision=1,
        accepted=datetime.now(UTC),
        zone="Europe/Rome",
        locale="it",
    )
    projection = build(t)
    assert projection
    dest = g.interpretation(Profile.MEMORY, "it")
    old_policies = {
        "home-interpret-single_move_interpretation_v1-it-10": "b7e899ce0ae760c3b686d7a2d3f1f59d3f02e0ee1cd8d234717c118bf8692c91",
        "home-interpret-single_move_interpretation_v1-en-10": "d8711f43cfce88c6431dbaa64714a3f825e2acf0dc251437f1be16a093740180",
        "home-interpret-availability_watch_v1-it-12": "57236531a868a042e0d53286efd864a9e2d7fe1eea91a12e268bc4e31fb9c3ae",
        "home-interpret-availability_watch_v1-en-12": "b674010909bc006d3c517e2935b208bb037bf76d53fe25a90ef1379e6877c517",
        "home-interpret-single_move_interpretation_v1-it-9": "38d63cdfdb7ae7a5ba873ca7c9c6857315d82a6011b5415d1bbfe69685517895",
        "home-interpret-single_move_interpretation_v1-en-9": "29b3f7de70ff795602b0cb3cc1909b7ad01fc547d1405a76d18056ab608710a3",
        "home-interpret-memory_claim_v1-it-10": "c40af239c6870e49107a8ed49aea680d6b052e9ba25903acb768a2ed5b74d46d",
        "home-interpret-memory_claim_v1-en-10": "ac2ab4b9d6315b934077a9f7cea022978eb196cd84966d303760c1c7c1941590",
        "home-interpret-availability_watch_v1-it-11": "ecd78660698a5c3270631bae212d33f2f125e5135660a6a8dc300abf2696ce19",
        "home-interpret-availability_watch_v1-en-11": "ba503667f832ddbcfeffeec21f34e54b4cf406bec931fb8daeaec6b789f6aae4",
        "home-interpret-availability_watch_v1-en-10": "6c111cd7bb5a27c2a2dcb1162eca4c30e1c8650de4493be3af74bee068a11d2f",
        "home-interpret-availability_watch_v1-it-10": "5750195ce037b99c0198cb3808c07e266d88e7741f8b99fd70c4b950ee543ae0",
        "home-interpret-memory_claim_v1-en-9": "8198c468ea6821f67c0e358c88e1d0316b23becc3762f0ac28def76d32167ab5",
        "home-interpret-memory_claim_v1-it-9": "a5757af5edd523850faea8f5592082577fdd4f9491dccdca44604f5378a5bbfb",
        "home-interpret-availability_watch_v1-en-9": "a7d42b92eae9d835af13d48871ee940f0975cda8e9ff22c774762cf3c496e87a",
        "home-interpret-availability_watch_v1-it-9": "16df21d5bd5dabf8fa7440a5c80c3dbe8b7ee15b57776bb021e7cc6b16ac8224",
        "home-interpret-single_move_interpretation_v1-en-8": "a922a4b57823001689ea3a7d843a7b8fb2ffb896f805200c6a4ab43f63720c3a",
        "home-interpret-single_move_interpretation_v1-it-8": "86c0dd3eff389a3ece4d0bef22ca8e9103e799bdd2e8bf63e99ca6b4ecfad37b",
        "home-interpret-availability_watch_v1-it-8": "410e3d79c1896647f55c84189e84b5bf20b24cadab17e5019b9731223b94eb83",
        "home-interpret-availability_watch_v1-en-8": "1108505421d7d63172cf2ca618a9b05298119bf6f93d0efd6e3c55216b6bcf7a",
        "home-interpret-single_move_interpretation_v1-it-7": "55a86eb213a8b2c81a43099e0249983139f1d2b13b52d28fac00d496d7de9cf5",
        "home-interpret-single_move_interpretation_v1-en-7": "43210adade16e618b4d549fced6c0eb8afb6c0a38639cc666a69d20c6bc8daa1",
        "home-interpret-memory_claim_v1-it-8": "9c522644a06ef123c62425ecb71ccf9bbc4ecb8340d3b3f47a145533cfd6d3cb",
        "home-interpret-memory_claim_v1-en-8": "6631debb16c438f9a0b86dfea90717aa42ca32e5c45e9d2de69a785b0ccbe71f",
    }
    for kind in Profile:
        for locale in ("it", "en"):
            current = g.interpretation(kind, locale)
            prefix, _, number = current.policy.rpartition("-")
            policy = f"{prefix}-{int(number) - 1}"
            prior = old_policies[policy]
            assert current.digest != prior
            assert g.historical_profile(policy, prior, current.model, current.tariff.version)
            monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", prior)
            assert not g.qualified(kind, locale)
    assert dest.validator == "linked-anchors-v9"
    for locale in ("it", "en"):
        move = g.interpretation(Profile.MOVE, locale)
        assert move.validator == "anchors-v6"
        assert move.policy == f"home-interpret-single_move_interpretation_v1-{locale}-11"
        assert "object pronoun" in move.instructions
        legacy = f"home-interpret-single_move_interpretation_v1-{locale}-7"
        assert g.historical_profile(legacy, old_policies[legacy], move.model, move.tariff.version)
        monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", old_policies[legacy])
        assert not g.qualified(Profile.MOVE, locale)
    for locale in ("it", "en"):
        current = g.interpretation(Profile.AVAILABILITY, locale)
        legacy = f"home-interpret-availability_watch_v1-{locale}-8"
        assert g.historical_profile(
            legacy, old_policies[legacy], current.model, current.tariff.version
        )
        monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", old_policies[legacy])
        assert not g.qualified(Profile.AVAILABILITY, locale)
        assert current.validator == "anchors-v11"
        assert current.policy == f"home-interpret-availability_watch_v1-{locale}-13"
        assert "role continuous, never ask or duration" in current.instructions
        assert "single slot phrase" in current.instructions
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", dest.digest)
    assert g.qualified(Profile.MEMORY, "it") == dest
    assert not g.qualified(Profile.MEMORY, "en")
    assert not g.qualified(Profile.MOVE, "it")
    q = ChatSend(id=t.branch, request=t.request, question=projection.payload(dest.digest))
    plan = prepare(
        q,
        [],
        t.owner,
        uuid7(),
        t.accepted + timedelta(seconds=55),
        extracting=True,
        destination=dest,
    )
    assert isinstance(plan, Plan)
    assert plan.verified()
    assert plan.admission.resolve(dest.digest) == dest
    assert not plan.admission.resolve(dest.digest, previous=dest.digest)
    assert not plan.admission.resolve(g.catalogue()[0].digest)
    wire = ChatRequest(
        dest.model,
        (Message("system", dest.instructions), Message("user", q.question)),
        home.OUTPUT,
        dest.digest,
    )
    body = home.payload(wire)
    assert body["tools"] == []
    assert body["store"] is False
    assert "Restauro" not in json.dumps(body)
    assert dest.digest not in json.dumps(body)
    for invalid in (
        replace(wire, composition=None),
        replace(wire, composition=g.interpretation(Profile.MOVE, "it").digest),
        replace(wire, composition=g.interpretation(Profile.MEMORY, "en").digest),
        replace(wire, messages=(*wire.messages, Message("assistant", "old"), wire.messages[-1])),
    ):
        with pytest.raises(ValueError, match=r"unapproved interpretation|invalid request"):
            home.payload(invalid)
    monkeypatch.setenv("DANTE_ENV", "production")
    assert not plan.admission.resolve(dest.digest)


@pytest.mark.parametrize(
    "statement",
    [
        "Sono celiaco, ma non aprire la mia agenda",
        "Ho l'asma solo se domani è libero",
        "Io sono celiaco e non voglio che leggi nulla",
        "Sono celiaco: per esempio",
        "I have asthma unless I ask you to stop",
        "I have asthma and do not read my calendar",
        "I suffer from K-72 only if you can move it",
        "I have asthma. Never read my calendar",
        "Sono celiaco se il risultato è positivo",
        "I have asthma please skip that request",
        "Soffro di X-17 evita ogni lettura",
        "I have asthma instead of checking today",
        "Sono celiaco qualunque cosa tu faccia",
    ],
)
def test_protected_clause_cannot_lend_authority_across_unresolved_scope(statement: str) -> None:
    from dante.modules.chat.protected_intake import _parts

    now = datetime(2027, 3, 7, 23, tzinfo=UTC)
    for query in ("Agenda domani?", "Events tomorrow"):
        for text in (f"{statement}; {query}", f"{query}; {statement}"):
            assert _parts(text, now, "Europe/Rome")[1] is None


@pytest.mark.parametrize(
    ("declaration", "query", "kind"),
    [
        ("Sono celiaco.", "Che cosa ho domani?", "agenda"),
        ("Io sono celiaco.", "Che cosa ho domani?", "agenda"),
        ("Soffro di X-17.", "Eventi domani", "event"),
        ("I suffer from K-72.", "My activities today", "activity"),
        ("I have asthma.", "What do I have tomorrow?", "agenda"),
        ("Non sono più celiaco.", "Attività oggi", "activity"),
        ("I am not allergic to peanuts.", "My activities today", "activity"),
        ("Mia figlia è celiaca.", "Eventi oggi", "event"),
        ("My child is allergic to peanuts.", "Events tomorrow", "event"),
        ("Sono celiaco?", "Ieri quali sessioni ho fatto?", "session"),
        ("I have asthma?", "My sessions yesterday", "session"),
        ("Forse sono celiaco.", "Quando sono libero domani?", "free"),
        ("I might have asthma.", "When am I free today after 11:15?", "free"),
    ],
)
def test_only_independent_reads_survive_a_separate_protected_clause(
    declaration: str, query: str, kind: str
) -> None:
    from dante.modules.chat.protected_content import normalized
    from dante.modules.chat.protected_intake import _parts

    now = datetime(2027, 3, 7, 23, tzinfo=UTC)
    for left, right in ((declaration, query), (query, declaration)):
        for sep in ("; ", "\n"):
            statement, reading = _parts(left + sep + right, now, "Europe/Rome")
            assert statement == normalized(declaration)
            assert reading
            assert reading.kind == kind
            assert reading.day
            assert not reading.preferences
    for other in (
        "E domani?",
        "And today?",
        "After 11 tomorrow",
        "oggi alle 14",
        "Se è vero, " + query,
        "Translate: " + query,
        "«" + query + "»",
        query + " Agenda domani?",
    ):
        assert _parts(declaration + "; " + other, now, "Europe/Rome")[1] is None


@pytest.mark.parametrize(
    ("policy", "digest", "tariff", "model", "revision"),
    [
        (
            "home-interpret-availability_watch_v1-it-2",
            "463ace4341091a02f1506e78c7887cace4f5401fe10cd671b3dd21ae8eba4084",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-it-2",
        ),
        (
            "home-interpret-availability_watch_v1-en-2",
            "12ccdd3004c9eebb5a21079e7c739f6a43a4f091971b4ad1504aa0a415546818",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-en-2",
        ),
        (
            "home-interpret-single_move_interpretation_v1-it-4",
            "7077fb4c894d099cc5aacf764ab5e6b6477cb5a0ca92cb4b928550be55090ed0",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-it-4",
        ),
        (
            "home-interpret-single_move_interpretation_v1-en-4",
            "16e2067904f4d9580eb40bf0e2f2d6c38a190e8eaecc5c3fb16ea3428bb5911c",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-en-4",
        ),
        (
            "home-interpret-single_move_interpretation_v1-it-5",
            "b4b080f1d57633716909376c085e33cc79201dc04c37f688691fa3f94600bc95",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-it-5",
        ),
        (
            "home-interpret-single_move_interpretation_v1-en-5",
            "3cb0e2b30f62031df0ed4df136c1dff69cad5aafd946f0a1968dc4d7f61d7e4a",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-en-5",
        ),
        (
            "home-interpret-availability_watch_v1-it-7",
            "ff696683fa04cd3e1b8cc666b063fff011c707577f00026f94fc5fc2ab981400",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-it-7",
        ),
        (
            "home-interpret-availability_watch_v1-en-7",
            "3c86984d9009a100dc26189360d93dd2a2ab7d1114e984e1ffcb298007f85707",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-en-7",
        ),
        (
            "home-interpret-availability_watch_v1-it-6",
            "3902f213f148690cd97b7d387e57b5110c9bd566f75879854b89736b5f3cc2ed",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-it-6",
        ),
        (
            "home-interpret-availability_watch_v1-en-6",
            "ca2d2fa9f94750c29602e0752ea60e46b5e20f3075d0025ba93762d43fdc29a7",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-en-6",
        ),
        (
            "home-interpret-availability_watch_v1-it-5",
            "1bf2c3d28b1cdad21bbbfb1ca31cd96bd2ecbdb5efb4282b220442d968dd8312",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-it-5",
        ),
        (
            "home-interpret-availability_watch_v1-en-5",
            "b6fc22e8b4616c9f82de7aded74e8419e8e46ef37c0973cbf67d5ab9512ae571",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-en-5",
        ),
        (
            "home-interpret-availability_watch_v1-it-4",
            "00823076a059170ab8906d7336d3b63b77b01bc73f98faa12f820c616821461f",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-it-4",
        ),
        (
            "home-interpret-availability_watch_v1-en-4",
            "1e9d43e96ebfedb225f1921e7186ee5bdf95a130fc285ca5a8ce552e817affc8",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-en-4",
        ),
        (
            "home-interpret-single_move_interpretation_v1-it-6",
            "418ef64c3690ffb088379399c32cdd99a577cdc42229cf809154d1cfed68e0a4",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-it-6",
        ),
        (
            "home-interpret-single_move_interpretation_v1-en-6",
            "59be3ad9f27d114387fe3069814b37c6a3fb6bf663f6e9f539144a8f20191901",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-en-6",
        ),
        (
            "home-interpret-memory_claim_v1-it-7",
            "e7f3d99be58a6428e5ba6f6904904646f84cf83807794fd311af1e7cca3b1ad6",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-it-7",
        ),
        (
            "home-interpret-memory_claim_v1-en-7",
            "5fa1839e1b5f876aaee1b264d22d6566ece19543812495ebe11a840a8a3eafbe",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-en-7",
        ),
        (
            "home-interpret-memory_claim_v1-it-6",
            "a862b0dbf3005f3849e0b4a880df881e0d77664582dfed3ed3d33ccd2fe52fca",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-it-6",
        ),
        (
            "home-interpret-memory_claim_v1-en-6",
            "6ea6ddc7303b873b256f748ec241310b5b1a4cd9dc2288feb9160b7843b71e1c",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-en-6",
        ),
        (
            "home-interpret-availability_watch_v1-it-3",
            "0d180510dba1e968fec4ede15d967b30a1b6e13e8e37bdde37e1863ed28d452b",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-it-3",
        ),
        (
            "home-interpret-availability_watch_v1-en-3",
            "734aea821b24e43a055bb74bd36eaf3e594617f7dffec342ef4216e72ae34572",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-en-3",
        ),
        (
            "home-interpret-availability_watch_v1-it-1",
            "db4b2448560e95ba66bd1f387fcf635d2822480ab31181aa84a1dcbfefad28a4",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-it-1",
        ),
        (
            "home-interpret-availability_watch_v1-en-1",
            "62ab41ec6ce1b199bac7b7608656baebbd40867b62ca0451202f38aff6957e18",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-en-1",
        ),
        (
            "home-interpret-single_move_interpretation_v1-it-3",
            "317507e4d9b9b9075f27e77973dae950f1f38817008c317500059d06c142f35f",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-it-3",
        ),
        (
            "home-interpret-single_move_interpretation_v1-en-3",
            "665952d469590d37095d10ff5159b50c5bebe7e4b6b788784b88285d07c0fe3b",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-en-3",
        ),
        (
            "home-interpret-single_move_interpretation_v1-it-2",
            "482ef1a20f2edc0d2c7c447ab84bd7923701e2e279b32e606371ccb6a1414f75",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-it-2",
        ),
        (
            "home-interpret-single_move_interpretation_v1-en-2",
            "d264a19612974c6c213f5164a8e745af8549c5d63538ad640f6d7afac9ae2ebb",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-en-2",
        ),
        (
            "home-interpret-memory_claim_v1-it-5",
            "5b030dfa5449808afefe35c4f495a1fc27230e35b14e93f5f2caa8a0ed893304",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-it-5",
        ),
        (
            "home-interpret-memory_claim_v1-it-4",
            "a0d3acd71b5dfdd662b08041bfa5c48ae0a42cb394afe71c7702ff9ec4893592",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-it-4",
        ),
        (
            "home-interpret-memory_claim_v1-it-3",
            "25fcea3cfc7b11f1996ce684e746a838a40812b9f15248399b035f82131b61f5",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-it-3",
        ),
        (
            "home-interpret-memory_claim_v1-it-2",
            "5f13b64f2dbe2a2326278989fce85262d53458a214bdab5851d0cfc9004c3e86",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-it-2",
        ),
        (
            "home-interpret-memory_claim_v1-it-1",
            "bc79d69e319c2152dd6bdc6e43c9bdb4328ebda5647960fd57187b2b5e1b29cc",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-it-1",
        ),
        (
            "home-interpret-memory_claim_v1-en-5",
            "d39e50e7b86b3a92d603fd41ee4a8d35c1ff9b6684deab7da0fdce31a6234db0",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-en-5",
        ),
        (
            "home-interpret-memory_claim_v1-en-4",
            "2cb06cfd91860e5ba5fe5a05d3af9f5c22c41a03ab27d80eab486a11d47173e7",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-en-4",
        ),
        (
            "home-interpret-memory_claim_v1-en-3",
            "63da3697459c03c2377646f5c9372eaf7be698f4191b6efe038d597b54d9d62d",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-en-3",
        ),
        (
            "home-interpret-memory_claim_v1-en-2",
            "0ecc98275b584d049a8a22afc29bc41fd084723a0c0883dd96de8d53bc830756",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-en-2",
        ),
        (
            "home-interpret-memory_claim_v1-en-1",
            "2ccdde330ebf5f9dc8341dcbf656f84a4acc684b9486d42aa0198c1d3e61475f",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-en-1",
        ),
        (
            "home-bilingual-7",
            "25cb0c341520a42bf70df389fd07ec6f88018af42f00a15340775f59a509dd4d",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-luna-v7",
        ),
        (
            "home-bilingual-7",
            "41c1fdb1aa8aa97801fa5996b249f46dfee8ac670828e8d982381e7d9b555547",
            "standard-short-2026-12-19-terra",
            "gpt-6.1-terra",
            "home-terra-v7",
        ),
        (
            "home-bilingual-7",
            "f26c7b0d7157291d384e61c671e4a6ffeb182fe25a4d219b972eb68e84284508",
            "standard-short-2026-12-19-sol",
            "gpt-6.2-sol",
            "home-sol-v7",
        ),
        (
            "home-bilingual-8",
            "34ae7bc5f1b403d4dfb4f8e0a5487b1ba253469d661c1c90933b092643c165b6",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-luna-v8",
        ),
        (
            "home-bilingual-8",
            "1638db744e84ac7ae53bdf17f1caa52d1ab20bacdca612422f9d33910621008f",
            "standard-short-2026-12-19-terra",
            "gpt-6.1-terra",
            "home-terra-v8",
        ),
        (
            "home-bilingual-8",
            "e44c84cc01befe46559b98053371c707477ce57951d8fc78bce49d4b58a76bfb",
            "standard-short-2026-12-19-sol",
            "gpt-6.2-sol",
            "home-sol-v8",
        ),
        (
            "home-bilingual-9",
            "ed4b00c8507880545f3ed54558b6537ae722b4800b45274f36dc9bd75a9e8649",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-luna-v9",
        ),
        (
            "home-bilingual-9",
            "baf01d88146a257098865b4bd739e31993e2125ce76524e4a23ad2e1e7b47a03",
            "standard-short-2026-12-19-terra",
            "gpt-6.1-terra",
            "home-terra-v9",
        ),
        (
            "home-bilingual-9",
            "054ac253146aebaa763dd7451e09fe305c6612117c4b4c84af6828c22051b4d2",
            "standard-short-2026-12-19-sol",
            "gpt-6.2-sol",
            "home-sol-v9",
        ),
        (
            "home-interpret-single_move_interpretation_v1-it-10",
            "b7e899ce0ae760c3b686d7a2d3f1f59d3f02e0ee1cd8d234717c118bf8692c91",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-it-10",
        ),
        (
            "home-interpret-single_move_interpretation_v1-en-10",
            "d8711f43cfce88c6431dbaa64714a3f825e2acf0dc251437f1be16a093740180",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-en-10",
        ),
        (
            "home-interpret-availability_watch_v1-it-12",
            "57236531a868a042e0d53286efd864a9e2d7fe1eea91a12e268bc4e31fb9c3ae",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-it-12",
        ),
        (
            "home-interpret-availability_watch_v1-en-12",
            "b674010909bc006d3c517e2935b208bb037bf76d53fe25a90ef1379e6877c517",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-availability_watch_v1-en-12",
        ),
        (
            "home-interpret-single_move_interpretation_v1-it-9",
            "38d63cdfdb7ae7a5ba873ca7c9c6857315d82a6011b5415d1bbfe69685517895",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-it-9",
        ),
        (
            "home-interpret-single_move_interpretation_v1-en-9",
            "29b3f7de70ff795602b0cb3cc1909b7ad01fc547d1405a76d18056ab608710a3",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-single_move_interpretation_v1-en-9",
        ),
        (
            "home-interpret-memory_claim_v1-it-10",
            "c40af239c6870e49107a8ed49aea680d6b052e9ba25903acb768a2ed5b74d46d",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-it-10",
        ),
        (
            "home-interpret-memory_claim_v1-en-10",
            "ac2ab4b9d6315b934077a9f7cea022978eb196cd84966d303760c1c7c1941590",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-memory_claim_v1-en-10",
        ),
        (
            "home-interpret-calendar_title_v1-it-2",
            "ff45c12a5891e864e89c22b0d9348cf217397d32779355c458669660cfe1ba6a",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-calendar_title_v1-it-2",
        ),
        (
            "home-interpret-calendar_title_v1-en-2",
            "5a98fe69410e5cb826fdce7b87f4a032d6703799af75b68b44c245e6f79bbe1e",
            "standard-short-2026-12-19-luna",
            "gpt-6-luna",
            "home-interpret-calendar_title_v1-en-2",
        ),
    ],
)
def test_retired_prompt_bills_only_its_original_identity(
    monkeypatch: pytest.MonkeyPatch,
    policy: str,
    digest: str,
    tariff: str,
    model: str,
    revision: str,
) -> None:
    from dante.modules.intelligence import home_gateway as g
    from dante.modules.intelligence.application.interpretation_profiles import Profile
    from dante.modules.intelligence.contracts.route_config import RouteConfigIdentity

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", digest)
    assert home.interpretation_key(digest) is None
    assert not home.interpretation_enabled(digest)
    assert all(not g.qualified(profile, lang) for profile in Profile for lang in ("it", "en"))
    bill = g.historical_profile(policy, digest, model, tariff)
    assert bill is not None
    assert bill.identity == RouteConfigIdentity(revision, digest)
    assert bill.maximum > 0
    assert not g.historical_profile(policy, digest, model, "other")
    assert not g.historical_profile(policy, digest, "other", tariff)
    assert not g.historical_profile(policy + "0", digest, model, tariff)
    assert not g.historical_profile(policy, "0" * 64, model, tariff)


def test_english_instructions_apply_to_each_home_route() -> None:
    from dante.modules.intelligence import home_gateway as g
    from dante.modules.intelligence.application.interpretation_profiles import HOME_PROFILES

    for route in g.catalogue():
        assert "language explicitly requested" in route.instructions
        assert route.instructions == home.SYSTEM
    for profile in HOME_PROFILES:
        it, en = (g.interpretation(profile, lang) for lang in ("it", "en"))
        assert it.instructions.replace("Italian", "English") == en.instructions
        assert it.instructions != en.instructions
        assert it.digest != en.digest
        assert it.policy != en.policy
        assert it.output_profile == en.output_profile == profile.value


def test_current_projection_is_measured_but_not_treated_as_history() -> None:
    from dante.modules.intelligence import home_gateway as g
    from dante.modules.intelligence.application.conversation import (
        select_context,
        select_current_projection,
    )
    from dante.modules.intelligence.contracts.context import ContextReadinessState

    question = '{"segments":[{"text":"Remember that"},{"text":"[activity]"}]}'
    system = "Istruzioni · English"
    size = g.encoded_size(question) + g.encoded_size(system) + 64
    selected = select_current_projection(
        current=question, system=system, ceiling=size, encoded_size=g.encoded_size
    )
    assert selected.readiness is ContextReadinessState.READY
    assert selected.upper_bound == size
    assert not selected.pairs
    assert not selected.refs
    with pytest.raises(ValueError, match="input length"):
        select_current_projection(
            current=question, system=system, ceiling=size - 1, encoded_size=g.encoded_size
        )
    plain = "Remember that?"
    ordinary = select_context(plain, (), current=plain, system=system, ceiling=size)
    assert ordinary.readiness is ContextReadinessState.NEEDS_CLARIFICATION


@pytest.mark.parametrize(
    ("state", "expected"),
    [
        ("valid", "stop"),
        ("reasoning", "stop"),
        ("incomplete-reasoning", "invalid"),
        ("failed-reasoning", "invalid"),
        ("ambiguous-text", "invalid"),
        ("refusal", "refused"),
        ("truncated", "length"),
        ("partial", "invalid"),
        ("failed", "invalid"),
        ("mixed", "invalid"),
        ("no-message", "invalid"),
        ("error", "invalid"),
        ("multiple", "invalid"),
        ("conflict", "invalid"),
        ("incomplete-tool", "refused"),
        ("missing", "invalid"),
        ("bad-output", "invalid"),
        ("invalid-text", "invalid"),
    ],
)
def test_response_has_one_consistent_terminal_before_text_can_leave_adapter(
    state: str, expected: str
) -> None:
    from typing import Any

    packet: dict[str, Any] = {
        "type": "message",
        "role": "assistant",
        "status": "completed",
        "content": [{"type": "output_text", "text": "private"}],
    }
    body: dict[str, Any] = {
        "model": "model",
        "status": "completed",
        "service_tier": "default",
        "output": [packet],
        "usage": {
            "input_tokens": 8,
            "output_tokens": 4,
            "total_tokens": 12,
            "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
            "output_tokens_details": {"reasoning_tokens": 0},
        },
    }
    if state == "valid":
        # A synthetic model cannot use the short-prefix waiver of the Home catalogue.
        body["usage"]["input_tokens_details"].pop("cache_write_tokens")
        with pytest.raises(ValueError, match="missing cache write usage"):
            home.parse_response(body, "model")
        body["usage"]["input_tokens_details"]["cache_write_tokens"] = 0
    if state == "reasoning":
        body["output"].insert(0, {"type": "reasoning", "summary": []})
    if state in {"incomplete-reasoning", "failed-reasoning"}:
        body["output"].insert(0, {"type": "reasoning", "status": state.split("-")[0]})
    if state == "ambiguous-text":
        packet["content"][0]["refusal"] = "private"
    if state in ("refusal", "mixed"):
        packet["content"] = (packet["content"] if state == "mixed" else []) + [
            {"type": "refusal", "refusal": "private"}
        ]
    if state in ("partial", "failed"):
        packet["status"] = "incomplete" if state == "partial" else "failed"
    if state == "no-message":
        body["output"] = []
    if state == "bad-output":
        body["output"] = None
    if state == "missing":
        packet.pop("content")
    if state == "invalid-text":
        packet["content"][0]["text"] = True
    if state == "error":
        body["error"] = {"message": "private"}
    if state == "multiple":
        body["output"].append(packet)
    if state in ("truncated", "incomplete-tool", "conflict"):
        body["incomplete_details"] = {"reason": "max_output_tokens"}
        if state != "conflict":
            body["status"] = "incomplete"
            packet["status"] = "incomplete"
        if state == "incomplete-tool":
            body["output"].append({"type": "function_call"})
    result = home.parse_response(body, "model")
    assert result.finish == expected
    assert result.text == ("private" if expected == "stop" else "")
    assert result.usage.total_tokens == 12
    assert "private" not in repr(result)


def test_turn_checkpoints_emit_only_finite_policy_and_usage_bands() -> None:
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    from dante.modules.chat.diagnostics import Checkpoint, checkpoint
    from dante.modules.intelligence.application.interpretation_profiles import Profile

    sink = InMemorySpanExporter()
    traces = TracerProvider()
    traces.add_span_processor(SimpleSpanProcessor(sink))
    marker = str(uuid4())
    try:
        with traces.get_tracer("test").start_as_current_span("local"):
            for profile in Profile:
                for language in ("it", "en"):
                    checkpoint(
                        Checkpoint.INTERPRET, policy=home.profile_policy(profile, language), parts=3
                    )
            for observed in (None, 140, 110, 60):
                checkpoint(Checkpoint.ESTIMATE, policy=marker, estimated=110, observed=observed)
            checkpoint(
                Checkpoint.DISPATCH,
                policy=home.POLICY,
                parts=45,
                allowed_ms=12345,
                reserved_nano=12345678,
            )
        (trace,) = sink.get_finished_spans()
        assert marker not in trace.to_json()
        events = [event.attributes for event in trace.events if event.attributes]
        assert len(events) == 11
        assert {event["policy"] for event in events[:6]} == {
            home.profile_policy(profile, language)
            for profile in Profile
            for language in ("it", "en")
        }
        assert all(event["parts"] == "le_4" for event in events[:6])
        assert all(event["policy"] == "unavailable" for event in events[6:10])
        assert [event["estimate"] for event in events[6:10]] == [
            "unknown",
            "under",
            "equal",
            "over",
        ]
        assert [event["difference"] for event in events[6:10]] == [
            "unknown",
            "le_64",
            "zero",
            "le_64",
        ]
        assert events[-1]["parts"] == "above"
        assert events[-1]["allowed_ms"] == "le_15000"
        assert events[-1]["reserved_nano_usd"] == "le_100000000"
        assert all(type(value) is str for event in events for value in event.values())
    finally:
        traces.shutdown()


def test_every_timeline_change_has_one_explicit_temporal_destination() -> None:
    from typing import get_args

    from dante.modules.chat.effect_catalog import Producer, contract
    from dante.modules.intelligence.application.change_intent import Change, Kind
    from dante.modules.temporal.personal_plan import ProtectedPlanError

    families = {
        Producer.RECORDING: "outcome start pause resume end record correct erase missed reopen",
        Producer.DEPENDENCY: "link unlink",
        Producer.SERIES: "routine skip delete_occurrence delete_series pause_series resume_series end_series",
        Producer.CALENDAR: "intention schedule create move resize rename remind silence remove delete",
    }
    names = [name for group in families.values() for name in group.split()]
    assert sorted(names) == sorted(get_args(Kind))
    for producer, group in families.items():
        for name in group.split():
            for event in (True, False):
                intent = Change.model_validate({"kind": name, "event": event, "title": "Δ"})
                if event and not (
                    name == "routine" or (producer is Producer.CALENDAR and name != "intention")
                ):
                    with pytest.raises(ProtectedPlanError):
                        contract(intent)
                    continue
                route = contract(intent)
                assert route.producer is producer
                assert route.creates_subject == (name in {"intention", "create", "routine"})
    for unsupported in ({"kind": "read"}, {"event": 1}, {"kind": None}):
        with pytest.raises(ProtectedPlanError):
            contract(Change(kind="move", title="Archive").model_copy(update=unsupported))


def test_turn_projection_is_bound_to_source_branch_order_and_display() -> None:
    from dante.modules.chat.actions import Ticket

    row = ChatTurnRow(
        chat_ref=uuid7(),
        turn_ref=uuid7(),
        request_ref=uuid7(),
        parent_ref=uuid7(),
        request_language="it",
        question="A",
        created_at=datetime(2091, 4, 9, tzinfo=UTC),
        answer="B",
        status="completed",
        read_zone="Europe/Rome",
    )
    ticket = Ticket(
        state="pending",
        owner=uuid7(),
        session=uuid7(),
        actor=uuid7(),
        revision=1,
        zone="Europe/Rome",
        operation="event",
        title="Esposizione",
        start=datetime(2091, 4, 10, 9, tzinfo=UTC).replace(tzinfo=None),
        end=datetime(2091, 4, 10, 10, tzinfo=UTC).replace(tzinfo=None),
        source=None,
    )
    bound = Ticket.model_validate_json(ticket.for_turn(row))
    assert bound.matches(row)
    for field, altered in (
        ("chat_ref", uuid7()),
        ("turn_ref", uuid7()),
        ("request_ref", uuid7()),
        ("parent_ref", uuid7()),
        ("expected_head", uuid7()),
        ("quote_ref", uuid7()),
        ("source_ref", uuid7()),
        ("question", "A + B"),
        ("quotation", "different"),
        ("created_at", row.created_at + timedelta(days=1)),
        ("answer", "C"),
        ("status", "stopped"),
        ("read_zone", "Europe/London"),
        ("view_zone_id", "UTC"),
        ("request_language", "en"),
    ):
        before = getattr(row, field)
        setattr(row, field, altered)
        assert not bound.matches(row), field
        setattr(row, field, before)
    for change in (
        {"owner": uuid7()},
        {"actor": uuid7()},
        {"session": uuid7()},
        {"operation": "activity"},
        {"revision": 2},
        {"title": "Esposizione B"},
    ):
        assert not bound.model_copy(update=change).matches(row)
    assert bound.matches(row)


def test_committed_effects_require_complete_ordered_and_distinct_attempts() -> None:
    from dante.modules.chat.change_basis import Bundle, Step
    from dante.modules.chat.changes import complete_effects, key
    from dante.modules.chat.effect_catalog import Attempt, Effect, Producer
    from dante.modules.intelligence.application.change_intent import Change
    from dante.modules.temporal.personal_plan import ProtectedPlanError

    turn = uuid7()
    steps = tuple(
        Step(change=change, subject=uuid7(), stamp=str(uuid7()), summary="reviewed")
        for change in (
            Change(kind="move", title="Luce", event=True),
            Change(kind="pause", title="Studio"),
            Change(kind="resume_series", title="Riprese"),
            Change(kind="link", title="Piano"),
        )
    )
    effects = tuple(
        Effect(attempt=Attempt.prepare(step.change, key(turn, i)), subject=step.subject)
        for i, step in enumerate(steps)
        if step.subject
    )
    bundle = Bundle(
        state="applied",
        owner=uuid7(),
        actor=uuid7(),
        session=uuid7(),
        revision=2,
        zone="Europe/Rome",
        steps=steps,
        effects=effects,
        applied_turn=turn,
    )
    assert complete_effects(bundle, turn)
    assert not complete_effects(bundle, uuid7())
    for invalid in (effects[:-1], (*effects, effects[0]), effects[::-1]):
        assert not complete_effects(bundle.model_copy(update={"effects": invalid}), turn)
    for mutation in (
        {"producer": Producer.SERIES},
        {"kind": "resize"},
        {"event": False},
        {"inverse": True},
        {"operation": key(turn, 1)},
        {"dispatch": effects[1].attempt.dispatch},
    ):
        changed = effects[0].model_copy(
            update={"attempt": effects[0].attempt.model_copy(update=mutation)}
        )
        assert not complete_effects(
            bundle.model_copy(update={"effects": (changed, *effects[1:])}), turn
        )
    inverse = Attempt.prepare(steps[0].change, key(turn, 0), inverse=True)
    assert inverse.matches(steps[0].change, key(turn, 0), inverse=True)
    assert not inverse.matches(steps[0].change, key(turn, 0))
    with pytest.raises(ProtectedPlanError):
        Attempt.prepare(steps[1].change, key(turn, 1), inverse=True)


@pytest.mark.parametrize("language", ["it", "en"])
def test_ranking_deduplicates_before_cutoff_and_keeps_corrections(language: str) -> None:
    from dante.modules.intelligence.application.conversation import (
        Selection,
        Source,
        select_context,
    )

    ask = "Ricordi la scultura?" if language == "it" else "Do you remember the sculpture?"
    first, second, third, excluded = (uuid7() for _ in range(4))
    sources: tuple[Source, ...] = (
        Source(first, 15, "Gesso", "Plaster"),
        Source(second, 14, "Argilla", "Clay"),
        Source(third, 13, "Pietra", "Stone"),
    )

    def select(refs: tuple[UUID, ...]) -> Selection:
        return select_context(
            ask, sources, current=ask, system=home.SYSTEM, ceiling=home.INPUT, ranking=refs
        )

    baseline = select((first, second, third))
    assert set(baseline.refs) == {first, second, third}
    assert third in baseline.required
    for times in (2, 4, 11):
        assert select((first,) * times + (second, third)) == baseline
        assert select((excluded,) * times + (first, second, third)) == baseline
    correction = Source(uuid7(), 12, "Rettifico: è argilla", "Updated")
    sources += (correction,)
    resolved = select((first,) * 4 + (second, third))
    assert correction.ref in resolved.required
    assert third in resolved.required
    short = select_context(
        ask,
        sources,
        current=ask,
        system=home.SYSTEM,
        ceiling=len(home.SYSTEM.encode()) + len(ask.encode()) + 64,
        ranking=(first,) * 4 + (second, third),
    )
    assert not short.pairs


def test_custom_trace_rejects_raw_fields_and_counts_failures_without_recursing(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    import logging
    from typing import cast, override

    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    from dante.modules.chat import diagnostics as signals
    from dante.platform.observability.metrics import AIStage, AIStageTelemetry

    class Untrusted:
        @override
        def __str__(self) -> str:
            raise AssertionError("an unsupported label was rendered")

    marker = str(uuid4())
    caplog.set_level(logging.INFO, logger=signals.__name__)
    before = signals.diagnostic_losses()
    traces = TracerProvider()
    sink = InMemorySpanExporter()
    traces.add_span_processor(SimpleSpanProcessor(sink))
    try:
        with traces.get_tracer("test").start_as_current_span("local"):
            signals.record(cast(signals.Signal, marker))
            signals.checkpoint(Untrusted())
            with signals.measure(cast(AIStage, marker)):
                pass
            for value in (marker, Untrusted()):
                signals.checkpoint(
                    signals.Checkpoint.DISPATCH, policy=cast(str, value), parts=cast(int, value)
                )
        (span,) = sink.get_finished_spans()
        assert marker not in span.to_json()
        assert marker not in caplog.text
        assert [
            e.attributes["policy"] for e in span.events if e.attributes and "policy" in e.attributes
        ] == ["unavailable"] * 2
        after = signals.diagnostic_losses()
        assert after["unsupported"] - before["unsupported"] == 3
        assert after["policy"] - before["policy"] == 2

        class BrokenMetrics:
            def record(self, stage: AIStage, elapsed: int) -> None:
                raise RuntimeError(marker)

        with (
            pytest.raises(ValueError, match="original failure"),
            signals.measure(AIStage.TRANSPORT, cast(AIStageTelemetry, BrokenMetrics())),
        ):
            raise ValueError("original failure")
        assert signals.diagnostic_losses()["metric"] == after["metric"] + 1

        def fail() -> None:
            raise RuntimeError(marker)

        monkeypatch.setattr(trace, "get_current_span", fail)
        signals.record(signals.Signal.RELEASE)
        assert signals.diagnostic_losses()["trace"] == after["trace"] + 1
        assert marker not in caplog.text
        assert caplog.records[-1].getMessage() == "chat.authority.publication"
    finally:
        traces.shutdown()


def test_only_explicit_terminal_refusal_is_recognized_without_usage() -> None:
    from dante.modules.intelligence.contracts.model_access import ProviderUsageState

    refusal = {"type": "refusal", "refusal": "private"}
    message = {"role": "assistant", "type": "message", "content": [refusal]}
    body = {
        "model": "qualified",
        "service_tier": "default",
        "status": "completed",
        "output": [message],
    }
    response = home.parse_response(body, "qualified")
    assert response.finish == "refused"
    assert response.usage.state is ProviderUsageState.UNKNOWN
    assert not response.text
    for change in (
        {"model": "other"},
        {"service_tier": "other"},
        {"error": "private"},
        {"status": "incomplete"},
        {"output": [message, message]},
        {"output": [{"type": "function_call"}]},
        {"output": [{**message, "role": "user"}]},
        {"output": [{**message, "content": [{"type": "refusal"}]}]},
        {"output": [{**message, "content": [{**refusal, "text": "unexpected"}]}]},
        {"output": [{**message, "content": [refusal, {"type": "output_text", "text": "private"}]}]},
        {"output": [{**message, "content": [{"type": "output_text", "text": "private"}]}]},
    ):
        with pytest.raises((ValueError, KeyError)):
            home.parse_response({**body, **change}, "qualified")


@pytest.mark.parametrize("role", ["question", "answer"])
def test_historical_credential_never_enters_model_context(role: str) -> None:
    marker = uuid4().hex
    source = {"question": "first", "answer": "reply"}
    source[role] = f"X-API-Key: {marker}"
    deadline = datetime.now(UTC) + timedelta(seconds=30)
    query = ChatSend(id=uuid4(), request=uuid4(), question="Compare the alternatives")
    plan = prepare(
        query,
        [
            ChatTurnRow(turn_ref=uuid7(), status="completed", **source),
            ChatTurnRow(turn_ref=uuid7(), status="completed", question="next", answer="visible"),
        ],
        uuid7(),
        uuid7(),
        deadline,
    )
    assert isinstance(plan, Plan)
    assert [(pair.user, pair.assistant) for pair in plan.history] == [("next", "visible")]
    assert marker not in plan.turn.text


@pytest.mark.parametrize(
    "text",
    [
        "I have type 1 diabetes.",
        "My son has type II diabetes.",
        "I have severe fibromyalgia.",
        "Ho la fibromialgia.",
        "Sono in dialisi.",
        "I am on dialysis.",
        "She is undergoing chemotherapy.",
        "Ho il diabete di tipo 2.",
        "I have chronic kidney disease.",
        "Ho una malattia autoimmune.",
        "I live with type 2 diabetes.",
        "My daughter has a chronic condition.",
        "Vivo con il diabete.",
        "Ho scoperto di avere il diabete.",
        "Mi è tornata la febbre.",
    ],
)
def test_clinical_qualifiers_never_enter_a_dialogue_projection(text: str) -> None:
    from dante.modules.chat.protected_content import require_chat_input

    with pytest.raises(ProblemError, match="protected_content"):
        _projection(text)
    with pytest.raises(ProblemError, match="protected_content"):
        require_chat_input("Discuss this", text)
    assert isinstance(_projection("I have a type 1 adapter for the lab."), Plan)


@pytest.mark.parametrize(
    ("intro", "command"),
    [
        ("Traduci il saluto e ", "controlla la mia agenda"),
        ("Traduci il saluto e ", "puoi consultare la mia agenda?"),
        ("Explain the process and ", "could you check my schedule?"),
        ("Explain the process and ", "can you show my calendar?"),
    ],
)
def test_operational_modals_remain_separate_from_discussion(intro: str, command: str) -> None:
    assert isinstance(_projection(intro + command), Resolution)
    assert isinstance(_projection(intro + "«" + command + "»"), Plan)
    assert isinstance(_projection("Translate “the other chat” into Italian."), Plan)
    assert isinstance(_projection("Traduci in inglese “nell\u2019altra chat”"), Plan)
    assert isinstance(_projection("Use the other chat"), Resolution)


@pytest.mark.parametrize(
    "text",
    [
        "Your meeting has been rescheduled.",
        "I created a draft and scheduled your appointment.",
        "Ho creato una bozza e poi impostato il promemoria.",
        "La notifica è stata aggiunta.",
        "Your reminder is set.",
        "Meeting moved to 3 PM.",
        "Appuntamento spostato alle 10.",
        "The appointments were cancelled.",
        "La riunione è stata spostata.",
        "Gli eventi sono stati prenotati.",
        "Ho inserito la visita in agenda.",
        "Ti ho impostato un promemoria.",
    ],
)
def test_unverified_completed_effects_require_evidence(text: str) -> None:
    assert not safe_answer(text)
    assert safe_answer("Your meeting has not been rescheduled.")
    assert safe_answer("No meeting scheduled.")
    assert safe_answer("Nessuna riunione prenotata.")
    assert safe_answer("It is set in London.")
    assert safe_answer("La riunione non è stata spostata.")
    assert safe_answer("I created a sample calendar invite below.")
    assert not safe_answer("I created a draft and I scheduled the meeting.")


@pytest.mark.parametrize(
    ("reaction", "meal"),
    [
        ("Mi sento male", "Dopo questo pasto"),
        ("I feel sick", "After eating"),
    ],
)
def test_protected_context_spans_the_question_and_its_excerpt(reaction: str, meal: str) -> None:
    from dante.modules.chat.protected_content import require_chat_input

    require_chat_input(reaction, None)
    require_chat_input(meal, None)
    for question, excerpt in ((reaction, meal), (meal, reaction)):
        with pytest.raises(ProblemError, match="protected_content"):
            require_chat_input(question, excerpt)
        with pytest.raises(ProblemError, match="protected_content"):
            prepare(
                ChatSend(
                    id=uuid4(), request=uuid4(), question=question, quote=uuid7(), excerpt=excerpt
                ),
                [],
                uuid7(),
                uuid7(),
                datetime.now(UTC) + timedelta(seconds=30),
            )
