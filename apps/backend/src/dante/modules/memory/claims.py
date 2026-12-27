"""Closed, ephemeral linguistic evidence. Never a storage or authorization command."""

import re
from graphlib import CycleError, TopologicalSorter
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from dante.modules.intelligence.application.turn_graph import Intake, Mode, Segment, prepare

type Role = Literal[
    "directive",
    "target",
    "subject",
    "attitude",
    "duration",
    "period",
    "validity",
    "condition",
    "negation",
    "value",
    "exception",
    "source_mode",
    "scope",
    "unresolved",
]


class Closed(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, hide_input_in_errors=True)


class Anchor(Closed):
    segment: str = Field(min_length=1, max_length=32)
    role: Role
    quote: str = Field(min_length=1, max_length=350, repr=False)


class Claim(Closed):
    local: str = Field(min_length=1, max_length=32)
    kind: Literal["preference", "episode", "observation", "control", "unresolved"]
    act: Literal[
        "remember",
        "declare",
        "correct",
        "retract",
        "restrict",
        "report",
        "hypothetical",
        "unresolved",
    ]
    anchors: tuple[Anchor, ...] = Field(min_length=1, max_length=16)


class Link(Closed):
    origin: str = Field(alias="from", min_length=1, max_length=32)
    to: str = Field(min_length=1, max_length=32)
    relation: Literal["exception_to", "corrects", "refers_to", "restricts", "unresolved"]


def direct_source(turn: Intake) -> bool:
    """Rebuild the original split before trusting segment positions, modes or identities."""
    if (
        type(turn.revision) is not int
        or not turn.segments
        or any(
            s.mode is not Mode.DIRECT or type(s.start) is not int or type(s.revision) is not int
            for s in turn.segments
        )
    ):
        return False
    try:
        return (
            prepare(
                turn.text,
                request=turn.request,
                owner=turn.owner,
                branch=turn.branch,
                revision=turn.revision,
                accepted=turn.accepted,
                zone=turn.zone,
                locale=turn.locale,
            )
            == turn
        )
    except ValueError, KeyError:
        return False


class Profile(Closed):
    profile: Literal["memory_claim_v1"]
    claims: tuple[Claim, ...] = Field(max_length=16)
    links: tuple[Link, ...] = Field(max_length=32)

    @model_validator(mode="after")
    def consistent(self) -> Self:
        ids = {c.local for c in self.claims}
        if len(ids) != len(self.claims) or not all(i.strip() for i in ids):
            raise ValueError("duplicate_or_blank_claim")
        graph: dict[str, set[str]] = {i: set() for i in ids}
        for link in self.links:
            if link.origin not in ids or link.to not in ids or link.to in graph[link.origin]:
                raise ValueError("invalid_reference")
            graph[link.origin].add(link.to)
        try:
            TopologicalSorter(graph).prepare()
        except CycleError as exc:
            raise ValueError("circular_claim") from exc
        return self

    def grounded(self, turn: Intake) -> bool:
        """Binding only. The owner must also reparse the whole authorized utterance."""
        sources = {s.ref: s for s in turn.segments}
        if not direct_source(turn):
            return False
        used = set()
        for claim in self.claims:
            for a in claim.anchors:
                source = sources.get(a.segment)
                if (
                    not source
                    or source.revision != turn.revision
                    or source.mode is not Mode.DIRECT
                    or not a.quote.strip()
                    or source.text.find(a.quote) < 0
                    or source.text.find(a.quote) != source.text.rfind(a.quote)
                ):
                    return False
                used.add(a.segment)
        return bool(used) and used == sources.keys()


def literal(segment: Segment, role: Role, token: str) -> Anchor:
    """Return original spelling, including whitespace and typographic apostrophes."""
    pattern = r"\s+".join(re.escape(word).replace("'", "['\u2019]") for word in token.split())
    matches = list(re.finditer(pattern, segment.text, re.I))
    if len(matches) != 1:
        raise ValueError("ambiguous_literal")
    return Anchor(segment=segment.ref, role=role, quote=matches[0][0])


def preference_profile(
    turn: Intake, base: re.Match[str], extra: re.Match[str] | None
) -> Profile | None:
    if len(turn.segments) != 1 + int(extra is not None):
        return None
    primary = turn.segments[0]
    directive = re.match(r"ricordati|ricorda|correggi|aggiorna|remember|update", base[0])
    values: list[tuple[Role, str]] = []
    if directive:
        values.append(("directive", directive[0]))
    values.extend([("target", base["title"]), ("attitude", base["attitude"])])
    if amount := base["amount"]:
        values.append(("duration", amount))
    if period := base.groupdict().get("period"):
        values.append(("period", period))
    if validity := base["week"] or base.groupdict().get("last"):
        values.append(("validity", validity))
    try:
        main = Claim(
            local="a",
            kind="preference",
            act="declare"
            if not directive
            else "correct"
            if directive[0] in {"correggi", "aggiorna", "update"}
            else "remember",
            anchors=tuple(literal(primary, role, value) for role, value in values),
        )
        claims = [main]
        links = []
        if extra:
            second = turn.segments[1]
            evidence: list[tuple[Role, str]] = [
                ("validity", extra["validity"]),
                ("attitude", extra["attitude"]),
            ]
            if extra["amount"]:
                evidence.append(("duration", extra["amount"]))
            if extra["period"]:
                evidence.append(("period", extra["period"]))
            claims.append(
                Claim(
                    local="b",
                    kind="preference",
                    act="declare",
                    anchors=tuple(literal(second, role, value) for role, value in evidence),
                )
            )
            links.append(Link.model_validate({"from": "b", "to": "a", "relation": "exception_to"}))
        result = Profile(profile="memory_claim_v1", claims=tuple(claims), links=tuple(links))
    except ValueError:
        return None
    return result if result.grounded(turn) else None
