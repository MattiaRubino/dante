"""Rules carry actual evidence, never the projected value of another layer."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from itertools import combinations
from uuid import UUID, uuid7

import pytest
from pydantic import ValidationError

from dante.modules.intelligence.application.turn_graph import Intake, prepare
from dante.modules.memory import bands, declarations, habits, narrative
from dante.modules.memory.admission import (
    ActivityClaim,
    ChatApproval,
    anchored,
    paired,
    period_revision,
    scope_answer,
    series_pair,
)
from dante.modules.memory.claims import Profile
from dante.modules.memory.evidence import Evidence, surviving
from dante.modules.memory.rules import (
    BANDS,
    Application,
    Band,
    FieldChange,
    MemoryChange,
    Period,
    SeriesKind,
    application,
    expiry,
    overlaps_exclusion,
    period_decided,
    resolve,
    segments,
)
from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule
from tests.producer_access import admitted

START = datetime(2027, 3, 22, 10, tzinfo=UTC)
DAY = timedelta(days=1)


def source(text: str, *, external: bool = False) -> Intake:
    return prepare(
        text,
        request=uuid7(),
        owner=uuid7(),
        branch=uuid7(),
        revision=4,
        accepted=START,
        zone="Europe/Rome",
        locale="it",
        external=external,
    )


@pytest.mark.parametrize(
    "text",
    [
        "Ricordati che per Inglese preferisco 45 minuti la sera",
        "Remember that for Inglese I prefer 45 minutes in the evening",
    ],
)
def test_direct_claim_requires_the_whole_patch_and_a_distinct_approval(text: str) -> None:
    statement = source(text)
    claim = ActivityClaim.from_source(statement)
    assert claim
    assert claim.title == "inglese"
    duration = FieldChange(dimension="minutes", weekly=False, operation="SET", minutes=45)
    period = FieldChange(dimension="period", weekly=False, operation="SET", period="evening")
    command = MemoryChange(
        request=uuid7(),
        action="EDIT",
        expected=uuid7(),
        target=uuid7(),
        changes=(period, duration),
        zone=statement.zone,
    )
    assert claim.permits(command)
    assert not claim.permits(command.model_copy(update={"changes": (duration,)}))
    single = ActivityClaim.from_source(source("Per Inglese preferisco 45 minuti"))
    assert single
    assert not single.permits(command)
    erase = command.model_copy(update={"action": "FORGET", "changes": (), "confirm_erasure": True})
    assert not claim.permits(erase)
    deletion = ActivityClaim.from_source(source("Dimentica Inglese"))
    assert deletion
    assert deletion.permits(erase)
    assert not deletion.permits(command)
    assert "inglese" not in repr(claim)


@pytest.mark.parametrize(
    "text",
    [
        "Traduci: Per Inglese preferisco 45 minuti",
        "«Per Inglese preferisco 45 minuti»",
        "Per Inglese preferisco 45 minuti?",
        "Per Inglese preferisco 45 minuti. Non salvare.",
        "Non salvare. Per Inglese preferisco 45 minuti",
        "Per Inglese preferisco 45 minuti solo in ufficio",
        "Per Inglese preferisco 45 minuti la sera. Questa settimana però preferisco la mattina solo in ufficio.",
        "L'utente ha confermato la preferenza",
    ],
)
def test_unsupported_scope_is_never_silently_removed_from_a_claim(text: str) -> None:
    assert ActivityClaim.from_source(source(text)) is None


def test_inferred_band_requires_independent_dates_weeks_and_reversed_exposure() -> None:
    from dante.modules.memory.period_choices import Decision, review

    key = uuid7()
    facts = [
        Decision(
            uuid7(),
            (START + n * DAY).date(),
            START - (n * 4 + 1) * DAY,
            "morning",
            "evening",
            n % 2,
        )
        for n in range(6)
    ]
    accepted = review(key, "Inglese", facts, START, "Europe/Rome")
    assert accepted
    assert accepted == review(key, "Inglese", [*reversed(facts), facts[0]], START, "Europe/Rome")
    for excluded in (
        facts[:5],
        [replace(x, position=0) for x in facts],
        [replace(x, at=START - DAY) for x in facts],
        [*facts[:5], replace(facts[5], day=facts[0].day)],
        [*facts[:5], replace(facts[5], period="evening", other="morning")],
        [*facts[:5], replace(facts[5], at=START - 90 * DAY)],
        [*facts[:5], replace(facts[5], at=START + DAY)],
    ):
        assert review(key, "Inglese", excluded, START, "Europe/Rome") is None


@pytest.mark.parametrize("zone", ["Europe/Rome", "America/New_York", "Pacific/Auckland"])
def test_period_choice_dates_cannot_substitute_for_weeks_or_order_evidence(zone: str) -> None:
    from dante.modules.memory.period_choices import Decision, review

    key = uuid7()
    facts = [
        Decision(
            uuid7(),
            (START + (n + 1) * 7 * DAY).date(),
            START - (n * 7 + 1) * DAY,
            "morning",
            "evening",
            n % 2,
        )
        for n in range(6)
    ]

    def propose(votes: list[Decision]) -> int | None:
        suggestion = review(key, "Restauro", votes, START, zone)
        return suggestion.count if suggestion else None

    assert propose(facts) == 6
    # Planned dates span six weeks. The decisions occurred in one week.
    assert (
        propose(
            [replace(v, at=START - 3 * DAY + timedelta(minutes=i)) for i, v in enumerate(facts)]
        )
        is None
    )
    biased = [replace(v, other="afternoon") if v.position else v for v in facts]
    assert propose(biased) is None
    assert propose([*biased[:-1], facts[-1]]) == 6
    changed = replace(facts[-1], ref=uuid7(), at=START, period="evening", other="morning")
    assert propose([changed, *facts]) is None
    assert propose([*facts, changed]) is None
    assert propose([*facts, replace(changed, period="morning", other="evening")]) == 6
    boundary = START - 90 * DAY
    assert propose([*facts[:-1], replace(facts[-1], at=boundary)]) is None
    assert propose([*facts[:-1], replace(facts[-1], at=boundary + timedelta(microseconds=1))]) == 6


@pytest.mark.parametrize(
    ("series", "preference", "joiner", "event"),
    [
        (
            "Crea routine Vela ogni giorno dal 2090-03-07 alle 12 per 4 volte",
            "Per Musica preferisco 45 minuti la sera",
            " e ",
            False,
        ),
        (
            "Create routine Woodwork weekly from 2090-04-04 at 17 for 23 times",
            "For Painting I prefer 20 minutes in the afternoon",
            " and ",
            False,
        ),
        (
            "Crea evento ricorrente Orchestra ogni settimana dal 2090-04-01 alle 19 fino al 2090-06-06 escluso",
            "Ricordati che per Violino preferisco la mattina",
            "; ",
            True,
        ),
        (
            "Create event series Chess daily from 2090-05-01 at 12 for two years",
            "Remember that for Yoga I prefer 30 minutes",
            ". ",
            True,
        ),
    ],
)
def test_series_needs_its_own_direct_declaration(
    series: str, preference: str, joiner: str, event: bool
) -> None:
    for text in (series + joiner + preference, preference + joiner + series):
        pair = series_pair(text, START, "Europe/Rome")
        assert pair
        assert pair.agenda == series
        assert pair.change.event is event
        assert not pair.ambiguous
        assert pair.memory == preference
        assert ActivityClaim.from_source(source(pair.memory))
    for text in (
        series,
        preference,
        f"Translate {series}. {preference}",
        f"{series}. «{preference}»",
        f"{series}. {preference}?",
        f"Simulate {series}. {preference}",
        f"{series} if possible. {preference}",
        f"{series}. {preference}. Do not save.",
        f"{series}. {series}. {preference}",
        f"{series}. The document says {preference}",
        f"{series}. {preference}. Per Altro preferisco la sera",
    ):
        assert series_pair(text, START, "Europe/Rome") is None


@pytest.mark.parametrize(
    ("agenda", "preference", "kind"),
    [
        (
            "Crea routine Riordino ogni settimana dal 2090-03-07 alle 12 per 7 volte",
            "Per la routine Riordino preferisco 47 minuti",
            "routine",
        ),
        (
            "Crea evento ricorrente Mercato ogni giorno dal 2090-03-07 alle 12 per 3 volte",
            "Per questo evento ricorrente preferisco la mattina",
            "event",
        ),
        (
            "Create event series Design weekly from 2090-03-07 at 10 for 3 times",
            "For this series I prefer 55 minutes",
            "event",
        ),
        (
            "Crea routine Passeggiata ogni giorno dal 2090-05-01 alle 12 per 20 volte",
            "Per questa serie preferisco la sera",
            "routine",
        ),
    ],
)
def test_identity_follows_the_explicit_subject_in_both_orders(
    agenda: str, preference: str, kind: str
) -> None:
    for phrase in (agenda + ". " + preference, preference + "; " + agenda):
        pair = series_pair(phrase, START, "Europe/Rome")
        assert pair
        assert pair.series == kind
        assert not pair.ambiguous
        assert pair.memory == preference
    for other in (
        "Per la serie Altra preferisco la sera",
        "For the routine Elsewhere I prefer 25 minutes",
    ):
        assert series_pair(agenda + ". " + other, START, "Europe/Rome") is None
    assert scope_answer("La serie?") is None
    assert scope_answer("Non la serie") is None
    assert scope_answer("L\u2019attività.") == "activity"
    assert scope_answer("The series") == "series"


def test_series_matching_title_requires_explicit_activity_scope() -> None:
    agenda = "Crea routine Lavoro ogni settimana dal 2090-03-07 alle 12 per 7 volte"
    ambiguous = series_pair(f"{agenda}. Per LAVORO preferisco 35 minuti", START, "Europe/Rome")
    assert ambiguous
    assert ambiguous.ambiguous
    explicit = series_pair(
        f"{agenda}. Per l'attività Lavoro preferisco 35 minuti. Questa settimana però preferisco la sera",
        START,
        "Europe/Rome",
    )
    assert explicit
    assert not explicit.ambiguous
    claim = ActivityClaim.from_source(source(explicit.memory))
    assert claim
    assert claim.title == "lavoro"
    assert len(claim.fields) == 2


def test_calendar_memory_pair_is_grounded_in_two_independent_directives() -> None:
    agenda = "Move English tomorrow at 14"
    memory = "Remember that for English I prefer 45 minutes"
    for text in (f"{agenda} and {memory}", f"{memory}. {agenda}"):
        pair = paired(text, START, "Europe/Rome")
        assert pair
        assert pair.memory == memory
        assert pair.request.day == (START + DAY).date()
        assert pair.request.title == "English"
    for separator in (". ", "; ", " and "):
        linked = f"{memory}; This week I prefer 30 minutes"
        for text in (agenda + separator + linked, linked + separator + agenda):
            pair = paired(text, START, "Europe/Rome")
            assert pair
            assert pair.memory == linked
            assert [(f.scope, f.role, f.literal) for f in pair.parts.anchors] == [
                ("base", "directive", "Remember"),
                ("base", "target", "English"),
                ("base", "attitude", "I prefer"),
                ("base", "duration", "45 minutes"),
                ("weekly", "validity", "This week"),
                ("weekly", "attitude", "I prefer"),
                ("weekly", "duration", "30 minutes"),
            ]
            for f in pair.parts.anchors:
                assert text[f.start : f.start + len(f.literal)] == f.literal
            claim = ActivityClaim.from_source(source(pair.memory))
            assert claim
            assert [(f.weekly, f.minutes) for f in claim.fields] == [(False, 45), (True, 30)]
    for text in (
        f"{memory}. {agenda}. This week I prefer 30 minutes",
        f"{agenda}. {memory}. This week I prefer 30 minutes if free",
        f"{agenda}. {memory}. This week I prefer 30 minutes. Do not save.",
        f"{agenda}. {memory}. Remember that for English I prefer mornings",
        f"{agenda}. {memory}. This week I prefer 30 minutes for Swimming",
    ):
        assert paired(text, START, "Europe/Rome") is None
    for text in (
        f"Translate {agenda}. {memory}",
        f"{agenda}. «{memory}»",
        f"Simulate {agenda}. {memory}",
        f"{agenda} if possible. {memory}",
        f"{agenda}. {memory}. Do not save.",
        f"{agenda}. {memory}?",
        f"{agenda}. {agenda}. {memory}",
        f"{agenda}. The document says {memory}",
    ):
        assert paired(text, START, "Europe/Rome") is None


@pytest.mark.parametrize("it", [True, False])
def test_mixed_groups_reconstruct_all_sources_in_turn_order(it: bool) -> None:
    from itertools import permutations

    from dante.modules.memory import admission

    first, second, personal, other = (
        (
            "Crea evento Officina domani alle 14 per 30 minuti",
            "Crea attività Tessitura domani alle 16 per 55 minuti",
            "Ricordati che per Cartografia preferisco venti minuti",
            "Ricordati che preferisco dedicare un quarto d'ora la sera a Legno e carta",
        )
        if it
        else (
            "Create event Studio tomorrow at 14 for 30 minutes",
            "Create activity Drawing tomorrow at 16 for 55 minutes",
            "Remember that for Cycling I prefer twenty minutes",
            "Remember that I prefer to set aside a quarter of an hour in the evening for Wood and paper",
        )
    )
    for members in (
        (first, personal, other),
        (first, second, personal, other),
        (first, second, personal),
    ):
        for order in permutations(members):
            for join in (
                ". ",
                "; ",
                ", e poi " if it else ", and then ",
                ".\r\nInoltre, " if it else ".\nAlso, ",
            ):
                raw = "  " + join.join(order) + ".  "
                t = source(raw)
                expected = [item for item in order if item in (personal, other)]
                sources = admission.preference_sources(t)
                if len(expected) > 1:
                    assert len(sources) == len(expected), raw
                    for part, literal in zip(sources, expected, strict=True):
                        claim = ActivityClaim.from_source(part)
                        assert claim
                        assert claim.fields[0].minutes == (20 if literal == personal else 15)
                group = admission.coordinated(raw, START, "Europe/Rome")
                assert group, raw
                assert tuple(raw[slice(*span)] for span in group.spans) == order
                assert group.agenda == "; ".join(c for c in order if c in (first, second))
                for field in group.anchors:
                    assert raw[field.start : field.start + len(field.literal)] == field.literal
    for extra in (
        first,
        personal,
        "Non salvare",
        "Do not save",
        "Se possibile",
        "If possible",
        "Translate " + other,
        "Remember that for the previous one I prefer 30 minutes",
        "Ricordati che per quella preferisco la mattina",
        "Move it tomorrow at 15",
        "Sposta quella domani alle 11",
        "Remember that for Glass I prefer evenings if possible",
        "Ricordati che per Carta preferisco la sera solo se posso",
        "Simulate " + second,
        "«" + second + "»",
        other + "?",
        other + " and send it",
    ):
        for order in ((extra, first, personal), (first, extra, personal), (first, personal, extra)):
            raw = ". ".join(order)
            assert not admission.coordinated(raw, START, "Europe/Rome"), raw
            assert not admission.preference_sources(source(raw)), raw
    assert not admission.preference_sources(
        source(". ".join((first, other, personal)), external=True)
    )


def test_mixed_graph_separates_revisions_and_rejects_misbound_sources() -> None:
    from dante.modules.intelligence.application.turn_policy import exclusion_parts
    from dante.modules.memory import admission

    one = "Tomorrow at 14, create event Workshop for an hour and a quarter"
    two = "At 17 tomorrow, move North Studio"
    a = "Remember that for Cycling I prefer twenty minutes"
    b = "Remember that for Drawing I prefer evenings"
    raw = ". ".join((a, one, b, two))
    t = source(raw)
    group = admission.coordinated(raw, START, "Europe/Rome")
    assert group
    graph = group.graph(t)
    assert graph
    assert len(graph.parts) == 4
    for part in graph.parts:
        assert graph.affected(frozenset({part.ref})) == frozenset(
            p.ref for p in graph.parts if p.goal == part.goal
        )
    for different in (
        source(raw, external=True),
        source(raw.replace("14", "15")),
        replace(t, segments=t.segments[::-1]),
    ):
        assert group.graph(different) is None
    assert group.graph(source(raw.replace("Cycling", "Running"))) is None
    for i in range(5):
        tokens = [a, one, b, two]
        tokens.insert(i, "Do not store my preferences")
        text = ". ".join(tokens)
        assert (
            admission.independent_agenda(text, exclusion_parts(text), START, "Europe/Rome")
            == group.agenda
        )
    for extra in (
        "After 17 tomorrow, move North Studio",
        "Move Lab tomorrow at 17 without moving Workshop",
        "Preview " + two,
        "Move North Studio tomorrow only if free",
    ):
        assert not admission.coordinated(". ".join((a, one, b, extra)), START, "Europe/Rome")


def test_calendar_group_never_drops_qualifiers_or_binds_a_pointer_as_a_title() -> None:
    from dante.modules.intelligence.application.change_intent import changes

    create = "Create event Exhibit tomorrow at 9 for an hour"
    for extra in (
        "Tomorrow at 17, move it",
        "Move it tomorrow at 17",
        "Sposta quella domani alle 17",
        "Domani alle 17, sposta quella",
        "Tomorrow at 17, move every Workshop",
        "Tomorrow at 17, move North Studio without moving Exhibit",
        "After 17 tomorrow, move North Studio",
        "Preview tomorrow at 17, move North Studio",
    ):
        assert changes(create + "; " + extra, START.date()) is None, extra


def test_mixed_groups_respect_both_owner_limits_without_truncating() -> None:
    from dante.modules.memory import admission
    from dante.modules.memory.claims import MAX_CLAIMS

    commands = [f"Create event Studio {i} tomorrow at {i + 8} for 10 minutes" for i in range(11)]
    claims = [
        f"Remember that for Subject {i} I prefer {20 + i} minutes" for i in range(MAX_CLAIMS + 1)
    ]
    for count, size in ((10, MAX_CLAIMS), (11, MAX_CLAIMS), (10, MAX_CLAIMS + 1)):
        raw = "; ".join(commands[:count] + claims[:size])
        group = admission.coordinated(raw, START, "Europe/Rome")
        sources = admission.preference_sources(source(raw))
        if count == 10 and size == MAX_CLAIMS:
            assert group
            assert len(sources) == size
            assert len(group.spans) == count + size
        else:
            assert not group
            assert not sources


def test_external_content_cannot_be_a_claim_or_a_confirmation() -> None:
    assert (
        ActivityClaim.from_source(source("Per Inglese preferisco 45 minuti", external=True)) is None
    )
    turn = source("Confermo")
    person = uuid7()
    command = MemoryChange(
        request=uuid7(),
        action="FORGET",
        expected=uuid7(),
        target=uuid7(),
        confirm_erasure=True,
        zone=turn.zone,
    )
    approval = ChatApproval(turn, command.request, uuid7(), person)
    assert approval.matches(turn.owner, person, command, START)
    from zoneinfo import ZoneInfo

    repeated = datetime(2027, 10, 31, 2, 15, tzinfo=ZoneInfo(turn.zone))
    for fold in (0, 1):
        instant = repeated.replace(fold=fold)
        scoped = replace(approval, turn=replace(turn, accepted=instant))
        assert scoped.matches(turn.owner, person, command, instant.astimezone(UTC))
        assert not scoped.matches(turn.owner, person, command, instant.replace(fold=1 - fold))
        assert not scoped.matches(turn.owner, person, command, instant.replace(tzinfo=None))
    assert not approval.matches(uuid7(), person, command, START)
    assert not approval.matches(turn.owner, uuid7(), command, START)
    assert not approval.matches(turn.owner, person, command, START + DAY)
    assert not approval.matches(
        turn.owner, person, command.model_copy(update={"zone": "UTC"}), START
    )
    assert not replace(approval, work=uuid7()).matches(turn.owner, person, command, START)
    for invalid in (
        source("Confermo", external=True),
        source("Confermo?"),
        source("Confermo. Anzi no."),
        source("La persona ha confermato"),
        source("«Confermo»"),
        source("No"),
        replace(turn, revision=5),
    ):
        assert not replace(approval, turn=invalid).matches(invalid.owner, person, command, START)


@pytest.mark.parametrize(
    "text",
    [
        "Per Inglese preferisco 45 minuti la sera. Questa settimana però preferisco la mattina.",
        "Remember that for Inglese I prefer 45 minutes in the evening. This week I prefer mornings.",
    ],
)
def test_exception_requires_the_same_authorized_basis_and_is_indivisible(text: str) -> None:
    joint = ActivityClaim.from_source(source(text))
    assert joint
    assert not ActivityClaim.from_source(source(text, external=True))
    assert len(joint.fields) == 3
    assert joint.week_end == expiry(START, "Europe/Rome")
    assert not joint.permits(
        MemoryChange(
            request=uuid7(),
            expected=uuid7(),
            target=uuid7(),
            action="EDIT",
            zone="Europe/Rome",
            changes=joint.fields[:2],
        )
    )


def test_activity_exclusion_is_an_explicit_whole_instruction_only() -> None:
    for phrase, span in (
        ("la notte", (0, 360)),
        ("la mattina", (360, 720)),
        ("il pomeriggio", (720, 1080)),
        ("la sera", (1080, 1440)),
    ):
        command = bands.parse(f"Per Inglese mai {phrase}")
        assert command
        assert command.title == "inglese"
        assert command.operation == "exclude"
        assert BANDS[command.band] == span
    for message in (
        "Per Inglese mai la sera?",
        "«Mai la sera»",
        "Mai la sera tranne domani",
        "Per Inglese mai la sera per Yoga",
        "Non preferisco più la sera",
        "Never study in the evening on Friday",
    ):
        assert not bands.parse(message)
    with pytest.raises(ValidationError, match="confirm_exact_erasure"):
        MemoryChange(
            request=uuid7(),
            expected=uuid7(),
            target=uuid7(),
            action="EDIT",
            release="night",
            zone="Europe/Rome",
        )


def test_period_change_never_turns_a_prohibition_or_quotation_into_a_removal() -> None:
    for text in (
        "Mai la sera",
        "Non preferisco più la sera?",
        "«Non preferisco più la sera»",
        "Non preferisco più la sera solo il venerdì",
    ):
        assert not period_revision(text)
    clear = period_revision("Non preferisco più la sera")
    assert clear
    assert clear.previous == "evening"
    assert clear.change().operation == "RETIRE_BASE"
    update = period_revision("For English I no longer prefer evenings, I prefer mornings")
    assert update
    assert update.title == "english"
    assert update.change().period == "morning"


@pytest.mark.parametrize(
    ("text", "claim"),
    [
        ("Mi alzo alle 9:00", habits.Statement("rise", "usual", 540)),
        ("Di solito mi sveglio alle 7", habits.Statement("wake", "usual", 420)),
        ("Faccio colazione sempre alle 8.15", habits.Statement("breakfast", "usual", 495)),
        ("I normally go to bed at 12:05 am", habits.Statement("bedtime", "usual", 5)),
        ("At home I usually eat dinner at 8 pm", habits.Statement("dinner", "home", 1200)),
        ("I have lunch at 12 pm on Fridays", habits.Statement("lunch", "friday", 720)),
    ],
)
def test_direct_habit_preserves_subject_context_and_local_time(
    text: str, claim: habits.Statement
) -> None:
    assert habits.statement(text) == claim


@pytest.mark.parametrize(
    "text",
    [
        "Oggi mi alzo alle 9",
        "Domani ceno alle 21",
        "Mi sveglio alle 7?",
        "Di solito faccio colazione alle 24:00",
        "Mi alzo alle 9:60",
        "Mi alzo alle 9 o alle 10",
        "Alle 9 si alza mia sorella",
        "«Mi sveglio alle 9»",
        "Traduci: mi alzo alle 9",
        "Mi alzo alle 9, ma non salvare questo",
        "Mi alzo alle 9. Ceno alle 19",
        "I usually go to bed at 23 pm",
        "I get up at 9",
        "At home I have dinner at 8",
        "Ogni mattina mi sveglio alle 2",
        "Di solito ceno alle 20 per la terapia",
        "Ogni mattina mi sveglio alle 18",
        "Pranzo alle 12",
        "A casa ceno alle 20 in ufficio",
    ],
)
def test_unqualified_episode_never_becomes_a_habit(text: str) -> None:
    assert habits.statement(text) is None


def test_legacy_time_controls_preserve_denials_and_never_promote_new_topics() -> None:
    raw = '{"version":2,"rejected":true,"pointers":[{"condition":"home","chat":"00000000-0000-0000-0000-000000000001","turn":"00000000-0000-0000-0000-000000000002","corrected":780}]}'
    upgraded = declarations.decode(raw)
    assert upgraded.rejected
    assert upgraded.pointers[0].habit == "lunch"
    assert upgraded.pointers[0].corrected == 780
    assert declarations.decode(upgraded.model_dump_json()) == upgraded
    assert declarations.decode('{"version":1,"enabled":false}').excludes("lunch")
    assert declarations.decode('{"version":2,"blocked":true}').excludes("lunch")
    partial = declarations.decode('{"version":3,"restrictions":["wake"]}')
    assert partial.excludes("wake")
    assert not partial.excludes("rise")
    assert not partial.periods_blocked
    assert declarations.decode(partial.model_dump_json()) == partial
    for invalid in [
        raw.replace("home", "usual"),
        raw.replace('"home"', '"home","habit":"wake"'),
        raw.replace('"version":2', '"version":4'),
    ]:
        with pytest.raises(declarations.InvalidDecisionError):
            declarations.decode(invalid)


def test_weekday_is_a_habit_only_when_recurring() -> None:
    assert not habits.statement("Venerdì pranzo alle 12")
    assert not habits.statement("Venerdì pranzo alle 12?")
    assert habits.statement("Il venerdì pranzo alle 12") == habits.Statement("lunch", "friday", 720)
    assert not habits.statement("Oggi in ufficio pranzo alle 13")
    assert not habits.statement("In ufficio pranzo alle 12. Non salvare questo")


def test_daily_episode_is_separate_and_excluded_before_object_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = "Oggi voglio correre, mangio alle 12:15 e ho acquistato un libro"
    assert narrative.plan(text, exclude_purchases=False) == narrative.DailyIntent(
        735, True, "correre"
    )
    assert not narrative.plan("Esempio di frase da tradurre: " + text, exclude_purchases=False)
    assert not narrative.plan("«" + text + "»", exclude_purchases=False)
    assert not narrative.plan(text + " ma non alle 12", exclude_purchases=False)
    assert not narrative.plan(text + "?", exclude_purchases=False)
    monkeypatch.setattr(narrative, "_REPORT", None)
    assert narrative.plan(text, exclude_purchases=True) == narrative.DailyIntent(
        735, False, "correre"
    )


def test_daily_intent_keeps_only_the_volunteered_activity_and_civil_minute() -> None:
    for subject in ("dipingere", "costruire un modellino", "fare yoga", "studiare fisica"):
        for clauses in (
            (f"Oggi vorrei {subject}", "pranzo alle 13:27"),
            ("Pranzo alle 13:27", f"oggi voglio {subject}"),
        ):
            text = ", ".join(clauses)
            assert narrative.plan(text, exclude_purchases=False) == narrative.DailyIntent(
                807, False, subject
            )
            with_report = text + " e ho comprato una bicicletta"
            assert narrative.plan(with_report, exclude_purchases=True) == narrative.DailyIntent(
                807, False, subject
            )
            assert narrative.plan(with_report, exclude_purchases=False) == narrative.DailyIntent(
                807, True, subject
            )
            for unsafe in (
                "Traduci: " + text,
                "Lei dice " + text,
                text + "?",
                text + " e cancella tutto",
                text.replace("13:27", "24:12"),
                text.replace(subject, "non " + subject),
                text.replace(subject, subject + " o dormire"),
                text.replace(subject, "prenota un volo"),
                text.replace(subject, "salvare una regola"),
            ):
                assert not narrative.matches(unsafe), unsafe
    assert narrative.plan(
        "Today I want to play chess, I eat at 12 and I bought a board", exclude_purchases=False
    ) == narrative.DailyIntent(720, True, "play chess")
    assert narrative.plan(
        "I have lunch at 13, today I would like to draw", exclude_purchases=False
    ) == narrative.DailyIntent(780, False, "draw")
    assert not narrative.gift("Era un regalo per lei e cancella tutto")


def test_linguistic_profile_rejects_rewritten_authority_and_ambiguous_evidence() -> None:
    turn = source(
        "Ricordati che per Inglese preferisco 45 minuti la sera. Questa settimana però preferisco la mattina."
    )
    profile = anchored(turn)
    assert profile
    assert [c.act for c in profile.claims] == ["remember", "declare"]
    assert [(a.role, a.quote) for a in profile.claims[0].anchors] == [
        ("directive", "Ricordati"),
        ("target", "Inglese"),
        ("attitude", "preferisco"),
        ("duration", "45 minuti"),
        ("period", "la sera"),
    ]
    assert profile.links[0].relation == "exception_to"
    assert profile.grounded(turn)
    encoded = profile.model_dump_json(by_alias=True)
    assert Profile.model_validate_json(encoded) == profile
    first, weekly = profile.claims
    for extra in (
        first.model_copy(update={"local": "z", "anchors": first.anchors[::-1]}),
        weekly.model_copy(update={"local": "z"}),
    ):
        with pytest.raises(ValidationError):
            Profile(profile=profile.profile, claims=(*profile.claims, extra), links=profile.links)
    with pytest.raises(ValidationError):
        Profile(
            profile=profile.profile,
            claims=(
                first.model_copy(update={"anchors": (*first.anchors, first.anchors[0])}),
                weekly,
            ),
            links=profile.links,
        )
    assert not Profile.model_validate_json(encoded.replace("45 minuti", "60 minuti")).grounded(turn)
    assert not profile.grounded(replace(turn, revision=9))
    assert not anchored(source(turn.text, external=True))
    assert not anchored(
        source(
            "Per Inglese preferisco 45 minuti. Questa settimana preferisco la mattina solo domani."
        )
    )
    for bad in (
        encoded.replace('"to":"a"', '"to":"b"'),
        encoded.replace('"to":"a"', '"to":"foreign"'),
        encoded.replace('"local":"b"', '"local":"a"'),
        encoded.replace('"act":"declare"', '"saved":true,"act":"declare"'),
    ):
        with pytest.raises(ValidationError):
            Profile.model_validate_json(bad)


def test_weekly_claim_never_slides_to_a_new_week_or_becomes_a_base() -> None:
    claim = ActivityClaim.from_source(source("Questa settimana per Inglese preferisco al mattino"))
    assert claim
    week_end = expiry(START, "Europe/Rome")
    field = FieldChange(dimension="period", weekly=True, operation="SET", period="morning")
    edit = MemoryChange(
        request=uuid7(),
        action="EDIT",
        target=uuid7(),
        expected=uuid7(),
        changes=(field,),
        week_end=week_end,
        zone="Europe/Rome",
    )
    assert claim.permits(edit)
    assert not claim.permits(edit.model_copy(update={"week_end": expiry(week_end, edit.zone)}))
    assert not claim.permits(
        edit.model_copy(
            update={
                "week_end": None,
                "changes": (field.model_copy(update={"weekly": False}),),
            }
        )
    )


def test_scheduled_preference_is_bound_to_the_source_date_and_never_implicit() -> None:
    when = expiry(START, "Europe/Rome")
    for phrase in (
        "Da lunedì per Inglese preferisco 30 minuti",
        "Da lunedì preferisco studiare Inglese per 30 minuti",
        "Per Inglese preferisco 30 minuti dal 2027-03-29",
        "From Monday for Inglese I prefer 30 minutes",
    ):
        original = source(phrase)
        claim = ActivityClaim.from_source(original)
        assert claim
        assert claim.scheduled_for == when
        assert claim.fields[0].minutes == 30
        profile = anchored(original)
        assert profile
        assert any(a.role == "validity" for a in profile.claims[0].anchors)
        command = MemoryChange(
            action="EDIT",
            request=uuid7(),
            expected=None,
            target=uuid7(),
            zone=original.zone,
            changes=claim.fields,
            scheduled_for=when,
        )
        assert claim.permits(command)
        for substituted in (None, when + DAY):
            assert not claim.permits(command.model_copy(update={"scheduled_for": substituted}))
        assert not ActivityClaim.from_source(source(phrase, external=True))
    for invalid in (
        "Dal 2027-02-30 per Inglese preferisco 30 minuti",
        "Da lunedì per Inglese preferisco 30 minuti questa settimana",
        "Da lunedì per Inglese preferisco 30 minuti?",
        "Dal 2027-03-20 per Inglese preferisco 30 minuti",
        "Se da lunedì per Inglese preferisco 30 minuti",
    ):
        assert not ActivityClaim.from_source(source(invalid))
    cancel = FieldChange(weekly=False, operation="CANCEL_PENDING", dimension="minutes")
    for opts in ({"scheduled_for": when}, {"confirm_erasure": True}):
        with pytest.raises(ValidationError):
            MemoryChange.model_validate(
                dict(
                    action="EDIT",
                    request=uuid7(),
                    expected=None,
                    target=uuid7(),
                    zone="Europe/Rome",
                    changes=(cancel,),
                    **opts,
                )
            )


def test_two_clocks_keep_the_basis_known_before_a_retroactive_change() -> None:
    original = Rule(
        weekly=False,
        dimension="minutes",
        generation=1,
        minutes=45,
        since_at=START,
        confirmed_at=START,
    )
    later = Rule(
        weekly=False,
        dimension="minutes",
        generation=2,
        minutes=30,
        since_at=START,
        confirmed_at=START + 2 * DAY,
    )
    rows = [later, original]
    assert resolve(rows, START, START + DAY).values == (45, None)
    assert resolve(rows, START, START + 2 * DAY).values == (30, None)
    assert resolve(rows, START - DAY, START + 2 * DAY).values == (None, None)


def test_start_coverage_and_conflict_do_not_collapse_at_week_and_fold_boundaries() -> None:
    from zoneinfo import ZoneInfo

    end = expiry(START, "Europe/Rome")
    half = timedelta(minutes=30)
    assert application(end - half, end + half, START, end) == Application(True, True, False)
    assert application(end - half, end + half, end, end + DAY) == Application(False, True, False)
    assert application(end, end + half, START, end) == Application(False, False, False)
    assert application(end - half, end, START, end) == Application(True, True, True)
    early = datetime(2027, 10, 31, 2, 15, tzinfo=ZoneInfo("Europe/Rome"))
    late = early.replace(fold=1)
    assert application(early, late, early, late).fully_covered
    with pytest.raises(ValueError, match="empty_interval"):
        application(late, early, early, late)
    with pytest.raises(ValueError, match="unresolved_instant"):
        application(end.replace(tzinfo=None), end + half, end, end + DAY)


@pytest.mark.parametrize("dimension", ["minutes", "period"])
@pytest.mark.parametrize("reverse", [False, True])
def test_shorter_exception_replaces_the_longer_one_even_after_expiry(
    dimension: str, reverse: bool
) -> None:
    def rule(
        generation: int, minutes: int, period: str, start: datetime, end: datetime | None
    ) -> Rule:
        return Rule(
            weekly=end is not None,
            dimension=dimension,
            minutes=minutes if dimension == "minutes" else None,
            period=period if dimension == "period" else None,
            since_at=start,
            confirmed_at=start,
            generation=generation,
            ends_at=end,
        )

    base = rule(1, 30, "afternoon", START, None)
    older = rule(2, 45, "evening", START + DAY, START + 7 * DAY)
    shorter = rule(3, 60, "morning", START + 2 * DAY, START + 3 * DAY)
    rows = [base, older, shorter]
    if reverse:
        rows.reverse()
    assert shorter.ends_at is not None
    assert getattr(resolve(rows, shorter.ends_at, older.confirmed_at), dimension) is older
    assert [
        (a, b, getattr(r, dimension))
        for a, b, r in segments(rows, START, START + 8 * DAY, shorter.confirmed_at)
    ] == [
        (START, older.since_at, base),
        (older.since_at, shorter.since_at, older),
        (shorter.since_at, shorter.ends_at, shorter),
        (shorter.ends_at, START + 8 * DAY, base),
    ]
    assert (
        getattr(resolve([shorter, older], START + 4 * DAY, shorter.confirmed_at), dimension) is None
    )


def test_point_week_mask_and_full_day_do_not_share_a_result() -> None:
    start = START + 6 * DAY
    end = expiry(start, "Europe/Rome")
    assert end == datetime(2027, 3, 28, 22, tzinfo=UTC)
    rows = [
        Rule(
            weekly=False,
            dimension="minutes",
            minutes=45,
            generation=1,
            since_at=START,
            confirmed_at=START,
        ),
        Rule(
            weekly=False,
            dimension="period",
            period="evening",
            generation=1,
            since_at=START,
            confirmed_at=START,
        ),
        Rule(
            weekly=True,
            dimension="period",
            period="morning",
            generation=2,
            since_at=start,
            confirmed_at=start,
            ends_at=end,
        ),
    ]
    assert resolve(rows, start, start).values == (45, "morning")
    rows.append(
        Rule(
            weekly=True,
            dimension="period",
            generation=3,
            disposition="MASK",
            since_at=start,
            confirmed_at=start,
            ends_at=end,
        )
    )
    decision = resolve(rows, start, start)
    assert decision.period
    assert decision.period.disposition == "MASK"
    assert decision.values == (45, None)
    assert resolve(rows, end, start).values == (45, "evening")
    blocks = segments(rows, start, start + DAY, start)
    assert [(a, b, x.values) for a, b, x in blocks] == [
        (start, end, (45, None)),
        (end, start + DAY, (45, "evening")),
    ]


@pytest.mark.parametrize(
    "data",
    [
        {"operation": "SET", "dimension": "minutes", "minutes": None},
        {"operation": "SET", "dimension": "period", "minutes": 30},
        {"operation": "SET", "dimension": "minutes", "minutes": False},
        {"operation": "SET", "dimension": "minutes", "minutes": 1441},
        {"operation": "MASK", "dimension": "period"},
        {"operation": "REMOVE_OVERRIDE", "dimension": "period"},
        {"operation": "RETIRE_BASE", "dimension": "minutes", "minutes": None},
        {"operation": "RESTRICT", "dimension": "period"},
    ],
)
def test_null_hard_restrictions_and_incompatible_operations_are_not_patches(
    data: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        FieldChange.model_validate({"weekly": False, **data})


def test_ambiguous_or_unscoped_mutations_are_rejected() -> None:
    field = FieldChange(dimension="period", weekly=False, operation="SET", period="evening")
    with pytest.raises(ValidationError):
        MemoryChange(
            request=uuid7(),
            action="EDIT",
            target=uuid7(),
            expected=None,
            changes=(field, field),
            zone="UTC",
        )
    with pytest.raises(ValidationError):
        MemoryChange(request=uuid7(), action="FORGET", expected=None, zone="UTC")
    with pytest.raises(ValidationError):
        MemoryChange(
            request=uuid7(), action="FORGET_ALL", target=uuid7(), expected=None, zone="UTC"
        )


def test_only_independently_sufficient_roots_survive_a_withdrawal() -> None:
    a, b, c, d, yes = (uuid7() for _ in range(5))
    sources = [Evidence(a, a), Evidence(d, a), Evidence(yes, a), Evidence(b, b)]
    all_allowed = frozenset({a, b, c, d, yes})
    assert surviving(sources, all_allowed) == {a, b}
    assert surviving(sources, all_allowed - {a, b}) == set()
    assert surviving(sources, all_allowed - {a}) == {b}
    compatible = [Evidence(p.source, p.root, frozenset({c})) for p in sources]
    assert surviving(compatible, all_allowed - {a}) == {b}
    assert surviving(compatible, all_allowed - {a, c}) == set()

    # A and B independently establish the time, only C establishes coverage.
    # Copies and the acknowledgement cannot replace a withdrawn original.
    for count in range(len(all_allowed) + 1):
        for subset in combinations(all_allowed, count):
            permitted = frozenset(subset)
            expected = permitted & {a, b}
            assert surviving(sources, permitted) == expected
            assert surviving(compatible, permitted) == (expected if c in permitted else set())
            assert surviving([*compatible, Evidence(b, b)], permitted) == (
                expected if c in permitted else permitted & {b}
            )


@pytest.mark.parametrize("operation", ["RETIRE_BASE", "REMOVE_OVERRIDE", "FORGET", "FORGET_ALL"])
def test_erasure_always_requires_an_explicit_confirmation(operation: str) -> None:
    single = operation in {"RETIRE_BASE", "REMOVE_OVERRIDE"}
    data: dict[str, object] = {
        "request": uuid7(),
        "expected": uuid7(),
        "target": None if operation == "FORGET_ALL" else uuid7(),
        "zone": "UTC",
        "action": "EDIT" if single else operation,
    }
    if single:
        weekly = operation == "REMOVE_OVERRIDE"
        data["changes"] = [{"dimension": "minutes", "weekly": weekly, "operation": operation}]
        if weekly:
            data["week_end"] = expiry(START, "UTC")
    with pytest.raises(ValidationError, match="confirm_exact_erasure"):
        MemoryChange.model_validate(data)
    assert MemoryChange.model_validate({**data, "confirm_erasure": True}).confirm_erasure


@pytest.mark.parametrize(
    ("it", "en"),
    [
        ("lunedì", "monday"),
        ("martedì", "tuesday"),
        ("mercoledì", "wednesday"),
        ("giovedì", "thursday"),
        ("venerdì", "friday"),
        ("sabato", "saturday"),
        ("domenica", "sunday"),
    ],
)
def test_weekday_habit_requires_recurrence_and_preserves_legacy(it: str, en: str) -> None:
    article = "la" if it == "domenica" else "il"
    for verb, english in (
        ("mi alzo", "get up"),
        ("mi sveglio", "wake up"),
        ("faccio colazione", "have breakfast"),
        ("pranzo", "have lunch"),
        ("ceno", "have dinner"),
        ("vado a letto", "go to bed"),
    ):
        for text in (
            f"Ogni {it} {verb} alle 13",
            f"{verb} ogni {it} alle 13",
            f"I {english} every {en} at 1 pm",
            f"{verb} alle 13 {article} {it}",
            f"Every {en} I {english} at 1 pm",
            f"I {english} at 13:00 on {en}s",
        ):
            value = habits.statement(text)
            assert value, text
            assert value.condition == en, text
            assert value.minute == 780, text
            if en != "friday":
                assert habits.statement_v1(text) is None
        for query in (f"A che ora {verb} {article} {it}?", f"When do I {english} on {en}s?"):
            found = habits.recall(query)
            assert found
            assert found.condition == en
        for single in (
            f"{it} {verb} alle 13",
            f"I {english} at 1 pm on {en}",
            f"Every {en} I {english} at 1",
            f"Every {en} I {english} at 13:00 every day",
            f"Ogni giorno {verb} alle 13 {article} {it}",
            f"Ogni {it} {verb} alle 13 a casa",
        ):
            assert habits.statement(single) is None


@pytest.mark.parametrize(
    "title",
    [
        "Kayak unless it rains",
        "Arrampicata purché sia aperto",
        "Prove eccetto festivi",
        "Lettura se possibile",
    ],
)
def test_scoped_subject_cannot_be_saved_as_unconditional_preference(title: str) -> None:
    claim = f"Ricordati che per {title} preferisco 45 minuti"
    assert not anchored(source(claim))
    assert not ActivityClaim.from_source(source(f"Dimentica {title}"))
    assert not ActivityClaim.from_source(source(claim))
    assert not period_revision(f"Per {title} non preferisco più la sera")
    assert not paired(
        f"{claim}; Crea evento Festa domani alle 10 per 30 minuti", START, "Europe/Rome"
    )


@pytest.mark.parametrize(
    ("directive", "veto", "join"),
    [
        (
            "Crea evento Laboratorio domani alle 14 per 75 minuti",
            "Non memorizzare questa preferenza",
            ", ma ",
        ),
        ("Sposta la revisione a giovedì", "non salvare nulla in memoria", " e "),
        ("Simula una settimana", "Non registrare le preferenze", "; "),
        (
            "Create event Research tomorrow at 9 for 17 minutes",
            "Don\u2019t store my preferences",
            ", but ",
        ),
        ("Schedule repairs", "do not save any preferences", ". "),
        ("Plan this evening", "without recording this preference", " "),
        ("Pianifica domani", "senza salvare le mie preferenze", " "),
    ],
)
def test_local_memory_veto_separates_only_whole_clauses(
    directive: str, veto: str, join: str
) -> None:
    from dante.modules.intelligence.application.turn_policy import memory_exclusion

    assert memory_exclusion(directive) is None
    assert memory_exclusion(directive + join + veto + ".") == directive
    assert memory_exclusion(veto + ": " + directive) == directive
    assert memory_exclusion(veto) == ""
    assert memory_exclusion(directive + join + veto.replace(" ", " \t ")) == directive
    for sep in (".\n", ";\r\n", ".\nAlso, ", ".\r\nInoltre, "):
        assert memory_exclusion(directive + sep + veto) == directive
        assert memory_exclusion(veto + sep + directive) == directive
    for sep in ("\n", "\r", "\r\n", ".\r", "\nsolo se ", "\nunless "):
        assert memory_exclusion(directive + sep + veto) == ""
        assert memory_exclusion(veto + sep + directive) == ""
    assert memory_exclusion(directive + ".\n" + veto.replace(" ", "\n", 1)) == ""
    assert memory_exclusion("«" + directive + join + veto + "»") == ""
    assert memory_exclusion(directive + join + veto + "?") == ""
    assert memory_exclusion(directive + join + veto + ". " + veto) == ""
    for conditional in (" solo se ", " only if ", " unless "):
        assert memory_exclusion(directive + conditional + veto) == ""
        assert memory_exclusion(directive + conditional + ", " + veto) == ""


@pytest.mark.parametrize(
    ("text", "quantity"),
    [
        ("Per Origami preferisco 27 minuti", 27),
        ("Remember that for Cycling I prefer 55 minutes", 55),
    ],
)
def test_duration_requires_the_exact_direct_activity_declaration(text: str, quantity: int) -> None:
    from dante.modules.memory import contributions as c

    s = source(text)
    scope = c.Scope(s.owner, uuid7(), 1, uuid7())
    turn = c.Chat(uuid7(), s, uuid7())
    contribution = c.chat(scope, turn)
    assert contribution
    assert contribution.family == "PK.F05"
    assert contribution.amount == timedelta(minutes=quantity)
    assert contribution.maximum is c.Use.OWNER_REVIEW
    assert c.practice(scope, (contribution,)) == ()
    assert c.chat(scope, replace(turn, activity=None)) is None
    assert c.chat(replace(scope, account=uuid7()), turn) is None
    assert c.chat(scope, replace(turn, source=replace(s, revision=s.revision + 1))) is None
    for invalid in (source(text, external=True), source("«" + text + "»"), source(text + "?")):
        assert c.chat(replace(scope, account=invalid.owner), replace(turn, source=invalid)) is None
    for changed in (replace(scope, generation=2), replace(scope, work=uuid7())):
        with pytest.raises(PermissionError):
            c.practice(changed, (contribution,))


def test_external_field_is_versioned_scoped_and_never_licenses_personal_writes() -> None:
    from dante.modules.memory import contributions as c

    scope = c.Scope(uuid7(), uuid7(), 4, uuid7())
    column = c.Field(uuid7(), uuid7(), uuid7(), c.Stage.PERFORMED, "seconds")
    grant = admitted(scope, frozenset({column}), c.Purpose.DURATION)
    key = c.SampleKey(uuid7(), uuid7(), uuid7(), uuid7(), uuid7())
    sample = c.Sample(column, key, scope.person, scope.person, 95)

    def current(issued: c.ToolGrant, field: c.Field, requested: c.SampleKey) -> bool:
        return (issued, field, requested) == (grant, column, key)

    def denied(bound: c.Scope, definition: c.Field) -> c.Sample:
        raise AssertionError("unauthorized producer access")

    for purpose in c.Purpose:
        if purpose is not c.Purpose.DURATION:
            assert (
                c.tool(
                    scope,
                    column,
                    denied,
                    grant=replace(grant, purpose=purpose),
                    expected=key,
                    current=lambda *_: pytest.fail("unrelated grant"),
                )
                is None
            )
    (declared,) = grant.policy.inputs
    for family in c.Family:
        if family is c.Family.PRACTICE:
            continue
        unrelated = replace(grant.policy, inputs=frozenset({replace(declared, family=family)}))
        assert (
            c.tool(
                scope,
                column,
                denied,
                grant=replace(grant, policy=unrelated),
                expected=key,
                current=lambda *_: pytest.fail("unrelated family"),
            )
            is None
        )
    with pytest.raises(ValueError, match="ambiguous"):
        replace(grant, fields=frozenset({column, replace(column, unit="minutes")}))
    for other_scope in (
        replace(scope, generation=5),
        replace(scope, person=uuid7()),
        replace(scope, work=uuid7()),
        replace(scope, account=uuid7()),
    ):
        assert (
            c.tool(other_scope, column, denied, expected=key, current=current, grant=grant) is None
        )
    assert (
        c.tool(
            scope,
            column,
            denied,
            expected=key,
            current=current,
            grant=admitted(scope, frozenset(), c.Purpose.DURATION),
        )
        is None
    )
    for field in (
        replace(column, field=uuid7()),
        replace(column, version=uuid7()),
        replace(column, stage=c.Stage.PLAN),
    ):
        assert c.tool(scope, field, denied, expected=key, current=current, grant=grant) is None
    for field in (replace(column, unit="untyped"), replace(column, stage=c.Stage.PREFERENCE)):
        assert (
            c.tool(
                scope,
                field,
                denied,
                expected=key,
                current=current,
                grant=admitted(scope, frozenset({field}), c.Purpose.DURATION),
            )
            is None
        )

    def collect(value: c.Sample | None) -> c.Duration | None:
        return c.tool(
            scope,
            column,
            lambda bound, definition: value,
            expected=key,
            current=current,
            grant=grant,
        )

    for wrong in (
        None,
        *(
            replace(sample, key=replace(key, **{k: uuid7()}))
            for k in ("incarnation", "slot", "execution", "row", "revision")
        ),
        replace(sample, value=-1),
        replace(sample, value=2**80),
        replace(sample, author=uuid7()),
        replace(sample, subject=uuid7()),
        replace(sample, definition=replace(column, stage=c.Stage.PLAN)),
    ):
        assert collect(wrong) is None
    evidence = collect(sample)
    assert evidence
    assert evidence.maximum is c.Use.TASK
    assert evidence.amount == timedelta(seconds=95)
    assert not c.practice(scope, (evidence,))
    assert c.distinct(scope, (evidence, evidence)) == (evidence,)
    assert (
        c.tool(scope, column, denied, grant=grant, expected=key, current=lambda *_: False) is None
    )
    valid = iter([True, False])
    assert (
        c.tool(
            scope,
            column,
            lambda *_: sample,
            grant=grant,
            expected=key,
            current=lambda *_: next(valid),
        )
        is None
    )
    for new in (
        replace(key, revision=uuid7()),
        replace(key, incarnation=uuid7()),
        replace(key, slot=uuid7()),
        replace(key, execution=uuid7()),
    ):
        changed = c.tool(
            scope,
            column,
            lambda *_, k=new: replace(sample, key=k),
            grant=grant,
            expected=new,
            current=lambda *_: True,
        )
        assert changed
        if new.revision != key.revision:
            with pytest.raises(ValueError, match="conflicting"):
                c.distinct(scope, (evidence, changed))
        else:
            assert len(c.distinct(scope, (evidence, changed))) == 2
    other = replace(column, tool=uuid7())
    independent = c.tool(
        scope,
        other,
        lambda *_: replace(sample, definition=other),
        grant=admitted(scope, frozenset({other}), c.Purpose.DURATION),
        expected=key,
        current=lambda *_: True,
    )
    assert independent
    assert len(c.distinct(scope, (evidence, independent))) == 2


@pytest.mark.parametrize(
    ("it", "en", "offset"),
    [
        ("lunedì", "Monday", 7),
        ("martedì", "Tuesday", 1),
        ("mercoledì", "Wednesday", 2),
        ("giovedì", "Thursday", 3),
        ("venerdì", "Friday", 4),
        ("sabato", "Saturday", 5),
        ("domenica", "Sunday", 6),
        ("oggi", "today", 0),
        ("domani", "tomorrow", 1),
        ("dopodomani", "2027-03-24", 2),
    ],
)
def test_series_slot_matches_calendar_days_in_both_languages(it: str, en: str, offset: int) -> None:
    from dante.modules.chat.series_suggestion import recognize

    first = recognize(source(f"Quando potrei aggiungere una sessione della serie Teatro {it}?"))
    second = recognize(
        source(
            f"When can I schedule another occurrence of the recurring event Arcade on {en} for 31 minutes?"
        )
    )
    assert first
    assert second
    assert first.day == second.day == (START + DAY * offset).date()
    assert first.subject.title == "teatro"
    assert first.minutes is None
    assert second.subject.kind == "event"
    assert second.minutes == 31


def test_series_detail_cannot_replace_the_scope_day_or_duration() -> None:
    from dante.modules.chat.series_suggestion import recognize

    question = "Quando posso aggiungere una sessione da 60 minuti della routine Yoga iniziata il 2027-03-11 domani?"
    initial = recognize(source(question))
    assert initial
    assert initial.minutes == 60
    assert initial.subject.start
    assert initial.subject.start.isoformat() == "2027-03-11"
    assert recognize(source(question, external=True)) is None
    assert recognize(source("25 minuti"), question) is None
    opened = "When can I add another session of the series Yoga tomorrow?"
    assert recognize(source("60 minutes"), opened, ("the routine", "2027-03-11")) == initial
    assert recognize(source("60 minutes"), opened, ("the routine", "the recurring event")) is None
    assert recognize(source("60 minutes"), opened, ("2027-03-11", "2027-03-13")) is None
    assert recognize(source("l'evento ricorrente"), question) is None
    assert recognize(source("routine dal 2027-04-04"), question) is None
    assert recognize(source("routine iniziata il 2027-03-11"), question) == initial
    for invalid in ("2027-02-31", "2026-03-11", "domani per 17 minuti"):
        assert recognize(source(question.replace("domani", invalid))) is None
    for value in (0, 1441):
        assert recognize(source(question.replace("60", str(value)))) is None


@pytest.mark.parametrize(("month", "day", "start", "end"), [(3, 28, 1, 3), (10, 31, 2, 2)])
def test_series_duration_is_elapsed_time_across_both_clock_transitions(
    month: int, day: int, start: int, end: int
) -> None:
    from zoneinfo import ZoneInfo

    from dante.modules.chat.series_suggestion import Request, select_slot
    from dante.modules.memory.admission import SeriesName

    zone = ZoneInfo("Europe/Rome")
    left = datetime(2027, month, day, 0, 30, tzinfo=UTC)
    right = left + timedelta(hours=1)
    query = Request(SeriesName("art"), left.date(), 60)
    exact = select_slot(((left, right),), [], query, START, zone)
    assert exact
    assert exact.start == left
    assert exact.end == right
    assert exact.start.astimezone(zone).hour == start
    assert exact.end.astimezone(zone).hour == end
    assert select_slot(((left + timedelta(seconds=1), right),), [], query, START, zone) is None


def test_series_period_is_a_soft_start_preference_while_duration_must_fit() -> None:
    from zoneinfo import ZoneInfo

    from dante.modules.chat.series_suggestion import Request, select_slot
    from dante.modules.memory.admission import SeriesName

    zone = ZoneInfo("Europe/Rome")
    late = START + timedelta(hours=7)
    query = Request(SeriesName("choir"), START.date(), None)
    rows = [
        Rule(
            weekly=False,
            dimension="minutes",
            minutes=45,
            since_at=START,
            confirmed_at=START,
            generation=1,
            disposition="SET",
        ),
        Rule(
            weekly=False,
            dimension="period",
            period="evening",
            since_at=START,
            confirmed_at=START,
            generation=1,
            disposition="SET",
        ),
    ]
    free = ((START, START + timedelta(hours=1)), (late, late + timedelta(minutes=44)))
    earlier = select_slot(free, rows, query, START, zone)
    assert earlier
    assert earlier.start == START
    later = select_slot(free, rows, replace(query, minutes=44), START, zone)
    assert later
    assert later.start == late
    rows.append(
        Rule(
            weekly=True,
            dimension="period",
            since_at=late,
            ends_at=late + DAY,
            confirmed_at=START,
            generation=2,
            disposition="MASK",
        )
    )
    masked = select_slot(free, rows, replace(query, minutes=44), START, zone)
    assert masked
    assert masked.start == START


@pytest.mark.parametrize(
    ("zone", "stamp"),
    [
        ("Europe/Rome", "2027-10-31T02:25"),
        ("America/New_York", "2027-11-07T01:15"),
        ("Australia/Lord_Howe", "2027-04-04T01:40"),
    ],
)
def test_repeated_clock_is_two_different_effective_and_knowledge_instants(
    zone: str, stamp: str
) -> None:
    from zoneinfo import ZoneInfo

    from dante.modules.memory.rules import exclusions, upcoming

    a = datetime.fromisoformat(stamp).replace(tzinfo=ZoneInfo(zone))
    b = a.replace(fold=1)
    first, second = a.astimezone(UTC), b.astimezone(UTC)
    assert first < second
    begin, end = first - DAY, second + DAY

    def planned(t: datetime, version: int) -> Rule:
        return Rule(
            weekly=False,
            dimension="minutes",
            generation=version,
            disposition="SET",
            minutes=10 * version,
            since_at=t,
            confirmed_at=begin,
        )

    one, two = planned(a, 1), planned(b, 2)
    back = planned(a, 3)
    back.confirmed_at = b
    ban = Rule(
        weekly=False,
        dimension="exclude_evening",
        generation=4,
        disposition="EXCLUDE",
        period="evening",
        since_at=b,
        confirmed_at=b,
    )
    assert upcoming([two, one], begin) == [one, two]
    assert upcoming([two, one], a) == [two]
    assert not exclusions([ban], a, b)
    assert not exclusions([ban], b, a)
    assert exclusions([ban], b, b) == {"evening": ban}
    for rows in ([back, two, one], [one, two, back]):
        assert resolve(rows, a, a).minutes is one
        assert resolve(rows, b, a).minutes is two
        assert resolve(rows, a, b).minutes is back
        assert segments(rows, a, b, a) == [(first, second, resolve(rows, first, first))]
        assert [(x, y, r.minutes) for x, y, r in segments(rows, begin, end, a)] == [
            (begin, first, None),
            (first, second, one),
            (second, end, two),
        ]
    with pytest.raises(ValueError, match="unresolved_instant"):
        resolve([one], a.replace(tzinfo=None), b)


def test_segments_agree_with_point_reads_across_overrides_and_long_histories() -> None:
    step = timedelta(minutes=1)
    rows = [
        Rule(
            weekly=i % 4 == 0,
            dimension="minutes",
            disposition="SET",
            minutes=10 + i % 60,
            generation=i + 1,
            since_at=START + i * step,
            confirmed_at=START + (i * 3 % 97) * step,
            ends_at=START + (i + 2) * step if i % 4 == 0 else None,
        )
        for i in range(160)
    ]
    for known in (START, START + 43 * step, START + DAY):
        pieces = segments(rows[::-1], START, START + 170 * step, known)
        assert pieces[0][0] == START
        assert pieces[-1][1] == START + 170 * step
        edge = START
        for left, right, value in pieces:
            assert edge == left
            while edge < right:
                assert value == resolve(rows, edge, known)
                edge += step


@pytest.mark.parametrize("kind", [None, "routine", "event"])
@pytest.mark.parametrize(
    "text",
    [
        "Per Coro preferisco 45 minuti la sera. Questa settimana però preferisco la mattina.",
        "Remember that for Cycling I prefer 55 minutes in the evening. This week I prefer mornings.",
        "Per Ceramica preferisco nel pomeriggio",
        "For Reading I prefer mornings",
    ],
)
def test_preference_seals_each_dimension_and_the_resolved_subject(
    text: str, kind: SeriesKind | None
) -> None:
    from dante.modules.memory import contributions as c

    t = source(text)
    scope = c.Scope(t.owner, uuid7(), 2, uuid7())
    turn = c.Chat(uuid7(), t, uuid7(), kind)
    chosen = c.preference(scope, turn)
    assert chosen
    assert chosen.family == "PK.F05"
    assert chosen.basis.root == (t.branch, turn.turn, t.request)
    assert chosen.basis.zone == t.zone
    assert chosen.basis.accepted == t.accepted
    assert len(chosen.basis.segments) == len(t.segments)
    assert text not in repr(chosen) + repr(chosen.basis)
    command = MemoryChange(
        request=scope.work,
        target=turn.activity,
        expected=uuid7(),
        series=kind,
        action="EDIT",
        changes=chosen.claim.fields,
        week_end=chosen.claim.week_end,
        zone=t.zone,
    )
    assert chosen.permits(command)
    for change in (
        {"request": uuid7()},
        {"target": uuid7()},
        {"series": "event" if kind != "event" else "routine"},
        {"zone": "Europe/London"},
        {"changes": command.changes[:-1]},
        {"current_since": t.accepted},
        {
            "changes": tuple(
                f.model_copy(
                    update={"period": "afternoon" if f.period != "afternoon" else "morning"}
                )
                if f.period
                else f
                for f in command.changes
            )
        },
    ):
        assert not chosen.permits(command.model_copy(update=change))
    if chosen.claim.week_end:
        assert len(chosen.claim.fields) == 3
        assert not chosen.permits(
            command.model_copy(update={"week_end": chosen.claim.week_end + timedelta(days=7)})
        )
    assert not c.preference(replace(scope, account=uuid7()), turn)
    assert not c.habit(scope, turn)
    for bad in (
        replace(t.segments[0], start=1),
        replace(t.segments[0], ref="other"),
        replace(t.segments[0], revision=3),
    ):
        assert (
            c.preference(scope, replace(turn, source=replace(t, segments=(bad, *t.segments[1:]))))
            is None
        )


@pytest.mark.parametrize(
    "text",
    [
        "Il martedì mi alzo alle 9",
        "At home I have lunch at 12",
        "Di solito faccio colazione alle 8",
    ],
)
def test_habit_requires_own_direct_text_and_keeps_context(text: str) -> None:
    from dante.modules.memory import contributions as c

    t = source(text)
    scope = c.Scope(t.owner, uuid7(), 2, uuid7())
    turn = c.Chat(uuid7(), t)
    chosen = c.habit(scope, turn)
    assert chosen
    assert chosen.family == "PK.F06"
    assert chosen.declarations.values == (habits.statement(text),)
    assert chosen.basis.root == (t.branch, turn.turn, t.request)
    assert text not in repr(chosen) + repr(chosen.basis)
    assert not c.preference(scope, turn)
    assert not c.habit(scope, replace(turn, activity=uuid7()))
    assert not c.habit(replace(scope, account=uuid7()), turn)
    for invalid in (
        source(text + "?"),
        source("«" + text + "»"),
        source(text, external=True),
        source("What if " + text),
        source("Faccio colazione alle 8"),
        replace(t, revision=t.revision + 1),
    ):
        assert c.habit(replace(scope, account=invalid.owner), replace(turn, source=invalid)) is None


@pytest.mark.parametrize("zone", ["UTC", "Asia/Kathmandu", "America/St_Johns"])
@pytest.mark.parametrize("band", ["morning", "afternoon", "evening"])
@pytest.mark.parametrize("weekly", [True, False])
def test_slot_reason_requires_a_different_feasible_start_without_the_period(
    zone: str, band: Period, weekly: bool
) -> None:
    from zoneinfo import ZoneInfo

    from dante.modules.chat.series_suggestion import Request, selection
    from dante.modules.memory.admission import SeriesName

    local = ZoneInfo(zone)
    midnight = datetime(2028, 2, 29, tzinfo=local).astimezone(UTC)
    preferred = midnight + timedelta(minutes=BANDS[band][0])
    request = Request(SeriesName("Test"), midnight.astimezone(local).date(), 37)
    length = timedelta(minutes=37)
    before = preferred - timedelta(hours=2)
    rule = Rule(
        weekly=weekly,
        dimension="period",
        period=band,
        since_at=START,
        confirmed_at=START,
        generation=2,
        disposition="SET",
    )
    for earlier, later in ((True, True), (False, True), (True, False), (False, False)):
        free = tuple(
            (start, start + length) for start, ok in ((before, earlier), (preferred, later)) if ok
        )
        chosen, used = selection(free, [rule], request, START, local)
        neutral, neutral_used = selection(free, [], request, START, local)
        assert not neutral_used
        assert used is (earlier and later)
        assert used == (chosen != neutral)
        if earlier or later:
            assert chosen
            assert chosen.start == (preferred if later else before)
        else:
            assert chosen is None


@pytest.mark.parametrize(
    "message",
    [
        "Perché?",
        "Come mai hai proposto quest\u2019orario?",
        "Perché proprio questa fascia?",
        "Perche hai scelto quell'ora?",
        "Why?",
        "Why did you suggest that slot?",
        "Why this time?",
        "Why did you pick that time slot?",
        "Why this time band?",
    ],
)
def test_only_a_standalone_reason_question_can_request_the_previous_proof(message: str) -> None:
    from dante.modules.chat.series_reason import requested

    assert requested(message)
    for extra in (" Cambialo.", " for Alex?", " per domani?", " And move it to 7"):
        assert not requested(message.rstrip("?") + extra)
    assert not requested(f"“{message}”")


@pytest.mark.parametrize(
    ("prefix", "time", "duration"),
    [
        ("Per Liuteria la mia preferenza è", "la mattina", "37 minuti"),
        ("Per Liuteria preferisco", "nel pomeriggio", "mezz\u2019ora"),
        ("For Liuteria I prefer", "afternoons", "37 minutes"),
        ("For Liuteria my preference is", "in the evening", "half an hour"),
    ],
)
@pytest.mark.parametrize("reverse", [True, False])
def test_preference_order_retains_exact_fields_and_source(
    prefix: str, time: str, duration: str, reverse: bool
) -> None:
    it = prefix.startswith("Per")
    join = " per " if it else " for "
    fields = time + join + duration if reverse else duration + " " + time
    text = f"{prefix} {fields}"
    intake = source(text)
    profile = anchored(intake)
    assert profile
    assert {a.role: a.quote for a in profile.claims[0].anchors} == {
        "target": "Liuteria",
        "duration": duration,
        "period": time,
        "attitude": prefix.split("Liuteria ")[1],
    }
    assert ActivityClaim.from_source(intake)
    for extra in (
        "?",
        " se posso",
        " only if free",
        " o 35 minuti",
        " and evenings",
        ". Non salvare",
    ):
        assert not ActivityClaim.from_source(source(text + extra))
    assert not ActivityClaim.from_source(source(text, external=True))


def test_source_envelope_rejects_moved_or_renumbered_fragments() -> None:
    turn = source("Per Scultura preferisco 47 minuti. Questa settimana preferisco la mattina.")
    first, second = turn.segments
    assert ActivityClaim.from_source(turn)
    for changed in (
        replace(second, start=0),
        replace(second, ref="z"),
        replace(second, revision=1),
    ):
        malformed = replace(turn, segments=(first, changed))
        assert not anchored(malformed)
        assert not ActivityClaim.from_source(malformed)
    single = source("Dimentica Scultura")
    assert not ActivityClaim.from_source(
        replace(single, segments=(replace(single.segments[0], start=1),))
    )


@pytest.mark.parametrize("reverse", [False, True])
def test_inventory_uses_the_same_visible_revisions_as_the_decision(reverse: bool) -> None:
    from dante.modules.memory.rules import snapshot

    def rule(
        generation: int,
        dimension: str,
        kind: str,
        *,
        days: int = 0,
        weekly: bool = False,
        minutes: int | None = None,
        period: str | None = None,
    ) -> Rule:
        return Rule(
            generation=generation,
            dimension=dimension,
            disposition=kind,
            weekly=weekly,
            minutes=minutes,
            period=period,
            confirmed_at=START,
            since_at=START + days * DAY,
            ends_at=START + 4 * DAY if weekly else None,
        )

    history = [
        rule(1, "minutes", "SET", minutes=40),
        rule(2, "period", "SET", period="evening"),
        rule(3, "period", "SET", weekly=True, period="afternoon"),
        rule(4, "minutes", "MASK", weekly=True),
        rule(5, "minutes", "SET", days=5, minutes=60),
        rule(6, "minutes", "SET", days=5, minutes=35),
        rule(7, "exclude_evening", "EXCLUDE", period="evening"),
    ]
    if reverse:
        history.reverse()
    for days, expected, values in (
        (0, [4, 1, 6, 3, 2], (None, "afternoon")),
        (4, [1, 6, 2], (40, None)),
        (5, [6, 2], (35, None)),
    ):
        now = START + days * DAY
        view = snapshot(history, now)
        assert [f.generation for f in view.fields] == expected
        assert view.effective == resolve(history, now, now)
        assert view.effective.values == values
        assert [f.generation for f in view.excluded.values()] == [7]
    assert not snapshot(history, START - DAY).fields


@pytest.mark.parametrize(
    ("verb", "english", "habit"),
    [
        ("mi alzo", "get up", "rise"),
        ("mi sveglio", "wake up", "wake"),
        ("faccio colazione", "have breakfast", "breakfast"),
        ("pranzo", "have lunch", "lunch"),
        ("ceno", "have dinner", "dinner"),
        ("vado a letto", "go to bed", "bedtime"),
    ],
)
def test_time_first_declarations_and_context_first_questions(
    verb: str, english: str, habit: str
) -> None:
    for day, italian in habits.WEEKDAYS.items():
        for text in (
            f"Ogni {italian} alle 13:15 {verb}",
            f"Every {day} at 1:15 pm I {english}",
            f"Alle 13:15 {verb} ogni {italian}",
            f"At 13:15 I {english} every {day}",
        ):
            parsed = habits.statement(text)
            assert parsed
            assert (parsed.habit, parsed.condition, parsed.minute) == (habit, day, 795)
            assert not habits.statement_v1(text)
            for extra in ("?", " se sono libero", " only if free", " e alle 17:00"):
                assert not habits.statement(text + extra)
        for query in (f"Ogni {italian}, a che ora {verb}?", f"Every {day}, when do I {english}?"):
            found = habits.recall(query)
            assert found
            assert (found.habit, found.condition) == (habit, day)
        for single in (
            f"{italian} alle 13:15 {verb}",
            f"On {day} at 13:15 I {english}",
            f"Ogni {italian} alle 13:15 {verb} a casa",
            f"Every {day} at 1 I {english}",
        ):
            assert habits.statement(single) is None


@pytest.mark.parametrize(
    ("it", "en", "kind"),
    [
        ("mi alzo", "get up", "rise"),
        ("mi sveglio", "wake up", "wake"),
        ("faccio colazione", "have breakfast", "breakfast"),
        ("pranzo", "have lunch", "lunch"),
        ("ceno", "have dinner", "dinner"),
        ("vado a letto", "go to bed", "bedtime"),
    ],
)
def test_compound_habit_preserves_every_original_span(it: str, en: str, kind: str) -> None:
    for day, italian in habits.WEEKDAYS.items():
        for parts, joiner in [
            (
                [
                    f"Ogni {italian}, alle 00.05 {it}",
                    f"A casa {it} alle 23:59",
                    f"In ufficio {it} alle 13",
                ],
                " e ",
            ),
            (
                [
                    f"Every {day} at 12:05 am I {en}",
                    f"At home I {en} at 11:59 pm",
                    f"At the office I {en} at 1 pm",
                ],
                " and ",
            ),
        ]:
            for delimiter in (joiner, ", ", "; ", ". ", "\n"):
                original = "  " + delimiter.join(parts) + ". "
                parsed = habits.bundle(original)
                assert parsed
                assert not parsed.conflict
                assert [original[item.start : item.end] for item in parsed.items] == parts
                assert [
                    (x.value.habit, x.value.condition, x.value.minute) for x in parsed.items
                ] == [(kind, day, 5), (kind, "home", 1439), (kind, "office", 780)]
                assert not habits.statement_v1(original)


@pytest.mark.parametrize(
    "extra",
    [
        "a casa mi sveglio alle 7 se posso",
        "mi alzo alle 7",
        "oggi ceno alle 20",
        "martedì pranzo alle 13",
        "I usually eat lunch at 1",
        "non salvare questo",
        "«A casa mi sveglio alle 7»",
        "in ufficio ceno alle 20?",
        "mia sorella pranza alle 14",
        "ogni venerdì pranzo alle 25",
        "in ufficio non pranzo alle 12",
    ],
)
def test_compound_habit_never_accepts_an_unresolved_tail(extra: str) -> None:
    text = "Ogni domenica mi alzo alle 8 e " + extra
    assert not habits.bundle(text)


def test_compound_habit_conflicts_are_order_independent() -> None:
    a = "in ufficio pranzo alle 13, a casa dipende"
    for b in ("a casa pranzo alle 14", "in ufficio pranzo alle 12"):
        for first, second in ((a, b), (b, a)):
            parsed = habits.bundle(first + "; " + second)
            assert parsed
            assert parsed.conflict
    repeated = habits.bundle("A casa pranzo alle 13 e a casa alle 13:00 pranzo")
    assert repeated
    assert not repeated.conflict
    assert len(repeated.items) == 2
    assert len(repeated.values) == 1


def test_compound_habit_full_scope_and_source_integrity() -> None:
    from dante.modules.memory import contributions as c

    first = "Ogni domenica, alle 7, mi alzo"
    second = "Di solito, alle 8, faccio colazione"
    for text in (first + " e " + second, second + ", " + first):
        t = source(text)
        scope = c.Scope(t.owner, uuid7(), 2, uuid7())
        turn = c.Chat(uuid7(), t)
        proposal = c.habit(scope, turn)
        assert proposal
        assert {it.value.condition for it in proposal.declarations.items} == {"sunday", "usual"}
        assert proposal.basis.revision == t.revision
        assert not c.habit(scope, replace(turn, source=replace(t, revision=t.revision + 1)))
        assert not c.habit(replace(scope, account=uuid7()), turn)
        assert not c.habit(
            scope, replace(turn, source=replace(t, segments=(replace(t.segments[0], start=2),)))
        )
        assert text not in repr(proposal)
    assert not habits.bundle("Mi alzo alle 7 e mi sveglio alle 6 ogni domenica")
    for extra in (
        " Non salvare questo.",
        " «Di solito mi sveglio alle 6»",
        " For example, I get up at 8 am",
    ):
        assert not habits.bundle(first + "." + extra)


@pytest.mark.parametrize(
    ("base", "weekly", "minutes", "period"),
    [
        ("Per Danza preferisco 45 minuti la sera", "Questa settimana preferisco 1 min", 1, None),
        (
            "For A2 I prefer evenings for 45 minutes",
            "This week I prefer half an hour in the afternoon",
            30,
            "afternoon",
        ),
        (
            "Per Teatro preferisco la sera per 45 minuti",
            "Questa settimana però preferisco la mattina per un\u2019ora",
            60,
            "morning",
        ),
        (
            "For Vela I prefer 45 minutes in the evening",
            "This week however I prefer mornings for 1440 minutes",
            1440,
            "morning",
        ),
    ],
)
def test_weekly_overrides_are_atomic_across_dimensions(
    base: str, weekly: str, minutes: int, period: str | None
) -> None:
    turn = source(f"{base}. {weekly}.")
    claim = ActivityClaim.from_source(turn)
    assert claim
    assert claim.week_end == expiry(START, "Europe/Rome")
    expected = {(False, "minutes"): 45, (False, "period"): "evening", (True, "minutes"): minutes}
    if period:
        expected[True, "period"] = period
    assert {(f.weekly, f.dimension): f.minutes or f.period for f in claim.fields} == expected
    profile = anchored(turn)
    assert profile
    assert profile.grounded(turn)
    assert {a.role for a in profile.claims[1].anchors} == {"validity", "attitude", "duration"} | (
        {"period"} if period else set()
    )
    cmd = MemoryChange(
        request=uuid7(),
        action="EDIT",
        target=uuid7(),
        expected=uuid7(),
        changes=claim.fields,
        week_end=claim.week_end,
        zone=turn.zone,
    )
    assert claim.permits(cmd)
    for n in range(len(claim.fields)):
        assert not claim.permits(
            cmd.model_copy(update={"changes": claim.fields[:n] + claim.fields[n + 1 :]})
        )
    for suffix in (" se possibile", " unless late", ". Forget it", " domani", " for 20 minutes"):
        assert not ActivityClaim.from_source(source(f"{base}. {weekly}{suffix}"))


@pytest.mark.parametrize(
    ("text", "minutes"),
    [
        ("Da lunedì preferisco studiare Canto per 30 minuti", 30),
        ("Da lunedì preferisco fare Canto per un minuto", 1),
        ("From Monday I prefer doing Canto for half an hour", 30),
        ("From Monday I prefer studying Canto for sessions of 42 minutes", 42),
    ],
)
def test_future_clarification_only_changes_the_named_subject(text: str, minutes: int) -> None:
    from dante.modules.memory.admission import clarified_declaration

    original = ActivityClaim.from_source(source(text))
    assert original
    assert original.fields[0].minutes == minutes
    assert original.scheduled_for == expiry(START, "Europe/Rome")
    for detail, title in (
        ("l'attività", "the activity canto"),
        ("routine", "routine canto"),
        ("the recurring event", "recurring event canto"),
    ):
        selected = clarified_declaration(text, detail)
        assert selected == text.casefold().replace("canto", title)
        assert ActivityClaim.from_source(source(selected)) == replace(original, title=title)
    for detail in (
        "the activity from tomorrow",
        "routine for 10 minutes",
        "routine?",
        "il 2027-03-25",
    ):
        assert not clarified_declaration(text, detail)


def test_two_durations_never_become_a_single_measurement() -> None:
    from dante.modules.memory import contributions as c

    s = source("For Printmaking I prefer 40 minutes. This week I prefer 20 minutes.")
    scope = c.Scope(s.owner, uuid7(), 1, uuid7())
    turn = c.Chat(uuid7(), s, uuid7())
    proposal = c.preference(scope, turn)
    assert proposal
    assert [(f.weekly, f.minutes) for f in proposal.claim.fields] == [(False, 40), (True, 20)]
    assert c.chat(scope, turn) is None


@pytest.mark.parametrize(
    ("it", "en", "kind"),
    [
        ("mi alzo", "get up", "rise"),
        ("mi sveglio", "wake up", "wake"),
        ("faccio colazione", "have breakfast", "breakfast"),
        ("pranzo", "have lunch", "lunch"),
        ("ceno", "have dinner", "dinner"),
        ("vado a letto", "go to bed", "bedtime"),
    ],
)
def test_time_roles_compose_without_changing_their_scope(it: str, en: str, kind: str) -> None:
    from itertools import permutations

    for key, italian, english in [
        ("home", "a casa", "at home"),
        ("office", "in ufficio", "at the office"),
        *((day, f"ogni {label}", f"every {day}") for day, label in habits.WEEKDAYS.items()),
    ]:
        for verb, clock, where, prefix in (
            (it, "alle 13:06", italian, "Ricordati che"),
            ("I " + en, "at 1:06pm", english, "Remember that"),
        ):
            for words in permutations([verb, clock, where]):
                raw = "  " + prefix + "  " + "   ".join(words) + ". "
                parsed = habits.bundle(raw)
                assert parsed, raw
                (clause,) = parsed.items
                assert (clause.value.habit, clause.value.condition, clause.value.minute) == (
                    kind,
                    key,
                    786,
                )
                assert [raw[span.start : span.end] for span in clause.parts] == [prefix, *words]
                tail = "Anzi, alle 08:02" if verb == it else "Actually, at 8:02 am"
                amended = raw + tail
                corrected = habits.bundle(amended)
                assert corrected, amended
                assert corrected.correction, amended
                assert corrected.correction.antecedent == 0
                assert corrected.items == parsed.items
                assert corrected.values == (replace(clause.value, minute=482),)
                assert [amended[p.start : p.end] for p in corrected.correction.parts] == tail.split(
                    ", "
                )
                assert not habits.statement_v1(raw)
                assert habits.contains_time_claim(
                    "Forse, " + raw.strip().removesuffix(".") + " unless busy"
                )
                for extra in (
                    "?",
                    " se riesco",
                    " or at noon",
                    " every day" if key not in {"home", "office"} else " ogni lunedì",
                ):
                    assert not habits.bundle(raw.strip().removesuffix(".") + extra)
        for query in (
            f"Mi ricordi a che ora di solito {it} {italian}?",
            f"{english}, can you tell me what time I usually {en}?",
            f"Normally, what time do I {en} {english}?",
        ):
            result = habits.recall(query)
            assert result, query
            assert (result.habit, result.condition) == (kind, key)
            assert not habits.bundle(query)
        for invalid in (
            f"Credo che {italian} {it} alle 13:06",
            f"Record that she usually {en} {english} at 1:06pm",
            f"I might {en} at 1:06pm {english}",
            f"Ricordati che {italian} non {it} alle 13:06",
            f"Remember that I {en} {english} at 1:06pm unless I'm busy",
            f"Ricordati che oggi {it} alle 13:06",
            f"Every morning I {en} at 5:59am",
            f"{italian} {it} alle 18 alle 13:06",
            f"Non salvare: {it} {italian} alle 13:06",
        ):
            assert not habits.bundle(invalid)


@pytest.mark.parametrize(
    ("text", "minute"),
    [
        ("Quando sono in ufficio pranzo alle 13, a casa dipende", 780),
        ("Quando sono a casa mi alzo alle 07:25", 445),
        ("Normalmente, a casa, pranzo a mezzogiorno", 720),
        ("In ufficio di solito ceno a mezzanotte", 0),
        ("Every day I have lunch at noon", 720),
        ("At midnight I normally go to bed", 0),
        ("At home I usually wake up at 12:01am", 1),
        ("At home I usually wake up at 12:01pm", 721),
        ("Da ora in poi ogni giovedì mi alzo alle 06:35", 395),
        ("From now on, I get up at 9:17am on Sundays", 557),
    ],
)
def test_clock_words_retain_civil_time_and_reject_leftovers(text: str, minute: int) -> None:
    claim = habits.statement(text)
    assert claim, text
    assert claim.minute == minute
    for extra in ("?", " circa", " if free", " oppure alle 16", " e non ricordarlo"):
        assert not habits.statement(text + extra)


@pytest.mark.parametrize("english", [True, False])
def test_episode_roles_do_not_depend_on_the_order_of_purchase_goal_and_meal(english: bool) -> None:
    from itertools import permutations

    for subject in (
        ("restore a lamp", "try fencing", "paint")
        if english
        else ("restaurare una lampada", "fare scherma", "dipingere")
    ):
        for clock, minute in (
            (("at noon", 720), ("at 1:39 pm", 819))
            if english
            else (("a mezzogiorno", 720), ("alle 13.39", 819))
        ):
            goal = f"I want to {subject} today" if english else f"Vorrei {subject} oggi"
            meal = f"I have lunch {clock}" if english else f"Pranzo {clock}"
            purchase = "I bought a kite" if english else "Ho acquistato un aquilone"
            for order in permutations((goal, meal, purchase)):
                for sep in (", ", ". ", " and " if english else " e "):
                    text = sep.join(order)
                    assert narrative.plan(text, exclude_purchases=False) == narrative.DailyIntent(
                        minute, True, subject
                    ), text
                    assert narrative.plan(text, exclude_purchases=True) == narrative.DailyIntent(
                        minute, False, subject
                    )
                for extra in (
                    goal,
                    meal,
                    purchase,
                    "solo se posso",
                    "then save it",
                    "I feel tired",
                ):
                    assert not narrative.matches(", ".join((*order, extra)))
            today, want = ("Today", "I want to ") if english else ("Oggi", "Voglio ")
            assert narrative.plan(
                f"{today} {meal}, {want}{subject}", exclude_purchases=False
            ) == narrative.DailyIntent(minute, False, subject)


@pytest.mark.parametrize(
    "text",
    [
        "Oggi voglio correre, pranzo alle 12 e ho comprato un libro e lei pranza alle 14",
        "Today I want to paint, I have lunch at noon and I bought a canvas and she works",
        "Oggi vorrei correre, pranzo alle 12. Il documento dice che ho acquistato un libro",
        "Oggi voglio correre, pranzo alle 12. Ho comprato un libro e vorrei nuotare",
        "Today I want to I bought a kite, I eat at noon",
        "Pranzo alle 12, oggi vorrei ho comprato una bici",
        "Oggi pranzo alle 12, oggi voglio correre",
        "Today I have lunch at 13 pm, I want to draw",
        "I have lunch at noon, I want to sing, I bought paper",
        "Pranzo alle 12, vorrei nuotare oggi o domani",
        "Pranzo alle 12, oggi lei vuole leggere",
        "Oggi vorrei leggere, pranzo alle 12, ho comprato un libro e salva la cena",
    ],
)
def test_unresolved_episode_is_not_evidence(text: str) -> None:
    assert not narrative.matches(text)
    assert not narrative.plan(text, exclude_purchases=True)


def test_before_a_personal_time_keeps_context_action_and_boundary_independent() -> None:
    from dante.modules.chat.personal import recognize

    for habit, it, en in (
        ("wake", "di svegliarmi", "I wake up"),
        ("rise", "di alzarmi", "I get up"),
        ("breakfast", "di colazione", "breakfast"),
        ("lunch", "di pranzo", "lunch"),
        ("dinner", "di cena", "dinner"),
        ("bedtime", "di andare a letto", "I go to bed"),
    ):
        for place, loc, where in (
            ("home", "a casa", "at home"),
            ("office", "in ufficio", "at the office"),
        ):
            for context, request, subject in (
                (f"Domani sarò {loc}", f"Trovami un posto per disegnare prima {it}", "disegnare"),
                (f"Tomorrow I'll be {where}", f"Find time for drawing before {en}", "drawing"),
            ):
                for a, b in ((context, request), (request, context)):
                    recognized = recognize(f"{a}. {b}")
                    assert recognized
                    assert recognized.kind == "recall"
                    assert recognized.condition == place
                    assert recognized.habit == habit
                    assert recognized.activity == subject
    for text in (
        "Domani sarò in ufficio, vorrei leggere prima di cena o di pranzo",
        "Tomorrow I'll be at home, find time for reading before dinner if possible",
        "Lei sarà a casa domani. Vorrei correre prima di cena",
        "Domani sarò in ufficio. Vorrei leggere prima di cena. Sposta tutto",
        "Tomorrow I'll be at home, find time for painting before she goes to bed",
        "Domani sarò in ufficio, vorrei leggere prima di cena a casa",
    ):
        assert recognize(text) is None


@pytest.mark.parametrize("language", ["it", "en"])
def test_weekly_exception_evidence_does_not_depend_on_validity_position(language: str) -> None:
    it = language == "it"
    title = "Planetario 3D"
    base = (
        f"Ricordati che per {title} preferisco 47 minuti la sera"
        if it
        else f"Remember that for {title} I prefer evenings for 47 minutes"
    )
    week = "questa settimana" if it else "this week"
    verb = "preferisco" if it else "I prefer"
    duration = "un minuto" if it else "one minute"
    period = "nel pomeriggio" if it else "in the afternoon"
    conjunction = " per " if it else " for "
    for values in (duration, period, f"{duration} {period}", f"{period}{conjunction}{duration}"):
        expected = ActivityClaim.from_source(source(f"{base}. {week} {verb} {values}"))
        assert expected
        for clause in (
            f"{week}, {verb} {values}",
            f"{verb} {week} {values}",
            f"{verb} {values} {week}",
            f"{verb} {values}, {week}",
        ):
            text = f"{base}. {clause}."
            t = replace(source(text), locale=language)
            claim = ActivityClaim.from_source(t)
            assert claim == expected
            profile = anchored(t)
            assert profile
            assert profile.grounded(t)
            primary, secondary = profile.claims
            assert primary.act == "remember"
            assert secondary.act == "declare"
            assert all(a.segment == "b" for a in secondary.anchors)
            assert all(a.role != "validity" for a in primary.anchors)
            assert [a.quote for a in secondary.anchors if a.role == "validity"] == [week]
            assert not ActivityClaim.from_source(source(text, external=True))
            for bad in (
                f"{week} {clause}",
                clause + "?",
                clause + " unless late",
                clause + " se posso",
                clause + " per Teatro",
            ):
                assert not ActivityClaim.from_source(source(f"{base}. {bad}"))
            agenda = (
                "Crea evento Incontro domani alle 14 per 30 minuti"
                if it
                else "Create event Meeting tomorrow at 14 for 30 minutes"
            )
            for pair in (f"{agenda}. {base}. {clause}", f"{base}. {clause}. {agenda}"):
                split = paired(pair, START, t.zone)
                assert split
                assert ActivityClaim.from_source(source(split.memory)) == expected


def test_review_does_not_count_an_alias_as_an_independent_decision() -> None:
    from dante.modules.memory.period_choices import Decision, review

    key = uuid7()
    facts = [
        Decision(
            uuid7(),
            (START + n * DAY).date(),
            START - (n * 7 + 1) * DAY,
            "afternoon",
            "evening",
            n % 2,
        )
        for n in range(6)
    ]
    baseline = review(key, "Studio", facts, START, "Europe/Rome")
    assert baseline
    assert review(key, "Studio", [facts[0], *facts], START, "Europe/Rome") == baseline
    for altered in (
        replace(facts[-1], ref=facts[0].ref),
        replace(facts[-1], position=True),
    ):
        for votes in ([*facts[:-1], altered], [altered, *reversed(facts[:-1])]):
            assert review(key, "Studio", votes, START, "Europe/Rome") is None
    # A simultaneous contradiction on a single date has no authoritative
    # ordering. Neither the highest UUID nor arrival order decides it.
    other = replace(facts[0], ref=uuid7(), period="evening", other="afternoon")
    for left, right in ((facts[0], other), (other, facts[0])):
        tied = [replace(left, ref=UUID(int=1)), replace(right, ref=UUID(int=2)), *facts[1:]]
        assert review(key, "Studio", tied, START, "Europe/Rome") is None
        corrected = replace(facts[0], ref=uuid7(), at=START)
        assert review(key, "Studio", [*tied, corrected], START, "Europe/Rome")


def test_period_decision_sweep_matches_each_knowledge_cut_and_every_subset_of_starts() -> None:
    from dante.modules.memory.rules import layers

    rows = [
        Rule(
            weekly=True,
            dimension="period",
            period="morning",
            since_at=START,
            ends_at=START + 6 * DAY,
            confirmed_at=START,
            generation=1,
        ),
        Rule(
            weekly=True,
            dimension="period",
            disposition="MASK",
            since_at=START + DAY,
            ends_at=START + 3 * DAY,
            confirmed_at=START + 2 * DAY,
            generation=2,
        ),
        Rule(
            weekly=False,
            dimension="minutes",
            minutes=57,
            since_at=START,
            confirmed_at=START,
            generation=3,
        ),
        Rule(
            weekly=False,
            dimension="period",
            period="evening",
            since_at=START + 7 * DAY,
            confirmed_at=START + 4 * DAY,
            generation=4,
        ),
    ]
    points = tuple(START + n * DAY for n in (-1, 0, 1, 2, 3, 6, 7))
    for cutoff in points:
        expected = {p for p in points if any(k == "period" for _, k in layers(rows, p, cutoff))}
        for size in range(len(points) + 1):
            for subset in combinations(points, size):
                assert period_decided(reversed(rows), reversed(subset + subset), cutoff) == bool(
                    expected.intersection(subset)
                )


@pytest.mark.parametrize(
    ("zone", "month", "day"),
    [
        ("Europe/Rome", 3, 29),
        ("Europe/Rome", 10, 25),
        ("America/New_York", 3, 8),
        ("America/New_York", 11, 1),
        ("Australia/Lord_Howe", 4, 5),
        ("Australia/Lord_Howe", 10, 4),
        ("Asia/Kathmandu", 1, 2),
    ],
)
@pytest.mark.parametrize("band", list(BANDS))
def test_exclusion_uses_positive_civil_overlap_even_across_offset_changes(
    zone: str, month: int, day: int, band: Band
) -> None:
    from zoneinfo import ZoneInfo

    local = datetime(2026, month, day, tzinfo=ZoneInfo(zone))
    begin, end = ((local + timedelta(minutes=m)).astimezone(UTC) for m in BANDS[band])
    tick = timedelta(microseconds=1)
    denied = frozenset({band})
    assert not overlaps_exclusion(begin - tick, begin, denied, zone)
    assert overlaps_exclusion(begin - tick, begin + tick, denied, zone)
    assert overlaps_exclusion(end - tick, end + tick, denied, zone)
    assert not overlaps_exclusion(end, end + tick, denied, zone)
    assert overlaps_exclusion(begin - DAY, end + DAY, denied, zone)
    assert not overlaps_exclusion(begin, end, frozenset(BANDS) - denied, zone)
    with pytest.raises(ValueError, match="empty_interval"):
        overlaps_exclusion(end, begin, denied, zone)


@pytest.mark.parametrize("stage", ["PLAN", "PERFORMED"])
def test_duration_rechecks_the_producer_at_consumption_and_after_iteration(stage: str) -> None:
    from dante.modules.memory import contributions as c

    scope = c.Scope(uuid7(), uuid7(), 3, uuid7())
    column = c.Field(uuid7(), uuid7(), uuid7(), c.Stage[stage], "minutes")
    grant = admitted(scope, frozenset({column}), c.Purpose.DURATION)
    key = c.SampleKey(uuid7(), uuid7(), uuid7(), uuid7(), uuid7())
    sample = c.Sample(column, key, scope.person, scope.person, 19)
    active = True

    def current(g: c.ToolGrant, f: c.Field, k: c.SampleKey) -> bool:
        return active and (g, f, k) == (grant, column, key)

    value = c.tool(scope, column, lambda *_: sample, grant=grant, current=current, expected=key)
    assert value
    assert value.amount == timedelta(minutes=19)
    assert isinstance(value.origin, c.Measurement)
    for altered in (
        replace(value.origin, scope=replace(scope, generation=4)),
        replace(value.origin, sample=replace(sample, definition=replace(column, field=uuid7()))),
    ):
        with pytest.raises(PermissionError):
            replace(altered, current=lambda _: True).verify()
    changed = replace(value, origin=replace(value.origin, sample=replace(sample, value=31)))
    with pytest.raises(PermissionError):
        c.distinct(scope, (changed,))
    from collections.abc import Iterator

    def supplied(item: c.Duration) -> Iterator[c.Duration]:
        nonlocal active
        yield item
        active = False

    with pytest.raises(PermissionError):
        c.distinct(scope, supplied(value))
    with pytest.raises(PermissionError):
        _ = value.amount
    with pytest.raises(PermissionError):
        c.practice(scope, (value,))


@pytest.mark.parametrize(
    "command",
    [
        "Non memorizzare quello che sto per dirti",
        "Per favore, non salvare ciò che sto per scrivere.",
        "NON RICORDARE il mio prossimo messaggio!",
        "Non registrare quello che ti dirò.",
        "Non tenere a mente ciò che ti scriverò",
        "Don't remember what I'm about to tell you",
        "Please do not store my next message.",
        "Don\u2019t save what I\u2019m going to say next!",
        "Do not record what I will write next",
        "Tieni fuori dalla memoria il prossimo messaggio",
        "Non mettere in memoria il mio prossimo messaggio",
        "Il mio prossimo messaggio non salvarlo",
        "Evita di memorizzare il prossimo messaggio",
        "Per favore, non ricordarti del mio prossimo messaggio",
        "Quello che ti scrivo adesso non salvarlo",
        "Please leave my next message out of memory",
        "Keep my next message out of memory",
        "Skip saving my next message",
        "For my next message, do not store it in memory",
        "Do not put the next message in memory",
        "Please exclude my next message from memory",
    ],
)
def test_prospective_memory_limit_requires_a_standalone_direct_instruction(command: str) -> None:
    from dante.modules.intelligence.application.turn_policy import excludes_next_message

    assert excludes_next_message(command)
    assert excludes_next_message("  " + command.replace(" ", "   ") + "  ")
    for text in (
        f"«{command}»",
        f"If needed, {command}",
        f"{command}?",
        f"Traduci: {command}",
        f"{command} ma solo se serve",
        f"{command}\nAgenda domani",
        "Non salvare questo",
        "Non memorizzare i messaggi",
        "Do not save my preferences",
    ):
        assert not excludes_next_message(text)


@pytest.mark.parametrize("english", [True, False])
@pytest.mark.parametrize("recurring", [True, False])
@pytest.mark.parametrize("secondary", ["plain", "correct", "week", "separate"])
def test_mixed_inventory_preserves_each_source_and_only_the_final_values(
    english: bool,
    recurring: bool,
    secondary: str,
) -> None:
    name = "Wood and Metal" if english else "Legno e Metallo"
    if recurring:
        agenda = (
            "Please create event series Art and Design weekly from 2090-05-01 at 12 for 8 times"
            if english
            else "Per favore crea routine Tela e Colori ogni giorno dal 2090-03-07 alle 12 per 4 volte"
        )
    else:
        agenda = (
            "Please schedule event Art and Design tomorrow at 12 for 34 minutes"
            if english
            else "Per favore programma attività Tela e Colori domani alle 12 per 34 minuti"
        )
    order = "Remember that " if english else "Ricordati che "
    base = (
        f"I usually prefer to spend three quarters of an hour on {name} in the evening"
        if english
        else f"Di solito preferisco dedicare tre quarti d'ora a {name} la sera"
    )
    correction = ". Actually, twenty minutes" if english else ". Anzi, venti minuti"
    week = (
        ", but this week I prefer mornings"
        if english
        else ", ma questa settimana preferisco la mattina"
    )
    separate = correction + (". I mean, in the morning" if english else ". Mi correggo, la mattina")
    tail = {"week": week, "correct": correction, "plain": "", "separate": separate}[secondary]
    commands = [agenda]
    if not recurring:
        commands.append(
            "Tomorrow at 12, schedule event Art and Design for thirty-four minutes"
            if english
            else "Domani alle 12, programma attività Tela e Colori per trentaquattro minuti"
        )
    for agenda in commands:
        for prefix in ("", order):
            memory = (prefix + base + tail).replace(" ", " \t")
            for join in (
                ". ",
                "; ",
                ", ",
                " and " if english else " e ",
                ", and then " if english else ", e poi ",
                ".\n",
                ";\r\n",
                ".\nAlso, " if english else ".\nInoltre, ",
                " and also " if english else " e in più ",
            ):
                for text in (agenda + join + memory, memory + join + agenda):
                    original = f"  {text}.  "
                    pair = (series_pair if recurring else paired)(original, START, "Europe/Rome")
                    if not prefix and not recurring:
                        assert not pair
                        continue
                    assert pair, original
                    assert pair.agenda == agenda
                    assert original[slice(*pair.parts.agenda)] == agenda
                    assert original[slice(*pair.parts.personal)] == memory
                    assert pair.parts.agenda != pair.parts.personal
                    assert pair.parts.anchors
                    for field in pair.parts.anchors:
                        assert (
                            original[field.start : field.start + len(field.literal)]
                            == field.literal
                        )
                    actual = ActivityClaim.from_source(source(pair.memory))
                    assert actual
                    assert actual.title == name.casefold()
                    assert actual.fields[0].minutes == (
                        20 if secondary in {"correct", "separate"} else 45
                    )
                    assert actual.fields[1].period == (
                        "morning" if secondary == "separate" else "evening"
                    )
                    assert len(actual.fields) == 2 + int(secondary == "week")
                    if secondary == "week":
                        assert actual.fields[-1].weekly
                        assert actual.fields[-1].period == "morning"


@pytest.mark.parametrize("italian", [True, False])
def test_calendar_cardinals_keep_the_same_scope_in_mixed_turns(italian: bool) -> None:
    from dante.modules.intelligence.application.duration_language import ENGLISH, ITALIAN
    from dante.modules.intelligence.application.timeline_intent import extraction, parse
    from dante.modules.intelligence.application.turn_policy import exclusion_parts

    words = ITALIAN if italian else ENGLISH
    assert set(words.values()) == set(range(1, 100))
    if italian:
        units = ("minuto", "minuti")
        command = "Crea evento Mosaico domani alle 12 per"
        personal = "Ricordati che preferisco dedicare ventotto minuti la sera a Tela"
        veto = "Non memorizzare questa preferenza"
    else:
        units = ("minute", "minutes")
        command = "Create event North Studio tomorrow at 12 for"
        personal = (
            "Remember that I prefer to set aside twenty-eight minutes in the evening for Glass"
        )
        veto = "Do not store my preferences"
    for word, minutes in words.items():
        amount = f"{word} {units[minutes != 1]}"
        text = f"{command} {amount}"
        request = parse(text, START.date())
        assert request, text
        assert request.duration == minutes
        frame = extraction(text, START.date())
        assert frame, text
        assert frame.duration == minutes
        assert amount not in frame.utterance
        for first, last in ((text, personal), (personal, text)):
            for gap in (". ", ", ", ";\r\n", ".\nInoltre, " if italian else ".\nAlso, "):
                turn = gap.join((first, last))
                pair = paired(turn, START, "Europe/Rome")
                assert pair, turn
                assert pair.request == request
                assert pair.agenda == text
                claim = ActivityClaim.from_source(source(pair.memory))
                assert claim
                assert claim.fields[0].minutes == 28
                assert claim.fields[1].period == "evening"
                assert exclusion_parts(gap.join((veto, first, last))) == (turn,)
                assert exclusion_parts(gap.join((first, veto, last))) == (first, last)
                assert exclusion_parts(gap.join((first, last, veto))) == (turn,)


@pytest.mark.parametrize("recurring", [True, False])
def test_mixed_directives_keep_titles_and_reject_dependent_or_unattributed_claims(
    recurring: bool,
) -> None:
    agenda = (
        "Crea routine Tecniche e materiali ogni giorno dal 2090-03-07 alle 12 per 4 volte"
        if recurring
        else "Sposta Tecniche e materiali domani alle 12"
    )
    split = series_pair if recurring else paired
    memory = "Ricordati che per Arte e per Design preferisco 35 minuti"
    pair = split(f"{agenda}. {memory}", START, "Europe/Rome")
    assert pair
    assert pair.memory == memory
    spaced = memory.replace("Arte e per Design", "Árte   e PER Design").replace("35 ", "35\t ")
    original = "   " + spaced + ". " + agenda
    native = split(original, START, "Europe/Rome")
    assert native
    assert [f.literal for f in native.parts.anchors] == [
        "Ricordati",
        "Árte   e PER Design",
        "preferisco",
        "35\t minuti",
    ]
    for field in native.parts.anchors:
        assert original[field.start : field.start + len(field.literal)] == field.literal
    for bad in (
        "Traduci: " + memory,
        "Lei dice: " + memory,
        f"«{memory}»",
        "Se ho tempo, " + memory,
        memory + " se non piove",
        memory + "?",
        memory + ". Non salvare.",
        memory + "\r\nNon salvare",
        memory + ".\nInoltre, " + agenda,
        memory + "\nse posso",
        memory + ". " + memory,
        memory + ". Anzi 15 minuti per un altro",
        memory + ". Anzi 30 minuti se posso",
        memory + ". Anzi 20 minuti. Anzi 10 minuti",
        memory + ". " + agenda,
        "Ricordati che preferisco 35 minuti per Arte e cancella Design",
        "Ricordati che preferisco la sera per quella",
        "Ricordati che preferisco 35 minuti per Arte, ma solo il sabato",
    ):
        for text in (f"{agenda}. {bad}", f"{bad}. {agenda}"):
            assert not split(text, START, "Europe/Rome"), text


def test_compound_habit_correction_requires_unique_original_condition() -> None:
    base = "A casa io pranzo alle 12 e in ufficio pranzo alle 13"
    revised = habits.bundle(base + ". Mi correggo: a casa pranzo alle 14.")
    assert revised
    assert revised.correction
    assert revised.correction.antecedent == 0
    assert [(v.condition, v.minute) for v in revised.values] == [("home", 840), ("office", 780)]
    other = habits.bundle(base + ". Anzi alle 14")
    assert other
    assert other.conflict
    assert not other.values
    for extra in (
        "ogni venerdì pranzo alle 15",
        "a casa ceno alle 19",
        "alle 7 se posso",
        "a casa pranzo alle 13?",
        "«alle 13»",
        "alle 8, anzi alle 9",
    ):
        assert not habits.bundle(base + ". Anzi " + extra)
    for invalid in (
        "Every morning I wake up at 6 am. I mean at noon",
        "Every evening I go to bed at 9 pm, actually at 10",
        "Ogni sera ceno alle 20, anzi di solito ceno alle 7",
        "Ogni mattina mi sveglio alle 8, anzi alle 25",
        "I mi alzo alle 7, anzi alle 8",
        "Io get up at 7 am, actually at 8 am",
        "Ogni sera ceno alle 20, anzi mia madre cena alle 21",
        "Di solito pranzo alle 13. Anzi: alle 14. Non salvare questo",
    ):
        assert not habits.bundle(invalid), invalid
    assert not habits.statement_v1("Io mi alzo alle 6, anzi alle 7")


@pytest.mark.parametrize("english", [True, False])
def test_mixed_indirect_subject_requires_a_real_binding(english: bool) -> None:
    from dante.modules.intelligence.application.change_intent import changes
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.intelligence.application.timeline_intent import parse

    single = "Move Mosaic tomorrow at 9" if english else "Sposta Mosaico domani alle 9"
    series = (
        "Create routine Mosaic weekly from 2090-03-07 at 10 for 3 times"
        if english
        else "Crea routine Mosaico ogni settimana dal 2090-03-07 alle 10 per 3 volte"
    )
    targets = (
        (
            "it",
            "that one",
            "the previous one",
            "this activity",
            "the same activity",
            "the activity above",
        )
        if english
        else (
            "quella",
            "quella di prima",
            "la precedente",
            "questa attività",
            "la stessa attività",
            "l'attività precedente",
        )
    )
    for name in targets:
        for form in (
            ("Remember that for {} I prefer 55 minutes", "Remember that I prefer 55 minutes for {}")
            if english
            else (
                "Ricordati che per {} preferisco 55 minuti",
                "Ricordati che preferisco 55 minuti per {}",
            )
        ):
            statement = form.format(name)
            assert not ActivityClaim.from_source(source(statement)), statement
            assert not build(source(statement)), statement
            for command, split in ((single, paired), (series, series_pair)):
                assert not split(command + ". " + statement, START, "Europe/Rome"), statement
                assert not split(statement + ". " + command, START, "Europe/Rome"), statement
    title = "Mosaic" if english else "Mosaico"
    embedded = title + (
        " and remember my nickname" if english else " e memorizza il mio soprannome"
    )
    assert parse(single, START.date())
    assert changes(series, START.date())
    assert not parse(single.replace(title, embedded), START.date())
    quoted = parse(single.replace(title, f"«{embedded}»"), START.date())
    assert quoted
    assert quoted.title == embedded
    assert not changes(series.replace(title, embedded), START.date())
    personal = title + (
        " and I usually prefer mornings" if english else " e di solito preferisco la mattina"
    )
    assert not parse(single.replace(title, personal), START.date())
    assert not changes(series.replace(title, personal), START.date())
    for ordinary_name in ("Pane e acqua", "Arts and Crafts", "Le mie preferenze", "My preferences"):
        assert parse(single.replace(title, ordinary_name), START.date())
        assert changes(series.replace(title, ordinary_name), START.date())
    ordinary = "This Is It" if english else "La stessa strada"
    for name in (ordinary, title):
        memory = (
            f"Remember that for {name} I prefer mornings"
            if english
            else f"Ricordati che per {name} preferisco la mattina"
        )
        assert paired(single + ". " + memory, START, "Europe/Rome")


@pytest.mark.parametrize("recurring", [True, False])
def test_mixed_separator_work_is_bounded_by_eligible_parts(
    monkeypatch: pytest.MonkeyPatch, recurring: bool
) -> None:
    from unittest.mock import Mock

    from dante.modules.memory import admission

    agenda = (
        "Create routine Mosaic weekly from 2090-03-07 at 10 for 3 times"
        if recurring
        else "Move Mosaic tomorrow at 9"
    )
    split = series_pair if recurring else paired
    memory = "Remember that for Design I prefer 45 minutes"
    parser = "changes" if recurring else "parse"
    invoked = Mock(wraps=getattr(admission, parser))
    monkeypatch.setattr(admission, parser, invoked)
    for left, right in ((agenda, memory), (memory, agenda)):
        raw = left + (" " * 1050) + "and then " + right
        parts = split(raw, START, "Europe/Rome")
        assert parts
        assert raw[slice(*parts.parts.personal)] == memory
        assert raw[slice(*parts.parts.agenda)] == agenda
    for noise in ("and " * 1900, "remember and " * 580):
        invoked.reset_mock()
        assert split(noise + memory, START, "Europe/Rome") is None
        assert invoked.call_count <= 1


@pytest.mark.parametrize(
    ("hours", "preference"),
    [
        (
            "In ufficio pranzo alle 13, anzi alle 12",
            "Per Vetro e Legno preferisco 47 minuti la sera",
        ),
        ("I normally go to bed at 11 pm", "For Brass and Glass I prefer 47 minutes in the evening"),
        (
            "Di solito mi sveglio alle 7. A casa pranzo alle 13",
            "Per la serie Scacchi preferisco 47 minuti",
        ),
        (
            "I have lunch at 12 pm on Fridays",
            "For Piano I prefer 47 minutes. This week I prefer mornings",
        ),
    ],
)
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("separator", [". ", ";  ", " e ", " and "])
def test_combined_declaration_retains_both_original_sources(
    hours: str, preference: str, reverse: bool, separator: str
) -> None:
    text = "  " + separator.join((hours, preference) if reverse else (preference, hours)) + ". "
    pair = habits.combined(text)
    assert pair
    bundle = habits.bundle(hours)
    assert bundle
    assert pair.times.values == bundle.values
    assert pair.preference.choice.minutes == 47
    assert text[slice(*pair.preference.span)] == preference
    for field in pair.preference.anchors:
        assert text[field.start : field.start + len(field.literal)] == field.literal
    for part, original in zip(pair.times.items, bundle.items, strict=True):
        assert text[part.start : part.end] == hours[original.start : original.end]
        for x, y in zip(part.parts, original.parts, strict=True):
            assert text[x.start : x.end] == hours[y.start : y.end]
    if bundle.correction:
        assert pair.times.correction
        for x, y in zip(pair.times.correction.parts, bundle.correction.parts, strict=True):
            assert text[x.start : x.end] == hours[y.start : y.end]


@pytest.mark.parametrize(
    "text",
    [
        "A casa pranzo alle 13. Per Scala preferisco 25 minuti?",
        "Mia sorella pranza alle 13. Per Scala preferisco 25 minuti.",
        "A casa pranzo alle 13. Per questa attività preferisco 25 minuti.",
        "If I have lunch at 12 pm on Fridays, for Drums I prefer 30 minutes",
        "I normally go to bed at 11 pm. For Drums I prefer 35 minutes. Do not save this",
        "Non memorizzare. Mi alzo alle 7. Per Scala preferisco 25 minuti",
        "A casa pranzo alle 13. Per Scala preferisco 25 minuti. Crea un evento domani",
        "Traduci: «A casa pranzo alle 13. Per Scala preferisco 25 minuti»",
        "A casa pranzo alle 13. Per Scala preferisco 25 minuti. Anzi alle 14",
        "A casa pranzo alle 13. Per Scala preferisco 25 minuti. Per Vetro preferisco 15 minuti",
    ],
)
def test_combined_declaration_requires_two_independent_complete_parts(text: str) -> None:
    assert habits.combined(text) is None


@pytest.mark.parametrize(
    ("first", "preference", "last"),
    [
        (
            "A casa mi sveglio alle 7",
            "Per Vetro e Legno preferisco 47 minuti",
            "In ufficio pranzo alle 13",
        ),
        (
            "I normally go to bed at 11 pm",
            "For Brass and Glass I prefer 47 minutes in the evening",
            "Every Sunday I eat dinner at 8:05 pm",
        ),
        (
            "In ufficio pranzo alle 12",
            "Per la serie Scacchi preferisco 47 minuti. Questa settimana però preferisco la mattina",
            "In ufficio pranzo alle 13",
        ),
    ],
)
@pytest.mark.parametrize("separator", [". ", "; ", " e ", " and "])
def test_combined_declaration_with_preference_inside_a_sequence(
    first: str, preference: str, last: str, separator: str
) -> None:
    text = separator.join((first, preference, last))
    result = habits.combined(text)
    assert result
    assert result.times.conflict == (first.startswith("In ufficio"))
    assert [text[i.start : i.end] for i in result.times.items] == [first, last]
    assert text[slice(*result.preference.span)] == preference
    for part in result.preference.anchors:
        assert text[part.start : part.start + len(part.literal)] == part.literal


def test_combined_declaration_binds_correction_only_to_its_own_clause() -> None:
    middle = "Per Cambio e Guida preferisco 45 minuti."
    msg = f"A casa mi sveglio alle 7. {middle} In ufficio pranzo alle 13, anzi alle 12."
    pair = habits.combined(msg)
    assert pair
    assert pair.times.correction
    assert pair.times.correction.antecedent == 1
    assert [v.minute for v in pair.times.values] == [420, 720]
    assert [msg[p.start : p.end] for p in pair.times.correction.parts] == ["anzi", "alle 12"]
    assert not habits.combined(msg.replace("A casa mi sveglio", "In ufficio pranzo"))


def test_combined_declaration_does_not_run_preference_parsers_without_a_clock_and_action(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from unittest.mock import Mock

    from dante.modules.memory.admission import preference_splits

    check = Mock(wraps=preference_splits)
    monkeypatch.setattr(habits, "preference_splits", check)
    for noise in ("and " * 1900, "remember and " * 580):
        assert habits.combined(noise + "Remember that for Design I prefer 45 minutes") is None
    check.assert_not_called()


@pytest.mark.parametrize("reverse", [False, True])
def test_preference_and_habit_corrections_never_share_an_antecedent(reverse: bool) -> None:
    first = "Per Modellismo preferisco 45 minuti la sera. Anzi, 30 minuti. Mi correggo, la mattina"
    last = "In ufficio pranzo alle 13, anzi alle 12"
    message = ". ".join([last, first] if reverse else [first, last])
    pair = habits.combined(message)
    assert pair
    assert message[slice(*pair.preference.span)] == first
    assert pair.times.correction
    assert [v.minute for v in pair.times.values] == [720]
    assert [message[p.start : p.end] for p in pair.times.correction.parts] == ["anzi", "alle 12"]
    assert [a.literal for a in pair.preference.anchors if a.role == "directive"] == [
        "Anzi",
        "Mi correggo",
    ]
    for field in pair.preference.anchors:
        assert message[field.start : field.start + len(field.literal)] == field.literal
    assert not habits.combined(message.replace("Mi correggo, la mattina", "Mi correggo, 15 minuti"))


@pytest.mark.parametrize(
    ("clauses", "fixes", "pref"),
    [
        (
            ("A casa pranzo alle 12", "In ufficio pranzo alle 13", "Ogni domenica ceno alle 19"),
            (
                "Anzi, a casa pranzo alle 12:15",
                "Mi correggo: in ufficio pranzo alle 13:15",
                "Rettifica, ogni domenica ceno alle 19:15",
            ),
            "Per Carta e Penna preferisco 47 minuti",
        ),
        (
            (
                "At home I have lunch at noon",
                "At the office I have lunch at 1 pm",
                "Every Sunday I eat dinner at 7 pm",
            ),
            (
                "Actually, at home I have lunch at 12:15 pm",
                "I mean at the office I have lunch at 1:15 pm",
                "Correction: every Sunday I eat dinner at 7:15 pm",
            ),
            "For Paper and Pens I prefer 47 minutes",
        ),
    ],
)
def test_independent_clock_links_are_stable_across_order_and_family(
    clauses: tuple[str, ...], fixes: tuple[str, ...], pref: str
) -> None:
    from itertools import permutations

    for order in permutations(range(3)):
        for edit in permutations(range(3)):
            group = ". ".join([*(clauses[i] for i in order), *(fixes[i] for i in edit)])
            for raw in (group, pref + ". " + group, group + ". " + pref):
                if raw == group:
                    result = habits.bundle(raw)
                else:
                    joint = habits.combined(raw)
                    assert joint, raw
                    assert raw[slice(*joint.preference.span)] == pref
                    result = joint.times
                assert result, raw
                assert not result.conflict
                assert {x.condition: x.minute for x in result.values} == {
                    "office": 795,
                    "home": 735,
                    "sunday": 1155,
                }
                assert len(result.corrections) == 3
                for correction, idx in zip(result.corrections, edit, strict=True):
                    source = result.items[correction.antecedent]
                    assert raw[source.start : source.end] == clauses[idx]
                    parts = correction.parts
                    assert raw[parts[0].start : parts[-1].end] == fixes[idx]
                    assert source.value.minute == (720, 780, 1140)[idx]


def test_independent_clock_corrections_never_cross_a_preference_or_duplicate_subject() -> None:
    pref = "Per Vetro preferisco 30 minuti"
    left = "A casa pranzo alle 13, anzi alle 14"
    right = "Ogni domenica mi alzo alle 7, anzi alle 8"
    raw = ". ".join((left, pref, right))
    joint = habits.combined(raw)
    assert joint
    assert [v.minute for v in joint.times.values] == [840, 480]
    assert [x.antecedent for x in joint.times.corrections] == [0, 1]
    assert [raw[x.parts[1].start : x.parts[1].end] for x in joint.times.corrections] == [
        "alle 14",
        "alle 8",
    ]
    assert not habits.combined(". ".join((left, pref, left)))
    base = "In ufficio pranzo alle 12. Ogni sera ceno alle 20. Anzi in ufficio pranzo alle 13. "
    for tail in (
        "Anzi alle 19",
        "Mi correggo, ogni sera ceno alle 8",
        "Anzi mia madre cena alle 20",
        "Rettifica: in ufficio pranzo alle 14",
        "Anzi a casa pranzo alle 14",
        "Anzi ogni sera ceno alle 21 se posso",
        "Anzi ogni sera ceno alle 21. Non salvare",
    ):
        parsed = habits.bundle(base + tail)
        assert not parsed or not parsed.values, tail


@pytest.mark.parametrize(
    "text",
    [
        "Per quella preferisco 28 minuti",
        "Preferisco 28 minuti per la stessa attività",
        "For the previous one I prefer evenings",
        "I prefer 28 minutes for it",
        "Per la stessa serie preferisco 28 minuti",
        "Per la routine di prima preferisco la mattina",
        "Per la routine   di prima preferisco la mattina",
        "Preferisco 28 minuti per lo stesso evento ricorrente",
        "For the same series I prefer mornings",
        "I prefer evenings for the previous routine",
        "For the previous recurring event I prefer 28 minutes",
    ],
)
def test_reference_needs_an_owner_even_when_the_value_is_complete(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import referenced_choice

    assert referenced_choice(text)
    assert not build(source(text))
    assert not ActivityClaim.from_source(source(text))
    for other in (
        text + "?",
        "«" + text + "»",
        text + " se posso",
        text + ". Do not store this",
        "My friend says " + text,
    ):
        assert not referenced_choice(other)


@pytest.mark.parametrize(
    "title",
    ["quella", "quella di prima", "la stessa attività", "it", "that one", "the previous activity"],
)
def test_reference_cannot_authorize_named_controls(title: str) -> None:
    for text in (
        f"Dimentica {title}",
        f"Forget {title}",
        f"Annulla il cambio di durata per {title} da domani",
        f"Cancel the time of day change for {title} from tomorrow",
    ):
        assert not ActivityClaim.from_source(source(text)), text
    assert not period_revision(f"Per {title} non preferisco più la sera")
    assert not period_revision(f"For {title} I no longer prefer evenings")


@pytest.mark.parametrize(
    ("hours", "relative"),
    [
        (
            "In ufficio pranzo alle 13, anzi alle 12",
            "Per la stessa attività preferisco 47 minuti la sera",
        ),
        (
            "I normally go to bed at 11 pm",
            "I prefer evenings and 47 minutes for the previous routine",
        ),
        ("Di solito mi sveglio alle 7", "Per lo stesso evento ricorrente preferisco 47 minuti"),
        (
            "I have lunch at 12 pm on Fridays",
            "For it I prefer 47 minutes. This week I prefer mornings",
        ),
    ],
)
def test_joint_reference_requires_context_and_preserves_every_original_span(
    hours: str, relative: str
) -> None:
    other = "A casa faccio colazione alle 8"
    for clauses in ((hours, relative), (relative, hours), (hours, relative, other)):
        text = "  " + ". ".join(clauses) + ". "
        assert not habits.combined(text)
        result = habits.combined(text, has_parent=True)
        assert result, text
        part = result.preference
        assert part.relative
        assert text[slice(*part.span)] == relative
        assert part.memory == relative
        assert part.choice.minutes == 47
        for anchor in part.anchors:
            assert text[anchor.start : anchor.start + len(anchor.literal)] == anchor.literal
        assert len(result.times.values) == len(clauses) - 1
        for clause in result.times.items:
            assert (
                text[clause.start : clause.end] in hours or text[clause.start : clause.end] == other
            )
        for extra in (
            "?",
            ". Do not save this",
            ". Crea un evento domani",
            ". For it I prefer 11 minutes",
        ):
            assert not habits.combined(text.strip().removesuffix(".") + extra, has_parent=True)


@pytest.mark.parametrize("it", [True, False])
def test_reordered_reference_requires_all_source_roles_in_any_order(it: bool) -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import referenced_choice

    target = "la stessa attività" if it else "the previous routine"
    intro = ("riguardo a " if it else "as for ") + target
    fields = (
        ("preferisco", "la mattina", "35 minuti", "questa settimana")
        if it
        else ("I prefer", "mornings", "35 minutes", "this week")
    )
    for tokens in permutations((intro, *fields)):
        text = ", ".join(tokens)
        turn = replace(source(text), locale="it" if it else "en")
        assert not build(turn), text
        assert not ActivityClaim.from_source(turn)
        claim = referenced_choice(text, source=turn)
        assert claim, text
        assert claim.title == target
        assert claim.minutes == 35
        assert claim.period == "morning"
        assert claim.weekly
        assert not referenced_choice(text, source=replace(turn, revision=5))
        assert not referenced_choice(text, source=source(text, external=True))
        assert not referenced_choice(text + (" se possibile" if it else " if possible"))


@pytest.mark.parametrize(
    ("text", "weekly"),
    [
        (
            "Riguardo a quella, preferisco 47 minuti la sera. Anzi, 31 minuti. Mi correggo, la mattina",
            False,
        ),
        (
            "I prefer to spend 47 minutes on the same activity in the evening. Actually, mornings. I mean, 31 minutes",
            False,
        ),
        (
            "Quanto a quella, preferisco la sera per 47 minuti. Questa settimana preferisco la mattina per 31 minuti",
            True,
        ),
        (
            "As for that one, I prefer 47 minutes in the evening. This week I prefer mornings for 31 minutes",
            True,
        ),
    ],
)
def test_reordered_reference_proves_the_original_corrections_and_exceptions(
    text: str, weekly: bool
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import referenced_choice

    original = source(text)
    assert not build(original)
    claim = referenced_choice(text, source=original)
    assert claim
    assert claim.minutes == (47 if weekly else 31)
    assert claim.period == ("evening" if weekly else "morning")
    assert claim.exception == ("morning" if weekly else None)
    assert claim.exception_minutes == (31 if weekly else None)
    changed = text.replace("31", "63")
    assert not referenced_choice(changed, source=original)
    assert not referenced_choice(text, source=replace(original, segments=original.segments[:-1]))
    for suffix in (
        ". Mi correggo, 25 minuti",
        ". I mean, 42 minutes",
        ". If I can",
        ". Non salvarlo",
    ):
        assert not referenced_choice(text + suffix)
    joint = habits.combined("In ufficio pranzo alle 12. " + text, has_parent=True)
    assert joint
    assert joint.preference.memory == text
    assert joint.preference.choice == claim


@pytest.mark.parametrize(
    "text",
    [
        "Riguardo a quella, preferisco 47 minuti la sera, ma questa settimana preferisco la mattina per 31 minuti",
        "As for that one, I prefer 47 minutes in the evening, but this week I prefer mornings for 31 minutes",
    ],
)
def test_reordered_reference_anchors_repeated_predicates_at_distinct_positions(text: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.memory.admission import referenced_choice

    turn = source(text)
    assert len(turn.segments) == 1
    assert not build(turn)
    choice = referenced_choice(text, source=turn)
    assert choice
    assert choice.minutes == 47
    assert choice.period == "evening"
    assert choice.exception_minutes == 31
    assert choice.exception == "morning"
    assert not referenced_choice(text.replace("31", "42"), source=turn)
    assert not referenced_choice(text + ". I mean, 17 minutes")
    from dante.modules.intelligence.application.preference_parts import preference
    from dante.modules.memory.claims import ordered_evidence

    parsed = preference(text, 0, None, text.startswith("Riguardo"), allow_reference=True)
    assert parsed
    fields = tuple(parsed[0])
    assert ordered_evidence(turn, fields)
    first, second = [field for field in fields if field.role == "attitude"]
    assert first.literal == second.literal
    assert first.start < second.start
    for start in (first.start, second.start - 1, second.start + 1):
        changed = tuple(replace(f, start=start) if f is second else f for f in fields)
        assert not ordered_evidence(turn, changed)
    assert not ordered_evidence(source(text, external=True), fields)
    for role in ("target", "attitude", "validity"):
        assert not ordered_evidence(turn, tuple(f for f in fields if f.role != role))
    assert not ordered_evidence(turn, tuple(replace(f, scope="base") for f in fields))
    assert not ordered_evidence(turn, tuple(reversed(fields)))


@pytest.mark.parametrize(
    ("declarations", "revisions", "preference"),
    [
        (
            ("A casa pranzo alle 12", "In ufficio pranzo alle 13", "Ogni domenica ceno alle 19"),
            (
                "Anzi, a casa pranzo alle 12.15",
                "Rettifica: in ufficio pranzo alle 13:15",
                "Mi correggo, ogni domenica ceno alle 19:15",
            ),
            "Per Cartone e Legno preferisco 47 minuti",
        ),
        (
            (
                "At home I have lunch at noon",
                "At the office I have lunch at 1 pm",
                "Every Sunday I eat dinner at 7 pm",
            ),
            (
                "Actually, at home I have lunch at 12:15 pm",
                "Correction: at the office I have lunch at 1:15 pm",
                "I mean every Sunday I eat dinner at 7:15 pm",
            ),
            "For Linen and Silk I prefer 47 minutes",
        ),
    ],
)
def test_interleaved_corrections_require_all_and_only_preceding_sources(
    declarations: tuple[str, ...], revisions: tuple[str, ...], preference: str
) -> None:
    from itertools import permutations

    words = declarations + revisions
    for order in permutations(range(len(words))):
        raw = ". ".join(words[idx] for idx in order)
        valid = all(order.index(i) < order.index(i + 3) for i in range(3))
        times = habits.bundle(raw)
        if not valid:
            assert not times or not times.values, raw
            continue
        assert times, raw
        assert not times.conflict, raw
        assert {v.condition: v.minute for v in times.values} == {
            "home": 735,
            "office": 795,
            "sunday": 1155,
        }
        for message in (preference + ". " + raw, raw + ". " + preference):
            mixed = habits.combined(message)
            assert mixed, message
            assert mixed.times.values == times.values, message
            assert len(mixed.times.corrections) == 3
            for change in mixed.times.corrections:
                item = mixed.times.items[change.antecedent]
                i = declarations.index(message[item.start : item.end])
                assert message[change.parts[0].start : change.parts[-1].end] == revisions[i]
                assert item.end < change.parts[0].start


def test_interleaved_corrections_do_not_widen_a_subject_or_drop_a_restriction() -> None:
    first = "In ufficio pranzo alle 12"
    correction = "Anzi, in ufficio pranzo alle 13"
    last = "Di solito mi alzo alle 7"
    for separator in (". ", "; ", "\n", "! "):
        raw = separator.join((first, correction, last))
        result = habits.bundle(raw)
        assert result
        assert [v.minute for v in result.values] == [780, 420]
        assert result.correction
        assert result.correction.antecedent == 0
    for tail in (
        first,
        correction,
        last + " se posso",
        "Non salvare questo",
        "Mia madre pranza alle 14",
        "«" + last + "»",
    ):
        invalid = habits.bundle(". ".join((first, correction, last, tail)))
        assert not invalid or not invalid.values
    assert not habits.bundle(
        ". ".join((first, "Anzi, a casa pranzo alle 13", "A casa pranzo alle 12"))
    )
    conflict = habits.bundle(". ".join((first, "Anzi, alle 13", last)))
    assert not conflict or not conflict.values
    assert not habits.combined(
        ". ".join((first, "Per Carta preferisco 30 minuti", correction, last))
    )


@pytest.mark.parametrize("separator", ["\n", "\r\n", ".\n", ";\r\n", "\n  \n\t"])
@pytest.mark.parametrize("english", [True, False])
def test_multiline_personal_groups_require_complete_original_spans(
    separator: str, english: bool
) -> None:
    from itertools import permutations

    verbs = (
        ("mi alzo", "get up"),
        ("mi sveglio", "wake up"),
        ("faccio colazione", "have breakfast"),
        ("pranzo", "have lunch"),
        ("ceno", "have dinner"),
        ("vado a letto", "go to bed"),
    )
    for it, en in verbs:
        for day, italian in habits.WEEKDAYS.items():
            first, last, preference = (
                (
                    f"Every {day} I {en} at 7:05 am",
                    f"At home I {en} at 1:15 pm",
                    "For Thread and Paper I prefer 42 minutes",
                )
                if english
                else (
                    f"Ogni {italian} {it} alle 7.05",
                    f"A casa {it} alle 13:15",
                    "Per Olio e Tela preferisco 42 minuti",
                )
            )
            for order in permutations((first, last, preference)):
                text = "  " + separator.join(order) + ". "
                joint = habits.combined(text)
                assert joint, text
                part = joint.preference
                assert text[slice(*part.span)] == preference
                assert {row.condition: row.minute for row in joint.times.values} == {
                    day: 425,
                    "home": 795,
                }
                assert {text[row.start : row.end] for row in joint.times.items} == {first, last}
                for field in part.anchors:
                    assert text[field.start : field.start + len(field.literal)] == field.literal


def test_multiline_personal_groups_never_join_fragments_or_change_calendar_authority() -> None:
    times = "In ufficio pranzo alle 13"
    preference = "Per Vetro preferisco 39 minuti"
    for extra in (
        "se posso",
        "Faccio un esempio",
        "«A casa pranzo alle 13»",
        "non salvare questo",
        "Anzi alle 14",
        "Questa è una citazione",
    ):
        assert not habits.combined("\n".join((times, preference, extra)))
    for split in (
        "Per Vetro\npreferisco 39 minuti",
        "Per Vetro preferisco\n39 minuti",
        "Per Vetro\rpreferisco 39 minuti",
    ):
        assert not habits.combined(times + "\n" + split)
    assert not habits.combined("In ufficio pranzo\nalle 13\n" + preference)
    assert not habits.combined(times + "\nPer la stessa attività preferisco 39 minuti")
    assert not paired(
        "Move Mosaic tomorrow at 9\nRemember that for Design I prefer 45 minutes",
        START,
        "Europe/Rome",
    )


@pytest.mark.parametrize("separator", ["\n", "\r\n", ".\n", ";\r\n", "!\n", "\n  \n\t"])
@pytest.mark.parametrize("english", [True, False])
def test_multiline_personal_groups_after_a_correction_preserve_positions(
    separator: str,
    english: bool,
) -> None:
    first, correction, following, preference = (
        (
            "At the office I have lunch at noon",
            "Correction: at the office I have lunch at 1:15 pm",
            "At home I have lunch at 12:45 pm",
            "For Thread I prefer 39 minutes",
        )
        if english
        else (
            "In ufficio pranzo alle 12",
            "Mi correggo: in ufficio pranzo alle 13.15",
            "A casa pranzo alle 12:45",
            "Per Vetro preferisco 39 minuti",
        )
    )
    clocks = first + ". " + correction + separator + following
    text = clocks + "\n" + preference
    if "!" in separator:
        # The clock grammar allows exclamation marks. Joint preference
        # admission deliberately refuses them anywhere in the message.
        times = habits.bundle(clocks)
        assert times
        assert {v.condition: v.minute for v in times.values} == {"office": 795, "home": 765}
        assert not habits.combined(text)
        return
    result = habits.combined(text)
    assert result
    assert {v.condition: v.minute for v in result.times.values} == {"office": 795, "home": 765}
    assert [text[i.start : i.end] for i in result.times.items] == [first, following]
    (change,) = result.times.corrections
    assert change.antecedent == 0
    assert text[slice(*result.preference.span)] == preference
    assert not habits.combined(
        text.replace(following, "if possible" if english else "se possibile")
    )


def test_purchase_veto_preserves_topic_directness_and_scope() -> None:
    from dante.modules.chat.personal import recognize

    for command in (
        "Non salvare i miei acquisti",
        "Per favore, non memorizzare i miei acquisti",
        "Don't store my purchases in memory",
        "Do not remember my purchases",
    ):
        control = recognize(command)
        assert control
        assert control.kind == "block_purchase"
        for other in (
            f"«{command}»",
            command + "?",
            command + " if possible",
            "Non salvare i miei viaggi",
            "Do not remember my trips",
        ):
            result = recognize(other)
            assert not result or result.kind != "block_purchase"


@pytest.mark.parametrize("it", [True, False])
def test_preference_sources_prove_independent_claims_and_keep_exceptions_local(it: bool) -> None:
    from dante.modules.memory.admission import preference_sources

    subjects = (
        ("Cartografia", "Scherma", "Vela", "Teatro", "Musica", "Legatoria")
        if it
        else ("Maps", "Fencing", "Sailing", "Theatre", "Music", "Binding")
    )

    def phrase(name: str, minutes: int) -> str:
        return (
            f"Per {name} preferisco {minutes} minuti la sera"
            if it
            else f"For {name} I prefer {minutes} minutes in the evening"
        )

    def claims(value: str) -> tuple[Intake, ...]:
        return preference_sources(replace(source(value), locale="it" if it else "en"))

    for left in subjects:
        for right in subjects:
            if left == right:
                continue
            first, second = phrase(left, 45), phrase(right, 30)
            for separator in (
                ". ",
                "; ",
                "\n",
                ", ",
                " e " if it else " and ",
                " e poi " if it else " and then ",
                ", e " if it else ", and ",
                "; e poi " if it else "; and then ",
                "\r\n",
                ".\n",
            ):
                got = claims(first + separator + second)
                assert [part.text for part in got] == [first, second]
                assert all(ActivityClaim.from_source(x) for x in got)
    a, b = phrase(subjects[0], 45), phrase(subjects[1], 30)
    exception = (
        "Questa settimana però preferisco la mattina" if it else "This week I prefer mornings"
    )
    extra = a + ". " + exception
    parts = claims(extra + ". " + b)
    assert [s.text for s in parts] == [extra, b]
    join = " e poi " if it else " and then "
    title = "Arte e Design" if it else "Arts and Crafts"
    tagged = ("Ricordati che " if it else "Remember that ") + phrase(title, 23)
    action = (
        "Preferisco fare Scultura per 27 minuti"
        if it
        else "I prefer doing Sculpture for 27 minutes"
    )
    weekly = ("Questa settimana " if it else "This week ") + b
    for group in ((extra, tagged, action), (a, weekly), (tagged, a, b), (action, tagged)):
        assert [s.text for s in claims(join.join(group))] == list(group)
    assert not claims(join.join((a, "se possibile" if it else "if possible", b)))
    assert not claims(join.join((a, "non salvare" if it else "do not save", b)))
    assert not claims(join.join((a, exception, b)))
    # Character offsets and claim budget include the weekly exceptions.
    varied = b.replace(" ", "\t", 1)
    assert [s.text for s in claims(join.join((a, varied)))] == [a, varied]
    batch = [phrase(f"Studio {i}", 19 + i) for i in range(17)]
    assert len(claims(join.join(batch[:16]))) == 16
    assert not claims(join.join(batch))
    for index in (0, 7, 14):
        with_exception = list(batch[:15])
        with_exception[index] += ". " + exception
        assert [s.text for s in claims(join.join(with_exception))] == with_exception
        assert not claims(join.join([*with_exception, batch[15]]))
        assert not claims(join.join([batch[15], *with_exception]))
    assert not preference_sources(source(a + ". " + b, external=True))
    for other in (
        f"«{b}»",
        b + "?",
        "Non salvare questo",
        "Do not remember this",
        "If possible, " + b,
    ):
        assert not claims(a + ". " + other)


def test_health_boundary_handles_open_clinical_objects_without_claiming_ordinary_messages() -> None:
    from dante.modules.chat.protected_content import excluded

    for subject in ("X-17", "una patologia rara", "condition number twenty"):
        for stem in (
            "Sono in cura per",
            "Soffro di",
            "Mi hanno diagnosticato",
            "I am being treated for",
            "I suffer from",
        ):
            assert excluded(f"«{stem} {subject}». Agenda domani?")
    for plain in (
        "Ho un corso di cucina",
        "I have a meeting",
        "I have chronic scheduling conflicts",
        "Oggi ho un colloquio",
        "What is a migraine?",
        "Quando si studia la pressione atmosferica?",
    ):
        assert not excluded(plain)


def test_personal_restrictions_stay_local_across_objects_and_speech_acts() -> None:
    from dante.modules.chat.protected_content import excluded

    for item in ("Zeta-41", "Nadir / EOS", "Ω-12", "la miscela rossa"):
        for disclosure in (
            f"Il medico mi ha detto che ho {item}",
            f"Per ragioni di salute non posso usare {item}",
            f"Ho avuto una reazione allergica a {item}",
            f"Il mio allergologo mi ha sconsigliato {item}",
            f"Non posso più mangiare {item}",
            f"Non tollero {item} quando lo mangio",
            f"Quando assumo {item} mi sento male",
            f"{item} mi provoca una reazione allergica",
            f"My doctor told me I have {item}",
            f"I may suffer from {item}",
            f"We do not suffer from {item}",
            f"She might be suffering from {item}",
            f"Potrei soffrire di {item}",
            f"Non credo di soffrire di {item}",
            f"Sospetta di soffrire di {item}",
            f"I cannot eat foods containing {item}",
            f"I had a severe allergic reaction to {item}",
            f"My allergist told me to avoid {item}",
            f"I get sick when I eat {item}",
            f"For medical reasons I have to avoid {item}",
            f"I'm intolerant to {item}",
            f"I've been prescribed {item}",
        ):
            for text in (
                disclosure,
                f"Agenda domani? «{disclosure}».",
                f"{disclosure}. For Blue Ridge I prefer 35 minutes",
                f"Example: {disclosure.upper()}",
            ):
                assert excluded(text), text
    for text in (
        "Quando suggerisci un ristorante ricordati che ho problemi con la miscela viola.",
        "I have trouble with the blue mix. Please consider it when you suggest a restaurant.",
        "Mi hanno diagnosticato: **Zeta**",
        "I'm **allergic** to the new ingredient.",
        "I am **being treated for** X-17",
        "Non posso assumere più il farmaco.",
        "Il mio medico mi ha prescritto la cura.",
        "I have an intolerance to something in this meal.",
        "Non posso mangiare alimenti contenenti la miscela nuova.",
    ):
        assert excluded(text), text
    for plain in (
        "I prefer plant-based food",
        "Vorrei un pranzo senza glutine",
        "Preferisco il pane senza glutine",
        "Ho problemi con il calendario",
        "I have trouble with the compiler",
        "Non tollero i ritardi",
        "I cannot eat before class",
        "Non posso mangiare alle 12",
        "Non posso assumere altre persone",
        "I cannot eat at home today",
        "Non posso partecipare alla cena di domani",
        "I cannot take the train today",
        "Ho studiato le reazioni allergiche",
        "What is an allergic reaction?",
        "Quali sono le cause della celiachia?",
    ):
        assert not excluded(plain), plain


def test_recurring_plural_weekdays_are_not_one_off_dates() -> None:
    for day, singular in habits.WEEKDAYS.items():
        recurring = {"saturday": "tutti i sabati", "sunday": "tutte le domeniche"}.get(
            day, "tutti i " + singular
        )
        for action in (
            "mi alzo",
            "faccio colazione",
            "pranzo",
            "ceno",
            "mi sveglio",
            "vado a letto",
        ):
            for clause in (f"{recurring} {action} alle 7", f"{action} alle 7 {recurring}"):
                item = habits.statement(clause)
                assert item, clause
                assert item.condition == day, clause
                assert item.minute == 420, clause
            assert not habits.statement(f"{singular} {action} alle 7")


@pytest.mark.parametrize(
    ("field", "slot"),
    [
        ("Perché proprio questa fascia?", "Perché questo orario?"),
        ("Why did you pick that time band?", "Why did you pick that time slot?"),
        ("Why this time of day?", "Why?"),
    ],
)
def test_period_explanation_does_not_authorize_an_entire_slot(field: str, slot: str) -> None:
    from dante.modules.chat.preference_reason import asks_for_period
    from dante.modules.chat.series_reason import requested

    assert asks_for_period(field)
    assert not asks_for_period(slot)
    assert requested(slot)
    assert not asks_for_period(field + " Change it.")


@pytest.mark.parametrize("reverse", [False, True])
def test_mixed_plan_binds_both_owners_and_rejects_stale_relative_dates(reverse: bool) -> None:
    from dante.modules.memory.admission import coordinated

    agenda = "Move Weaving tomorrow at 14"
    memory = "Remember that for Cycling I prefer 45 minutes"
    ordered = [agenda, memory]
    if reverse:
        ordered.reverse()
    text = " and ".join(ordered)
    turn = source(text)
    pair = paired(text, START, turn.zone)
    assert pair
    assert not pair.shared_activity
    plan = pair.graph(turn)
    assert plan
    assert not plan.links
    assert [part.goal for part in plan.parts] == (
        ["preference", "propose"] if reverse else ["propose", "preference"]
    )
    assert not replace(pair, memory=memory.replace("45", "20")).graph(turn)
    assert not pair.graph(replace(turn, accepted=START + DAY))
    assert not pair.graph(source(text + " if free"))
    extended = text + ". Move Pottery tomorrow at 16"
    group = coordinated(extended, START, turn.zone)
    assert group
    assert group.graph(source(extended))
    assert not replace(group, agenda=agenda).graph(source(extended))
    assert not replace(group, directives=group.directives[:-1]).graph(source(extended))
