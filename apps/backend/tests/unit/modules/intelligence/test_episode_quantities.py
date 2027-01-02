"""Only structured linguistic output and the future producer are simulated."""

import json
from dataclasses import replace
from datetime import UTC, datetime
from fractions import Fraction
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.interpretation import (
    Answer,
    Candidate,
    Limits,
    Terminal,
    interpret,
    prepare_view,
)
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.application.turn_graph import prepare
from dante.modules.intelligence.contracts.bounded_json import Bounds
from dante.modules.memory.contributions import Scope
from dante.modules.memory.episode_quantities import (
    Reading,
    Summary,
    corroborate,
    reconcile,
    reported,
    reported_from_turn,
)
from dante.modules.memory.measurements import Unit
from dante.modules.memory.source_derivations import Ref
from dante.modules.memory.source_identity import Cut

CUT = Cut(Scope(uuid7(), uuid7(), 7, uuid7()), uuid7(), uuid7(), True)
LIMITS = Limits(Bounds(16384, 10, 1024, 64), 12, 100, 16384, 32000, 4096, 1024, 5000, 100)


def proposal(
    language: str,
    message: str,
    value: str,
    position: int,
    act: str = "report",
    *,
    segment_offset: int = 0,
) -> Candidate:
    padding = ["Unrelated. " if language == "en" else "Altro. "] * 100
    padding.insert(position, message + ". ")
    turn = prepare(
        "".join(padding),
        owner=CUT.scope.account,
        branch=uuid7(),
        request=uuid7(),
        revision=3,
        accepted=datetime(2026, 1, 1, tzinfo=UTC),
        zone="Europe/Rome",
        locale=language,
    )
    view = prepare_view(turn, Profile.MEMORY, uuid7(), LIMITS, allowed=True)
    data = {
        "profile": "memory_claim_v1",
        "claims": [
            {
                "local": "x",
                "kind": "episode",
                "act": act,
                "anchors": [
                    {
                        "segment": f"s{position + 1 + segment_offset}",
                        "quote": value,
                        "role": "value",
                    }
                ],
            }
        ],
        "links": [],
    }
    return interpret(
        view,
        Answer(view.binding, Terminal.COMPLETE, json.dumps(data).encode()),
        allowed=True,
        current=turn,
        elapsed_ms=1,
    )


@pytest.mark.parametrize(
    ("language", "message", "quote", "code", "amount"),
    [
        ("it", "Ho corso altri 3,2 km", "3,2 km", "km", Fraction(16, 5)),
        ("en", "I ran another 3.2 km", "3.2 km", "km", Fraction(16, 5)),
        ("it", "Ho raccolto ancora 17,8 kg", "17,8 kg", "kg", Fraction(89, 5)),
        ("en", "I printed 167 sheets", "167 sheets", "sheets", Fraction(167)),
    ],
)
@pytest.mark.parametrize("position", [0, 51, 100])
def test_unresolved_report_is_not_an_extra_native_result(
    language: str, message: str, quote: str, code: str, amount: Fraction, position: int
) -> None:
    candidate = proposal(language, message, quote, position)
    unit = Unit(code, uuid7(), uuid7())
    claim = reported(CUT, candidate.intake, candidate, unit)
    assert claim
    assert claim.amount == amount
    assert claim.episode is None
    recorded = Reading(CUT, Ref(uuid7(), uuid7()), amount, unit, uuid7())
    expected = frozenset({claim.origin, recorded.origin})
    pending = reconcile(
        CUT, (claim, recorded), unit, expected=expected, current=lambda c: c == CUT, limit=2
    )
    assert not pending.complete
    assert pending.confirmed == amount
    assert pending.pending == {claim.origin}
    with pytest.raises(PermissionError):
        corroborate(claim, recorded, authorized=lambda *_: False)
    assert reported(CUT, replace(candidate.intake, revision=4), candidate, unit) is None
    assert (
        reported(
            replace(CUT, scope=replace(CUT.scope, account=uuid7())),
            candidate.intake,
            candidate,
            unit,
        )
        is None
    )


@pytest.mark.parametrize(
    ("message", "quote", "act"),
    [
        ("Ho fatto 13 km", "3 km", "report"),
        ("Ho fatto 3 km", "3 km", "hypothetical"),
        ("Ho fatto 3 km", "3 km", "retract"),
        ("Ho fatto 3 km", "3 km", "unresolved"),
        ("Ho fatto 3 km", "3 km", "remember"),
        ("Ho fatto 3.2 km", "3.2 km", "report"),
    ],
)
def test_invalid_or_unrelated_candidates_cannot_supply_a_quantity(
    message: str, quote: str, act: str
) -> None:
    data = proposal("it", message, quote, 0, act)
    assert reported(CUT, data.intake, data, Unit("km", uuid7(), uuid7())) is None


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("position", [0, 100])
def test_incremental_and_rebuilt_measurements_agree_at_every_transition(
    language: str, position: int
) -> None:
    metres = Unit("m", uuid7(), uuid7())
    km = Unit("km", metres.dimension, uuid7(), Fraction(1000))
    first = Reading(CUT, Ref(uuid7(), uuid7()), Fraction(3500), metres, uuid7())
    corrected = replace(first, origin=replace(first.origin, version=uuid7()), amount=Fraction(3200))
    second = Reading(CUT, Ref(uuid7(), uuid7()), Fraction(16, 5), km, uuid7())
    quote = "3,2 km" if language == "it" else "3.2 km"
    candidate = proposal(
        language, ("Altri " if language == "it" else "Another ") + quote, quote, position
    )
    claim = reported(CUT, candidate.intake, candidate, km)
    assert claim
    linked = corroborate(
        claim, second, authorized=lambda c, a, b: (c, a, b) == (CUT, claim.origin, second.origin)
    )
    # Every notification triggers a read of authoritative material versions.
    steps: list[tuple[tuple[Reading, ...], tuple[Reading, ...], int, int | None, bool]] = [
        ((), (), 0, None, False),
        ((first,), (first,), 1, 3500, True),
        ((first,), (first, first, first), 1, 3500, True),
        ((corrected,), (corrected, first), 1, 3200, True),
        ((corrected,), (first, corrected, first), 1, 3200, True),
        ((corrected, second), (second, corrected), 2, 6400, True),
        ((corrected, second, claim), (claim, corrected, second), 2, 6400, False),
        ((corrected, second, linked), (corrected, second, linked, corrected), 2, 6400, True),
        ((corrected, second, linked), (corrected, second, linked), 2, 6400, True),
        ((second, linked), (corrected, second, linked), 1, 3200, True),
    ]
    for canonical, deliveries, count, total, complete in steps:
        inventory = frozenset(r.origin for r in canonical)
        for delivery in (canonical, deliveries, tuple(reversed(deliveries)) * 2):
            result = reconcile(
                CUT, delivery, metres, expected=inventory, current=lambda c: c == CUT, limit=10
            )
            assert result.complete is complete
            assert result.confirmed == total
            assert len({key for key, _ in result.evidence}) == count
            assert result.evidence == {
                (r.episode, r.origin) for r in canonical if r.episode is not None
            }
            assert result.pending == {r.origin for r in canonical if r.episode is None}
    with pytest.raises(ValueError, match="incomplete inventory"):
        reconcile(
            CUT,
            (first,),
            metres,
            expected=frozenset({corrected.origin}),
            current=lambda _: True,
            limit=2,
        )
    with pytest.raises(ValueError, match="conflicting episode"):
        corroborate(claim, first, authorized=lambda *_: True)
    with pytest.raises(ValueError, match="conflicting revision"):
        reconcile(
            CUT,
            (first, replace(first, amount=Fraction(1))),
            metres,
            expected=frozenset({first.origin}),
            current=lambda _: True,
            limit=2,
        )
    checks = iter([True, False])
    with pytest.raises(PermissionError):
        reconcile(
            CUT,
            (first,),
            metres,
            expected=frozenset({first.origin}),
            current=lambda _: next(checks),
            limit=2,
        )


def test_a_link_is_not_an_independent_measurement_after_correction_or_withdrawal() -> None:
    unit = Unit("units", uuid7(), uuid7())
    original = Reading(CUT, Ref(uuid7(), uuid7()), Fraction(9), unit, uuid7())
    statement = Reading(CUT, Ref(uuid7(), uuid7()), Fraction(9), unit, None)
    linked = corroborate(statement, original, authorized=lambda *_: True)
    corrected = replace(
        original, origin=replace(original.origin, version=uuid7()), amount=Fraction(8)
    )
    for rows in [(linked,), (linked, corrected), (corrected, linked)]:
        result = reconcile(
            CUT,
            rows,
            unit,
            expected=frozenset(r.origin for r in rows),
            current=lambda _: True,
            limit=2,
        )
        assert not result.complete
        assert result.pending == {statement.origin}
        assert result.confirmed == (8 if corrected in rows else None)


def test_only_certified_disjoint_slots_compete_with_the_final_amount() -> None:
    from dante.modules.memory.source_derivations import Observation

    base = Unit("u", uuid7(), uuid7())
    small = Unit("v", base.dimension, uuid7(), Fraction(1, 3))
    episode, other = uuid7(), uuid7()
    whole = Reading(CUT, Ref(uuid7(), uuid7()), Fraction(4), base, episode)
    second = replace(whole, origin=Ref(uuid7(), uuid7()), episode=other)
    for count in (1, 2, 3, 11):
        parts = tuple(
            Reading(CUT, Ref(uuid7(), uuid7()), Fraction(12, count), small, episode, part=uuid7())
            for _ in range(count)
        )
        coverage = frozenset(Observation(episode, p.part) for p in parts if p.part is not None)
        statement = replace(
            whole, origin=Ref(uuid7(), uuid7()), episode=None, amount=Fraction(4, count)
        )
        linked = corroborate(statement, parts[0], authorized=lambda *_: True)
        assert linked.part == parts[0].part

        def read(
            *items: Reading, certified: bool = True, slots: frozenset[Observation] = coverage
        ) -> Summary:
            return reconcile(
                CUT,
                items,
                base,
                expected=frozenset(r.origin for r in items),
                current=lambda c: c == CUT,
                limit=64,
                partitions=slots if certified else frozenset(),
            )

        for rows in (parts, (*parts, whole, linked), (whole, *reversed(parts), *parts)):
            result = read(second, *rows)
            assert result.complete
            assert result.confirmed == 8
            assert len(result.evidence) == len({second.origin, *(x.origin for x in rows)})
        partial = read(second, *parts[1:])
        assert partial.confirmed == 4
        assert not partial.complete
        assert partial.uncovered == {episode}
        unqualified = read(whole, *parts, certified=False)
        assert unqualified.confirmed == 4
        assert not unqualified.complete
        assert unqualified.pending == {part.origin for part in parts}
        detached = read(replace(linked, part=None), *parts)
        assert detached.pending == {linked.origin}
        assert detached.confirmed == 4
        assert not detached.complete
        with pytest.raises(ValueError, match="conflicting episode"):
            read(*parts, replace(whole, amount=Fraction(8)))
        with pytest.raises(ValueError, match="conflicting episode"):
            read(*parts, replace(parts[0], origin=Ref(uuid7(), uuid7()), amount=Fraction(0)))
        with pytest.raises(ValueError, match="conversion"):
            read(whole, replace(second, unit=replace(base, scale=Fraction(2))))
        with pytest.raises(ValueError, match="inventory"):
            reconcile(
                CUT,
                (),
                base,
                expected=frozenset(),
                current=lambda _: True,
                limit=count - 1,
                partitions=coverage,
            )


@pytest.mark.parametrize(
    ("language", "message", "quote"),
    [
        ("it", "Ho intenzione di percorrere 3 km", "3 km"),
        ("en", "I plan to walk 3 km", "3 km"),
        ("en", "Today I walked 3 km yesterday", "3 km"),
        ("it", "Ho contato 1 200 pezzi", "200 pezzi"),
        ("it", "Ho corso - 3 km", "3 km"),
        ("it", "Ho corso \u22123 km", "3 km"),
        ("it", "Ho corso 3 km/h", "3 km"),
        ("it", "Ho corso 3 km\u00b2", "3 km"),
        ("en", "I measured 3 km / hour", "3 km"),
        ("en", "I measured 2e3 km", "3 km"),
        ("en", "I walked 1/3 km", "3 km"),
        ("en", "I walked 1/ 3 km", "3 km"),
        ("en", "I measured 3 km-long", "3 km"),
        ("en", "Did I walk 3 km?", "3 km"),
        ("it", "Non ho corso 3 km", "3 km"),
        ("en", "I didn't walk 3 km", "3 km"),
        ("it", "Ho corso 3 km o 5 km", "3 km"),
        ("en", "I covered 3 km and 2 miles", "3 km"),
        ("it", "Ho corso 3 km se il GPS funziona", "3 km"),
        ("en", "I would have covered 3 km", "3 km"),
        ("it", "Mia figlia ha corso 3 km", "3 km"),
        ("en", "She ran 3 km", "3 km"),
    ],
)
def test_unbound_or_partial_quantity_is_not_a_measurement(
    language: str, message: str, quote: str
) -> None:
    candidate = proposal(language, message, quote, 51)
    code = quote.split()[-1]
    assert reported(CUT, candidate.intake, candidate, Unit(code, uuid7(), uuid7())) is None
    assert reported_from_turn(CUT, candidate.intake, Unit(code, uuid7(), uuid7())) is None


def test_quantity_revalidates_every_anchor_and_the_source_partition() -> None:
    candidate = proposal("en", "I printed 3 sheets", "3 sheets", 51)
    unit = Unit("sheets", uuid7(), uuid7())
    (value,) = candidate.anchors
    turn = candidate.intake
    source = turn.segments[51]
    subject = replace(value, role="subject", start=source.start + source.text.index("I"), quote="I")
    target = replace(
        value, role="target", start=source.start + source.text.index("printed"), quote="printed"
    )
    linked = replace(candidate, anchors=(subject, target, value))
    assert reported(CUT, turn, linked, unit)
    for anchors in (
        (replace(subject, start=subject.start + 1), target, value),
        (subject, replace(target, quote="walked"), value),
        (subject, replace(target, quote="print"), value),
        (replace(target, quote="I", start=subject.start), value),
        (subject, subject, value),
        (replace(target, role="subject"), value),
        (replace(value, role="subject"), value),
        (replace(subject, start=True), target, value),
    ):
        assert reported(CUT, turn, replace(candidate, anchors=anchors), unit) is None
    changed = replace(source, ref="new")
    altered = replace(turn, segments=(*turn.segments[:51], changed, *turn.segments[52:]))
    forged = replace(candidate, intake=altered, anchors=(replace(value, segment="new"),))
    assert reported(CUT, altered, forged, unit) is None


def test_episode_binding_cannot_override_a_conflicting_conversion_or_revision() -> None:
    unit = Unit("steps", uuid7(), uuid7())
    observation = Reading(CUT, Ref(uuid7(), uuid7()), Fraction(8), unit, uuid7())
    statement = Reading(
        CUT, Ref(uuid7(), uuid7()), Fraction(4), replace(unit, scale=Fraction(2)), None
    )
    with pytest.raises(ValueError, match="conversion"):
        corroborate(statement, observation, authorized=lambda *_: True)
    orphan = replace(statement, unit=unit, corroborates=observation.origin, amount=Fraction(8))
    with pytest.raises(PermissionError):
        corroborate(orphan, observation, authorized=lambda *_: True)


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("code", ["kg", "m\u00b2", "km/h", "kWh", "%", "sheets"])
def test_declared_unit_is_opaque_and_independent_of_report_position(
    language: str, code: str
) -> None:
    quantity = ("4,25" if language == "it" else "4.25") + " " + code
    lead, day = ("Ho registrato", "ieri") if language == "it" else ("I recorded", "yesterday")
    unit = Unit(code, uuid7(), uuid7())
    for message in (f"{day}, {lead} {quantity}", f"{lead} {quantity} {day}", f"{lead} {quantity}"):
        candidate = proposal(language, message, quantity, 51)
        pending = reported(CUT, candidate.intake, candidate, unit)
        assert pending
        assert pending.amount == Fraction(17, 4)
        assert pending.episode is None
        assert pending.unit == unit
        assert reported_from_turn(CUT, candidate.intake, unit) == pending


@pytest.mark.parametrize(
    ("language", "statement", "limit"),
    [
        ("it", "Ho percorso 19 km", "Anzi erano miglia"),
        ("it", "Ho percorso 19 km", "Non registrare questo"),
        ("it", "Ho percorso 19 km", "Era mia sorella"),
        ("it", "Ho percorso 19 km", "Correzione: 12 km"),
        ("it", "Ho percorso 19 km", "Era solo un esempio"),
        ("en", "I walked 19 km", "Actually it was miles"),
        ("en", "I walked 19 km", "Do not save this"),
        ("en", "I walked 19 km", "It was my brother"),
        ("en", "I walked 19 km", "Correction: 21 km"),
        ("en", "I walked 19 km", "Only if the tracker is correct"),
    ],
)
def test_a_quantity_cannot_drop_a_limit_outside_the_selected_segment(
    language: str, statement: str, limit: str
) -> None:
    unit = Unit("km", uuid7(), uuid7())
    for position in (0, 51, 100):
        direct = proposal(language, statement, "19 km", position)
        assert reported(CUT, direct.intake, direct, unit)
        for offset, text in enumerate((statement + ". " + limit, limit + ". " + statement)):
            partial = proposal(language, text, "19 km", position, segment_offset=offset)
            assert reported(CUT, partial.intake, partial, unit) is None
            assert reported_from_turn(CUT, partial.intake, unit) is None


@pytest.mark.parametrize(
    "text",
    [
        "I wanted 19 km",
        "I had planned 19 km",
        "I planned 19 km",
        "I imagined 19 km",
        "I expected 19 km",
        "I estimated 19 km",
        "I have predicted 19 km",
        "Ho desiderato 19 km",
        "Ho voluto 19 km",
        "Ho previsto 19 km",
        "Ho stimato 19 km",
        "Ho ipotizzato 19 km",
        "Ho pianificato 19 km",
        "I saw Sam run 19 km",
        "I heard she walked 19 km",
        "I might have done 19 km",
        "Ho visto Luca correre 19 km",
        "Ho chiesto a Lea di fare 19 km",
        "Ho sentito che ha percorso 19 km",
        "I want to run 19 km",
    ],
)
def test_first_person_reporting_someone_else_does_not_establish_a_quantity(text: str) -> None:
    claim = proposal("it" if text.startswith("Ho") else "en", text, "19 km", 0)
    assert reported(CUT, claim.intake, claim, Unit("km", uuid7(), uuid7())) is None


@pytest.mark.parametrize(
    ("language", "source", "changed"),
    [
        ("it", "Oggi ho percorso 19 km", "Ieri ho percorso 19 km"),
        ("en", "I walked 19 km", "I cycled 19 km"),
        ("it", "Ho corso 19 km", "Ho corso 19 km"),
        ("en", "I walked 19 km", "I walked 19 km"),
    ],
)
def test_equal_amount_and_offsets_do_not_transfer_the_episode_link(
    language: str,
    source: str,
    changed: str,
) -> None:
    unit = Unit("km", uuid7(), uuid7())
    declared = proposal(language, source, "19 km", 51)
    edited = proposal(
        language, changed, "19 km", 51, act="declare" if source == changed else "report"
    )
    turn = replace(edited.intake, request=declared.intake.request, branch=declared.intake.branch)
    first = reported(CUT, declared.intake, declared, unit)
    later = reported(CUT, turn, replace(edited, intake=turn), unit)
    assert first
    assert later
    assert first.origin == later.origin
    assert first.amount == later.amount
    witness = Reading(CUT, Ref(uuid7(), uuid7()), first.amount, unit, uuid7())
    linked = corroborate(first, witness, authorized=lambda *_: True)
    changed_link = replace(linked, statement=later.statement)
    result = reconcile(
        CUT,
        (witness, changed_link),
        unit,
        expected=frozenset({witness.origin, linked.origin}),
        current=CUT.__eq__,
        limit=2,
    )
    assert result.pending == {first.origin}
    assert result.confirmed == witness.amount


def test_report_cannot_substitute_equal_looking_source_metadata() -> None:
    from typing import Any
    from zoneinfo import ZoneInfo

    claim = proposal("it", "Ho percorso 19 km", "19 km", 0)
    unit = Unit("km", uuid7(), uuid7())
    first, *rest = claim.intake.segments
    raw_mode: Any = first.mode.value
    raw_profile: Any = claim.profile.value
    turn = replace(
        claim.intake, accepted=datetime(2027, 10, 31, 2, 15, tzinfo=ZoneInfo("Europe/Rome"))
    )
    claim = replace(claim, intake=turn)
    first_hour = reported(CUT, turn, claim, unit)
    assert first_hour
    assert first_hour.statement
    later = replace(turn, accepted=turn.accepted.replace(fold=1))
    second_hour = reported(CUT, later, replace(claim, intake=later), unit)
    assert second_hour
    assert second_hour.statement
    assert second_hour.statement.accepted != first_hour.statement.accepted
    native_row = Reading(
        CUT, Ref(uuid7(), uuid7()), first_hour.amount, unit, uuid7(), observation=uuid7()
    )
    link = corroborate(first_hour, native_row, authorized=lambda *_: True)
    for info, observation in (
        (second_hour.statement, native_row.observation),
        (replace(first_hour.statement, anchors=()), native_row.observation),
        (first_hour.statement, uuid7()),
    ):
        result = reconcile(
            CUT,
            (replace(link, statement=info), replace(native_row, observation=observation)),
            unit,
            expected=frozenset({link.origin, native_row.origin}),
            current=CUT.__eq__,
            limit=2,
        )
        assert result.pending == {link.origin}
        assert result.confirmed == first_hour.amount
    for altered in (
        replace(turn, accepted=turn.accepted.replace(fold=1)),
        replace(turn, segments=(replace(first, start=False), *rest)),
        replace(turn, segments=(replace(first, mode=raw_mode), *rest)),
    ):
        assert reported(CUT, turn, replace(claim, intake=altered), unit) is None
    assert reported(CUT, turn, replace(claim, profile=raw_profile), unit) is None


def test_episode_confirmation_expires_independently_of_the_native_reading() -> None:
    unit = Unit("units", uuid7(), uuid7())
    original = Reading(CUT, Ref(uuid7(), uuid7()), Fraction(13), unit, uuid7())
    claim = Reading(CUT, Ref(uuid7(), uuid7()), original.amount, unit, None)
    checks = []
    permitted = True

    def allowed(c: Cut, a: Ref, b: Ref) -> bool:
        checks.append((c, a, b))
        return permitted and (c, a, b) == (CUT, claim.origin, original.origin)

    linked = corroborate(claim, original, authorized=allowed)

    def read(pair: Reading, witness: Reading = original) -> Summary:
        return reconcile(
            CUT,
            (pair, witness, pair),
            unit,
            expected=frozenset({pair.origin, witness.origin}),
            current=CUT.__eq__,
            limit=3,
        )

    assert read(linked).complete
    permitted = False
    denied = read(linked)
    assert not denied.complete
    assert denied.pending == {claim.origin}
    assert denied.confirmed == original.amount
    assert denied.evidence == {(original.episode, original.origin)}
    for changed in (replace(unit, scale=Fraction(2)), replace(unit, dimension=uuid7())):
        assert read(replace(linked, unit=changed)) == denied
    permitted = True
    assert not read(replace(claim, episode=original.episode, corroborates=original.origin)).complete
    assert not read(replace(linked, origin=Ref(uuid7(), uuid7()))).complete
    moved = replace(original, episode=uuid7())
    assert not read(replace(linked, episode=moved.episode), moved).complete
    assert set(checks) == {(CUT, claim.origin, original.origin)}
    changes = iter((True, True, False))
    interrupted = corroborate(claim, original, authorized=lambda *_: next(changes))
    with pytest.raises(PermissionError):
        read(interrupted)


def test_partial_authority_or_mutable_inventory_cannot_license_a_measurement() -> None:
    from typing import Any

    truthy: Any = 1
    unit = Unit("kg", uuid7(), uuid7())
    sample = Reading(CUT, Ref(uuid7(), uuid7()), Fraction(4), unit, uuid7())
    text = Reading(CUT, Ref(uuid7(), uuid7()), sample.amount, unit, None)
    with pytest.raises(PermissionError):
        corroborate(text, sample, authorized=lambda *_: truthy)
    refs: Any = {sample.origin}
    with pytest.raises(ValueError, match="invalid inventory"):
        reconcile(CUT, (sample,), unit, expected=refs, current=CUT.__eq__, limit=1)
    with pytest.raises(PermissionError):
        reconcile(CUT, (sample,), unit, expected=frozenset(refs), current=lambda _: truthy, limit=1)


@pytest.mark.parametrize("split", [False, True])
def test_one_native_observation_cannot_fill_distinct_positions(split: bool) -> None:
    from dante.modules.memory.source_derivations import Observation

    unit = Unit("units", uuid7(), uuid7())
    episode = uuid7()
    first = Reading(
        CUT,
        Ref(uuid7(), uuid7()),
        Fraction(4),
        unit,
        episode,
        part=uuid7() if split else None,
        observation=uuid7(),
    )
    copied = replace(first, origin=Ref(uuid7(), uuid7()))
    moved = replace(copied, episode=episode if split else uuid7(), part=uuid7() if split else None)
    other = replace(moved, observation=uuid7())

    def total(*rows: Reading, allowed: tuple[Reading, ...] | None = None) -> Summary:
        active = allowed or rows
        return reconcile(
            CUT,
            rows,
            unit,
            expected=frozenset(r.origin for r in active),
            current=CUT.__eq__,
            limit=len(rows),
            partitions=frozenset(
                Observation(r.episode, r.part) for r in active if r.part and r.episode
            ),
        )

    for left, right in ((first, moved), (moved, first)):
        with pytest.raises(ValueError, match="conflicting observation identity"):
            total(left, right, left)
        assert total(left, right, left, allowed=(left,)).confirmed == 4
    assert total(first, copied, first).confirmed == 4
    assert total(first, other, first).confirmed == 8


@pytest.mark.parametrize(
    ("lang", "text", "code", "amount"),
    [
        ("it", "Ho stampato 25 fogli.", "fogli", Fraction(25)),
        ("it", "Ho letto 20 pagine", "pagine", Fraction(20)),
        ("it", "Ho letto che ha corso 20 km", "km", None),
        ("en", "I measured 4.125m²", "m²", Fraction(33, 8)),
        ("it", "Oggi ho misurato 4,25 km/h", "km/h", Fraction(17, 4)),
        ("en", "Yesterday, I measured 4 2km", "2km", Fraction(4)),
        ("it", "Ho contato 42km", "2km", None),
        ("en", "I measured 45%", "%", Fraction(45)),
        ("it", "Ho contato 4,2 kWh. Ho contato 3 kWh.", "kWh", None),
        ("en", "I counted 3,2 pieces", "pieces", None),
        ("it", "Ho percorso 2.3 km", "km", None),
        ("it", "Traduci: «Ho percorso 4 km»", "km", None),
        ("en", "I walked 12 km. I meant miles.", "km", None),
        ("it", "«Ho percorso 4 km»", "km", None),
        ("en", "I need 2 sheets", "sheets", None),
        ("it", "Ho bisogno di 4 fogli", "fogli", None),
        ("en", "I measured 4 km/h", "km", None),
        ("it", "Ho percorso 23 km", "km", Fraction(23)),
    ],
)
def test_literal_quantity_is_exhaustive_and_not_an_episode(
    lang: str, text: str, code: str, amount: Fraction | None
) -> None:
    unit = Unit(code, uuid7(), uuid7())
    turn = prepare(
        text,
        request=uuid7(),
        owner=CUT.scope.account,
        branch=uuid7(),
        revision=13,
        accepted=datetime.now(UTC),
        zone="Europe/Rome",
        locale=lang,
    )
    for invalid in (replace(turn, owner=uuid7()), replace(turn, revision=14)):
        assert reported_from_turn(CUT, invalid, unit) is None
    assert reported_from_turn(replace(CUT, complete=False), turn, unit) is None
    claim = reported_from_turn(CUT, turn, unit)
    if amount is None:
        assert claim is None
    else:
        assert claim
        assert claim.amount == amount
        assert claim.episode is None
        assert claim.statement
        assert claim.statement.request == turn.request
        assert claim == reported_from_turn(CUT, turn, unit)


@pytest.mark.parametrize(
    ("locale", "text", "statement"),
    [
        (
            "it",
            "Per Lettura del 2026-01-07 ho letto 20 pagine, a quanto sono arrivato?",
            "ho letto 20 pagine",
        ),
        (
            "it",
            "Ho stampato 9 fogli per Copie di ieri. Quanto fa in totale?",
            "Ho stampato 9 fogli",
        ),
        (
            "en",
            "For Printing on 2026-01-07 I printed 9 sheets. What is my total?",
            "I printed 9 sheets",
        ),
        ("en", "I measured 1.75 kg for Harvest yesterday, what's the total?", "I measured 1.75 kg"),
        ("it", "Traduci: Per Lettura di oggi ho letto 20 pagine, a quanto sono arrivato?", None),
        ("it", "Per Nuoto di oggi ho fatto 20 vasche", None),
        (
            "it",
            "Per Nuoto di ieri ho fatto altre 20 vasche, quanto fa in totale?",
            "ho fatto altre 20 vasche",
        ),
        (
            "it",
            "Per Nuoto di ieri ho fatto 20 vasche già registrate, quanto fa in totale?",
            "ho fatto 20 vasche",
        ),
        (
            "it",
            "Per Nuoto di ieri ho fatto 20 vasche già registrate ma forse no, quanto fa in totale?",
            None,
        ),
        (
            "en",
            "For Training yesterday I ran 3 miles in addition to the recorded total, what is my total?",
            "I ran 3 miles",
        ),
        (
            "en",
            "For Training yesterday I ran 3 miles in addition to the recorded total or less, what is my total?",
            None,
        ),
        (
            "en",
            "For Swimming yesterday I swam another 6 laps. What's the total?",
            "I swam another 6 laps",
        ),
        ("en", "For Swimming today I already recorded 6 laps. What's the total?", None),
        ("en", "For Swimming on 2026-02-31 I swam 6 laps. What's the total?", None),
        ("en", "For Swimming today I swam 6 laps. What's the total? Don't count them.", None),
        (
            "it",
            "Per Lettura di oggi e per Cucina di ieri ho letto 20 pagine. Qual è il totale?",
            None,
        ),
    ],
)
def test_total_separates_current_scope_without_losing_the_literal(
    locale: str, text: str, statement: str | None
) -> None:
    from dante.modules.chat.quantity_reports import total_request

    now = datetime(2026, 1, 8, tzinfo=UTC)
    source = prepare(
        text,
        request=uuid7(),
        owner=uuid7(),
        branch=uuid7(),
        revision=3,
        accepted=now,
        zone="Europe/Rome",
        locale=locale,
    )
    query = total_request(source, now.date())
    if not statement:
        assert query is None
    else:
        assert query
        assert query.day.isoformat() == "2026-01-07"
        assert text[query.start : query.end] == statement


@pytest.mark.parametrize(
    ("message", "choice"),
    [
        ("  sono quelle già registrate. ", "recorded"),
        ("Già registrati!", "recorded"),
        ("They\u2019re already recorded.", "recorded"),
        ("sono IN PIÙ", "additional"),
        ("In addition", "additional"),
        ("They're extra", "additional"),
        ("sì", None),
        ("Already recorded or additional?", None),
        ("in più, registrale", None),
        ("Non sono già registrati", None),
        ("additional 20", None),
        ("«in più»", None),
    ],
)
def test_total_choice_is_an_explicit_standalone_answer(message: str, choice: str | None) -> None:
    from dante.modules.chat.quantity_reports import decision

    assert decision(message) == choice


def test_total_preserves_exact_decimal_places_and_separates_the_native_share() -> None:
    from dante.modules.chat.quantity_reports import Comparison, reply_stamp

    comparison = Comparison(
        uuid7(), Fraction("123456789012345678901234567890.0001"), Fraction("0.00009"), "kWh"
    )
    assert comparison.display("additional", True) == (
        "123456789012345678901234567890,00019 kWh in tutto, di cui "
        "123456789012345678901234567890,0001 kWh nel registro."
    )
    assert (
        comparison.display("recorded", False)
        == "Recorded total: 123456789012345678901234567890.0001 kWh."
    )
    assert replace(comparison, recorded=Fraction(0)).display("recorded", True) == (
        "Ricontrolla il dato registrato prima di calcolare il totale."
    )
    parent, turn = uuid7(), uuid7()
    stamp = reply_stamp(comparison.basis, parent, turn, "additional")
    assert stamp != reply_stamp(comparison.basis, turn, parent, "additional")
    assert stamp != reply_stamp(comparison.basis, parent, turn, "already recorded")
    assert stamp != reply_stamp(uuid7(), parent, turn, "additional")


@pytest.mark.parametrize(
    ("locale", "scope", "report", "ask"),
    [
        ("it", "Per Raccolta 7 di ieri", "Ho raccolto 12,25 kg", "A quanto sono arrivata?"),
        ("en", "For Orchard 3 on 2026-01-07", "I picked 12.25 kg", "What's my total?"),
    ],
)
def test_total_keeps_the_literal_across_clause_orders(
    locale: str, scope: str, report: str, ask: str
) -> None:
    from itertools import permutations

    from dante.modules.chat.quantity_reports import total_request

    now = datetime(2026, 1, 8, tzinfo=UTC)
    for parts in permutations((scope, report, ask)):
        for split in (". ", "\n", "; "):
            message = "".join(
                part + ("" if i == 2 else (" " if part.endswith("?") else split))
                for i, part in enumerate(parts)
            )
            turn = prepare(
                message,
                request=uuid7(),
                owner=uuid7(),
                branch=uuid7(),
                revision=3,
                accepted=now,
                zone="Europe/Rome",
                locale=locale,
            )
            found = total_request(turn, now.date())
            assert found, message
            assert found.day.isoformat() == "2026-01-07"
            assert message[found.start : found.end] == report
            assert found.start == message.index(report)
            assert found.relation is None


@pytest.mark.parametrize(
    "message",
    [
        "Per Raccolta di ieri ho raccolto 4 kg oggi. Qual è il totale?",
        "For Orchard on 2026-01-07 I picked 4 kg today. What is my total?",
        "A quanto sono arrivata? Per Raccolta di ieri ho raccolto 4 kg. Non contarli.",
        "Per Raccolta di ieri ho raccolto 4 kg. A quanto sono arrivata? E per Domani?",
        "For Orchard yesterday what is my total? I picked 4 kg. What is my total?",
        "I picked 4 kg. What is my total? For Orchard yesterday and for Pond today",
        "Per Raccolta di ieri ho raccolto 4 kg? Qual è il totale?",
        "«For Orchard yesterday I picked 4 kg». What is my total?",
    ],
)
def test_total_never_discards_conflicting_or_unassigned_clauses(message: str) -> None:
    from dante.modules.chat.quantity_reports import total_request

    now = datetime(2026, 1, 8, tzinfo=UTC)
    turn = prepare(
        message,
        request=uuid7(),
        owner=uuid7(),
        branch=uuid7(),
        revision=1,
        accepted=now,
        zone="Europe/Rome",
        locale="it",
    )
    assert total_request(turn, now.date()) is None


@pytest.mark.parametrize(
    ("reply", "it", "valid"),
    [
        ("I 12,50 kWh sono in più", True, True),
        ("Questi sono già compresi nel totale registrato", True, True),
        ("Those 12.5 kWh are additional", False, True),
        ("These are already included in the recorded total", False, True),
        ("12.500 kWh is extra", False, True),
        ("The 12.5 kWh are already recorded.", False, True),
        ("I 12.50 kWh sono in più", True, False),
        ("The 12.5 KWH are additional", False, False),
        ("Those 99 kWh are additional", False, False),
        ("I 12,50 Wh sono in più", True, False),
        ("12,5 kWh e 1 kWh sono in più", True, False),
        ("These are not additional", False, False),
        ("Those 12.5 kWh are additional, record them", False, False),
        ("The 12.5 kWh are already recorded?", False, False),
        ("Sono in più solo se hai contato quelli di oggi", True, False),
        ("12,5 kWh non sono in più", True, False),
    ],
)
def test_answer_binds_only_the_reported_share_and_exact_native_scale(
    reply: str, it: bool, valid: bool
) -> None:
    from dante.modules.chat.quantity_reports import Comparison, clarification

    result = Comparison(uuid7(), Fraction(99), Fraction(25, 2), "kWh")
    link = clarification(reply)
    assert (link is not None and link.refers_to(result, it)) is valid


@pytest.mark.parametrize(
    ("extra", "relation"),
    [
        ("Sono in più.", "additional"),
        ("Quelle sono già registrate.", "recorded"),
        ("Quelle sono in più. Sono già registrate.", None),
        ("Erano in più se completavo il turno.", None),
        ("Sono in più?", None),
        ("Non sono in più.", None),
        ("Sono in più. Registrale.", None),
        ("Ho segnato 17 unità. Sono in più.", None),
    ],
)
def test_pronoun_requires_one_whole_earlier_quantity(extra: str, relation: str | None) -> None:
    from dante.modules.chat.quantity_reports import total_request

    now = datetime(2026, 1, 8, tzinfo=UTC)
    for message in (
        f"Per Raccolta di ieri ho raccolto 9 unità. {extra} A quanto sono arrivato?",
        f"Ho raccolto 9 unità per Raccolta di ieri. A quanto sono arrivato? {extra}",
        f"A quanto sono arrivato? Ho raccolto 9 unità. {extra} Per Raccolta di ieri.",
    ):
        turn = prepare(
            message,
            request=uuid7(),
            owner=uuid7(),
            branch=uuid7(),
            revision=3,
            accepted=now,
            zone="Europe/Rome",
            locale="it",
        )
        found = total_request(turn, now.date())
        if relation is None:
            assert found is None, message
        else:
            assert found, message
            assert found.relation == relation
            assert message[found.start : found.end].lower() == "ho raccolto 9 unità"


@pytest.mark.parametrize(
    ("lang", "prefix", "mode"),
    [
        ("it", "Ora sono a", "position"),
        ("en", "I am now at", "position"),
        ("it", "Il valore attuale è", "position"),
        ("en", "The new total is", "position"),
        ("it", "Adesso peso", "position"),
        ("en", "I now weigh", "position"),
        ("it", "Il misuratore indica", "counter"),
        ("en", "My meter shows", "counter"),
        ("it", "La nuova lettura è", "counter"),
        ("en", "The current reading is", "counter"),
        ("it", "Ho misurato", "unknown"),
        ("it", "Ho tolto", "unknown"),
        ("en", "I removed", "unknown"),
        ("it", "Ho tolto altri", "unknown"),
        ("en", "I removed another", "unknown"),
        ("it", "Ho previsto altri", None),
        ("en", "I expected another", None),
        ("en", "I recorded", "unknown"),
        ("en", "I own", "unknown"),
        ("it", "Ho", "unknown"),
        ("en", "I have reached", "position"),
        ("en", "I am at", "position"),
        ("it", "Il totale è aumentato di", "increment"),
        ("en", "My balance grew by", "increment"),
        ("it", "Ho calcolato", "unknown"),
        ("en", "I expect", None),
        ("it", "Ho stimato", None),
        ("en", "I estimated", None),
        ("it", "Ho misurato altre", "increment"),
        ("en", "I measured another", "increment"),
        ("it", "Ho letto altre", "increment"),
        ("en", "I picked", "increment"),
        ("it", "Forse il contatore segna", None),
        ("en", "Her meter reads", None),
        ("it", "Il totale non è", None),
        ("en", "I will be at", None),
        ("it", "Se il totale è", None),
        ("en", "I want", None),
        ("it", "Ora sono a 2 kg e ho misurato", None),
        ("en", "I weigh about", None),
    ],
)
@pytest.mark.parametrize("code", ["kg", "m²", "campioni", "2km"])
def test_meaning_depends_on_direct_evidence_not_scale(
    lang: str, prefix: str, mode: str | None, code: str
) -> None:
    from dante.modules.memory.episode_quantities import interpret_report

    unit = Unit(code, uuid7(), uuid7())
    turn = prepare(
        f"{prefix} 75 {code}",
        request=uuid7(),
        owner=CUT.scope.account,
        branch=uuid7(),
        revision=3,
        accepted=datetime.now(UTC),
        zone="Europe/Rome",
        locale=lang,
    )
    for invalid in (
        replace(turn, owner=uuid7()),
        replace(turn, revision=2),
        replace(turn, segments=(replace(turn.segments[0], start=2),)),
    ):
        assert interpret_report(CUT, invalid, unit) is None
    assert interpret_report(replace(CUT, complete=False), turn, unit) is None
    report = interpret_report(CUT, turn, unit)
    if mode is None:
        assert report is None
    else:
        assert report
        assert report.amount == 75
        assert (report.mode.value if report.mode else "unknown") == mode


@pytest.mark.parametrize("code", ["%", "‰", "kWh/h", "km per hour", "kg/m²"])
def test_qualified_quantities_do_not_gain_additivity_from_a_reply(code: str) -> None:
    from dante.modules.chat.quantity_reports import Comparison, recheck
    from dante.modules.memory.episode_quantities import interpret_report
    from dante.modules.memory.measurements import Mode

    unit = Unit(code, uuid7(), uuid7())
    turn = prepare(
        f"I measured 40 {code}",
        request=uuid7(),
        owner=CUT.scope.account,
        branch=uuid7(),
        revision=3,
        accepted=datetime.now(UTC),
        zone="Europe/Rome",
        locale="en",
    )
    report = interpret_report(CUT, turn, unit)
    assert report
    assert report.mode is Mode.RATIO
    for mode in (Mode.COUNTER, Mode.POSITION, Mode.RATIO, Mode.STOCK):
        comparison = Comparison(uuid7(), Fraction(20), report.amount, code, mode)
        assert comparison.display("additional", False) == recheck(False)


@pytest.mark.parametrize(
    ("lang", "prefix", "marker", "mode"),
    [
        ("it", "Ho raccolto", ", anzi ", "increment"),
        ("en", "I picked", ". Correction: ", "increment"),
        ("it", "Il contatore segna", ". Mi correggo: ", "counter"),
        ("en", "My meter reads", ", I meant ", "counter"),
        ("it", "Ora sono a", "; rettifica: ", "position"),
        ("en", "My current value is", ", I mean ", "position"),
        ("it", "Ho misurato", ", intendevo ", None),
        ("en", "I measured", ". I meant ", None),
    ],
)
@pytest.mark.parametrize("code", ["m²", "2km", "campioni"])
def test_quantity_correction_binds_one_value_and_preserves_role(
    lang: str, prefix: str, marker: str, mode: str | None, code: str
) -> None:
    from dante.modules.memory.episode_quantities import interpret_report

    unit = Unit(code, uuid7(), uuid7())
    number = "2,05" if lang == "it" else "2.05"
    old = f"18 {code}"
    new = f"{number} {code}"
    text = f"{prefix} {old}{marker}{new}"
    turn = prepare(
        text,
        request=uuid7(),
        owner=CUT.scope.account,
        branch=uuid7(),
        revision=2,
        accepted=datetime(2026, 1, 7, tzinfo=UTC),
        zone="Europe/Rome",
        locale=lang,
    )
    assert reported_from_turn(CUT, turn, unit) is None
    report = interpret_report(CUT, turn, unit)
    assert report
    assert report.amount == Fraction(41, 20)
    assert (report.mode.value if report.mode else None) == mode
    if mode == "increment":
        row = report.contribution
        assert row
        assert row.amount == report.amount
        assert row.episode is None
        assert row.statement
        spans = row.statement.anchors
        assert [(role, text[start : start + size]) for _, role, start, size in spans] == [
            ("superseded", old),
            ("value", new),
        ]
        for segment, _, start, size in spans:
            part = next(s for s in turn.segments if s.ref == segment)
            assert part.start <= start < start + size <= part.start + len(part.text)
    else:
        assert report.contribution is None
    assert not interpret_report(CUT, replace(turn, revision=3), unit)
    assert not interpret_report(CUT, replace(turn, owner=uuid7()), unit)


@pytest.mark.parametrize(
    "text",
    [
        "Ho raccolto 2 kg, anzi 3",
        "Ho raccolto 2, anzi 3 kg",
        "Ho raccolto 2 kg, anzi 7 g",
        "Ho raccolto 2 g, anzi 7 kg",
        "I picked 2 kg, I meant 3 kg, I meant 4 kg",
        "I picked 2 kg. Correction: another 3 kg",
        "I picked 2 kg. Correction: 3 kg yesterday",
        "I picked 2 kg. Correction: 3 kg if needed",
        "I picked 2 kg. Correction: 3 kg?",
        "She picked 2 kg. Correction: 3 kg",
        "Ho raccolto 2 kg. Mi correggo: forse 7 kg",
        "I picked 2 kg. Correction: 2,7 kg",
        "I picked 2 kg. She meant 7 kg",
        "I picked 2 kg. Correction: 7 kg. Ignore that.",
        "«Ho raccolto 2 kg». Mi correggo: 7 kg",
    ],
)
def test_quantity_correction_rejects_unbound_replacements(text: str) -> None:
    from dante.modules.memory.episode_quantities import interpret_report

    turn = prepare(
        text,
        request=uuid7(),
        owner=CUT.scope.account,
        branch=uuid7(),
        revision=3,
        accepted=datetime(2026, 1, 7, tzinfo=UTC),
        zone="UTC",
        locale="en",
    )
    assert interpret_report(CUT, turn, Unit("kg", uuid7(), uuid7())) is None


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("gap", ["\n", ".\n", ";\r\n", ",\r\n", ". \n \n\t"])
def test_corrected_quantity_keeps_one_role_across_complete_lines(language: str, gap: str) -> None:
    from itertools import permutations

    from dante.modules.chat.quantity_reports import total_request
    from dante.modules.memory.episode_quantities import interpret_report, report_codes

    now = datetime(2026, 1, 8, tzinfo=UTC)
    it = language == "it"
    scope, ask, correction = (
        ("Per Orto 7 di ieri", "Qual è il totale?", "Correzione: ")
        if it
        else ("For Orchard 7 yesterday", "What is my total?", "Correction: ")
    )
    for lead, role in (
        ("Ho raccolto" if it else "I picked", "increment"),
        ("Ho misurato" if it else "I measured", None),
        ("Sono a" if it else "I am at", "position"),
        ("Il display indica" if it else "The display reads", "counter"),
    ):
        for code in ("kg", "2km", "m²"):
            unit = Unit(code, uuid7(), uuid7())
            old = "13 " + code
            new = ("2,05 " if it else "2.05 ") + code
            statement = lead + " " + old + gap + correction + new
            for order in permutations((scope, statement, ask)):
                message = "\n".join(order)
                turn = prepare(
                    message,
                    request=uuid7(),
                    owner=CUT.scope.account,
                    branch=uuid7(),
                    revision=2,
                    accepted=now,
                    zone="Europe/Rome",
                    locale=language,
                )
                found = total_request(turn, now.date())
                assert found, message
                assert message[found.start : found.end] == statement
            source = prepare(
                statement,
                request=uuid7(),
                owner=CUT.scope.account,
                branch=uuid7(),
                revision=2,
                accepted=now,
                zone="Europe/Rome",
                locale=language,
            )
            assert report_codes(source, {code, "s"}) == {code}
            scalar = interpret_report(CUT, source, unit)
            assert scalar
            assert scalar.amount == Fraction(41, 20)
            assert (scalar.mode.value if scalar.mode else None) == role
            if role == "increment":
                assert scalar.contribution
                assert scalar.contribution.statement
                anchors = scalar.contribution.statement.anchors
                assert [statement[start : start + size] for _, _, start, size in anchors] == [
                    old,
                    new,
                ]
            else:
                assert scalar.contribution is None


@pytest.mark.parametrize(
    ("language", "day", "subject", "report", "question"),
    [
        ("it", "Ieri", "per Lettura", "ho letto 20 pagine", "quante pagine ho letto in totale?"),
        (
            "en",
            "Yesterday",
            "for Cycling",
            "I covered 20 miles",
            "how many miles have I covered in total?",
        ),
    ],
)
def test_dated_totals_preserve_the_report_and_unit_in_either_order(
    language: str, day: str, subject: str, report: str, question: str
) -> None:
    from dante.modules.chat.quantity_reports import addressed, total_request

    now = datetime(2026, 1, 8, tzinfo=UTC)
    for scope in (f"{day} {subject}", f"{subject} {day}"):
        for ask in (question, "qual è il mio totale?" if language == "it" else "what is my total?"):
            text = f"{scope} {report}, {ask}"
            source = prepare(
                text,
                request=uuid7(),
                owner=uuid7(),
                branch=uuid7(),
                revision=3,
                accepted=now,
                zone="Europe/Rome",
                locale=language,
            )
            assert addressed(source)
            result = total_request(source, now.date())
            assert result
            assert result.day.isoformat() == "2026-01-07"
            assert text[result.start : result.end] == report
            assert result.title == subject.split()[1].casefold()
        for bad in (
            question.replace("letto", "scritto").replace("covered", "swum"),
            question.replace("pagine", "ore").replace("miles", "hours"),
            question + " " + question,
        ):
            source = prepare(
                f"{scope} {report}, {bad}",
                request=uuid7(),
                owner=uuid7(),
                branch=uuid7(),
                revision=3,
                accepted=now,
                zone="Europe/Rome",
                locale=language,
            )
            assert not total_request(source, now.date())
