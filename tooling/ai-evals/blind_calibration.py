"""Offline C25 paired reviews. Only a Presentation goes to its assigned reviewer."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from secrets import SystemRandom, token_hex

from qualification import (
    CalibrationCase,
    CalibrationKey,
    Judgment,
    Vote,
    fingerprint,
    preference,
)


@dataclass(frozen=True, slots=True)
class Pair:
    key: CalibrationKey
    samples: tuple[str, str]
    question: str
    criterion: str
    answers: tuple[str, str]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.samples, tuple)
            or len(self.samples) != 2
            or not isinstance(self.answers, tuple)
            or len(self.answers) != 2
            or not all(
                isinstance(s, str) and s.strip()
                for s in (*self.samples, self.question, self.criterion, *self.answers)
            )
        ):
            raise ValueError("incomplete pair")


@dataclass(frozen=True, slots=True)
class Order:
    index: int
    reviewer: str
    reverse: bool
    nonce: str


@dataclass(frozen=True, slots=True)
class Presentation:
    ticket: str
    question: str
    criterion: str
    answers: tuple[str, str]


@dataclass(frozen=True, slots=True)
class Panel:
    pairs: tuple[Pair, ...]
    orders: tuple[Order, ...]

    def identity(self) -> str:
        """Retain separately before presenting any response."""
        return fingerprint(asdict(self))

    def present(self, order: Order) -> Presentation:
        pair = self.pairs[order.index]
        ticket = fingerprint([asdict(order), asdict(pair)])
        first, second = pair.answers
        return Presentation(
            ticket,
            pair.question,
            pair.criterion,
            (second, first) if order.reverse else pair.answers,
        )


def assign(pairs: tuple[Pair, ...], people: tuple[str, ...]) -> Panel:
    """One independent vote per person and response, both orders for the judge."""
    if (
        not isinstance(pairs, tuple)
        or not pairs
        or len(people) < 2
        or len(set(people)) != len(people)
        or any(not name or name != name.strip() for name in people)
        or {p.key.judge.strip() for p in pairs}.intersection(people)
        or len({(p.key, sample.strip()) for p in pairs for sample in p.samples}) != 2 * len(pairs)
    ):
        raise ValueError("invalid calibration plan")
    rng = SystemRandom()
    orders = []
    for index, pair in enumerate(pairs):
        readers = list(people)
        rng.shuffle(readers)
        flip = rng.randrange(2)
        for slot, person in enumerate(readers):
            orders.append(Order(index, person, bool((slot + flip) % 2), token_hex(16)))
        orders.extend(
            Order(index, pair.key.judge, reverse, token_hex(16)) for reverse in (False, True)
        )
    rng.shuffle(orders)
    return Panel(pairs, tuple(orders))


@dataclass(frozen=True, slots=True)
class Ballot:
    reviewer: str
    ticket: str
    scores: tuple[bool | None, bool | None]
    preference: Vote


@dataclass(frozen=True, slots=True)
class Results:
    rows: tuple[Judgment, ...]
    preferences: tuple[str, ...]
    reader_preferences: tuple[tuple[tuple[str, Vote], ...], ...]


def _canonical(vote: Vote, reverse: bool) -> Vote:
    if reverse and vote in ("first", "second"):
        return "second" if vote == "first" else "first"
    return vote


def collect(panel: Panel, retained_identity: str, ballots: tuple[Ballot, ...]) -> Results:
    """Caller authenticates the reviewer. Reject the whole batch on a broken binding."""
    if panel.identity() != retained_identity or len(ballots) != len(panel.orders):
        raise ValueError("panel changed or incomplete")
    pending = {panel.present(order).ticket: order for order in panel.orders}
    readers: list[list[tuple[str, Ballot, bool]]] = [[] for _ in panel.pairs]
    judges: dict[tuple[int, bool], Ballot] = {}
    for ballot in ballots:
        order = pending.pop(ballot.ticket, None)
        if (
            order is None
            or ballot.reviewer != order.reviewer
            or not isinstance(ballot.scores, tuple)
            or len(ballot.scores) != 2
            or any(v is not None and type(v) is not bool for v in ballot.scores)
            or ballot.preference not in ("first", "second", "tie", "abstain")
        ):
            raise ValueError("invalid or displaced ballot")
        if order.reviewer == panel.pairs[order.index].key.judge:
            judges[order.index, order.reverse] = ballot
        else:
            readers[order.index].append((order.reviewer, ballot, order.reverse))

    rows, choices, references = [], [], []
    for index, pair in enumerate(panel.pairs):
        direct, swapped = judges[index, False], judges[index, True]
        choices.append(preference(direct.preference, swapped.preference))
        responses = sorted(readers[index], key=lambda entry: entry[0])
        references.append(
            tuple((name, _canonical(vote.preference, reverse)) for name, vote, reverse in responses)
        )
        for slot, sample in enumerate(pair.samples):
            people = tuple(
                (name, vote.scores[1 - slot if reverse else slot])
                for name, vote, reverse in responses
            )
            rows.append(
                Judgment(
                    CalibrationCase(sample, pair.key),
                    people,
                    direct.scores[slot],
                    swapped.scores[1 - slot],
                )
            )
    return Results(tuple(rows), tuple(choices), tuple(references))
