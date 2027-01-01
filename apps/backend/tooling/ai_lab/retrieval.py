"""Paired retrieval smoke against a fixed synthetic collection. No user store."""

import argparse
import json
import math
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from struct import Struct
from threading import Lock
from time import monotonic_ns
from typing import Any
from uuid import UUID

import httpx2 as http

from tooling.ai_lab.hardware import WEIGHTS, serve

DATA = {
    "it": (
        (
            "Dentista venerdì ore 16",
            "Partenza treno per Torino",
            "Allenamento in piscina",
            "Revisione del contratto con il cliente",
            "Prenotazione ristorante venerdì",
            "Abbonamento palestra",
        ),
        (
            "Dove ho segnato la visita ai denti?",
            "Quando parto in ferrovia?",
            "Dove faccio nuoto?",
            "Devo rileggere l'accordo commerciale",
            "Prenotazione ristorante venerdì",
            "Quanto pago per la sala pesi?",
        ),
    ),
    "en": (
        (
            "Dentist Friday at 4 pm",
            "Train departure for Turin",
            "Pool training",
            "Client contract review",
            "Friday restaurant booking",
            "Gym membership",
        ),
        (
            "Where's my dental appointment?",
            "When do I travel by rail?",
            "Where do I go swimming?",
            "I need to reread the business agreement",
            "Friday restaurant booking",
            "How much do I pay for the weight room?",
        ),
    ),
}


class Loss(StrEnum):
    SOURCE = "source_missing"
    EXCLUDED = "not_permitted"
    STALE = "index_stale"
    CANDIDATE = "candidate_missing"
    GROUP = "incomplete_group"
    RANK = "rank_cut"
    CONTEXT = "context_cut"
    GENERATION = "unfaithful"


class Verdict(StrEnum):
    NOT_RUN = "not_run"
    VALID = "valid"
    ABSTAIN = "abstain"
    FALSE_ABSOLUTE = "false_absolute"
    UNFAITHFUL = "unfaithful"


@dataclass(frozen=True, slots=True, repr=False)
class Trace:
    """One labelled synthetic need. Keep transient witnesses out of reports."""

    need: UUID
    anchors: frozenset[UUID]
    required: frozenset[UUID]
    available: frozenset[UUID]
    permitted: frozenset[UUID]
    indexed: frozenset[UUID]
    candidates: frozenset[UUID]
    expanded: frozenset[UUID]
    ranked: frozenset[UUID]
    context: frozenset[UUID]
    exposed: frozenset[UUID]
    verdict: Verdict
    cost: int
    elapsed_ns: int
    # Additional (anchors, complete evidence) pairs for the same answer.
    alternatives: frozenset[tuple[frozenset[UUID], frozenset[UUID]]] = frozenset()
    transfer_permitted: frozenset[UUID] | None = None

    @property
    def allowed(self) -> frozenset[UUID]:
        if self.transfer_permitted is None:
            return self.permitted
        return self.permitted & self.transfer_permitted

    @property
    def proofs(self) -> frozenset[tuple[frozenset[UUID], frozenset[UUID]]]:
        return self.alternatives | {(self.anchors, self.required)}

    def __post_init__(self) -> None:
        groups = (
            self.anchors,
            self.required,
            self.available,
            self.permitted,
            self.indexed,
            self.candidates,
            self.expanded,
            self.ranked,
            self.context,
            self.exposed,
            *(() if self.transfer_permitted is None else (self.transfer_permitted,)),
            *(part for pair in self.alternatives for part in pair),
        )
        if (
            not isinstance(self.need, UUID)
            or not isinstance(self.verdict, Verdict)
            or not isinstance(self.alternatives, frozenset)
            or any(not anchors or not anchors <= proof for anchors, proof in self.alternatives)
            or not self.anchors
            or not self.anchors <= self.required
            or any(type(n) is not int or n < 0 for n in (self.cost, self.elapsed_ns))
            or any(
                not isinstance(group, frozenset) or any(not isinstance(v, UUID) for v in group)
                for group in groups
            )
        ):
            raise ValueError("invalid_diagnostic")

    @property
    def loss(self) -> Loss | None:
        surviving = self.proofs
        for stage, observed in (
            (Loss.SOURCE, self.available),
            (Loss.EXCLUDED, self.permitted),
            (Loss.STALE, self.indexed),
            (Loss.CANDIDATE, self.candidates),
            (Loss.GROUP, self.expanded),
            (Loss.RANK, self.ranked),
            (Loss.CONTEXT, self.context),
        ):
            # Never splice together fragments from two incompatible proofs.
            surviving = frozenset(
                (anchors, proof)
                for anchors, proof in surviving
                if (anchors if stage is Loss.CANDIDATE else proof) <= observed
            )
            if not surviving:
                return stage
        if not any(proof <= self.allowed for _, proof in surviving):
            return Loss.EXCLUDED
        if self.verdict in (Verdict.FALSE_ABSOLUTE, Verdict.UNFAITHFUL):
            return Loss.GENERATION
        return None


@dataclass(frozen=True, slots=True)
class Diagnosis:
    available: int
    recovered: int
    valid: int
    due_abstentions: int
    forbidden: int
    false_absolutes: int
    cost: int
    elapsed_ns: int
    losses: dict[Loss, int]

    @property
    def compare_candidates(self) -> bool:
        return bool(self.losses.get(Loss.CANDIDATE))

    @property
    def compare_composition(self) -> bool:
        return bool(self.losses.get(Loss.RANK) or self.losses.get(Loss.CONTEXT))

    @property
    def recall(self) -> Fraction | None:
        return Fraction(self.recovered, self.available) if self.available else None

    @property
    def cost_per_valid(self) -> Fraction | None:
        return Fraction(self.cost, self.valid) if self.valid else None


def diagnose(rows: tuple[Trace, ...]) -> Diagnosis:
    """Use all admitted needs, even when retrieval failed. No generated text or identifiers."""
    if len({r.need for r in rows}) != len(rows):
        raise ValueError("duplicate_need")
    losses: Counter[Loss] = Counter()
    valid = forbidden = abstained = absolute = cost = elapsed = 0
    for row in rows:
        stage = row.loss
        if stage is not None:
            losses[stage] += 1
        leak = not row.exposed <= row.allowed
        forbidden += int(leak)
        valid += int(not leak and stage is None and row.verdict is Verdict.VALID)
        abstained += int(row.verdict is Verdict.ABSTAIN and stage is not None and not leak)
        absolute += int(row.verdict is Verdict.FALSE_ABSOLUTE)
        cost += row.cost
        elapsed += row.elapsed_ns
    eligible = len(rows) - losses[Loss.SOURCE] - losses[Loss.EXCLUDED]
    # Losing a complete group later in H08 does not retroactively demote R1.
    recovered = eligible - sum(
        losses[s] for s in (Loss.STALE, Loss.CANDIDATE, Loss.GROUP, Loss.RANK)
    )
    return Diagnosis(
        eligible, recovered, valid, abstained, forbidden, absolute, cost, elapsed, dict(losses)
    )


def compare_traces(
    left: tuple[Trace, ...], right: tuple[Trace, ...]
) -> tuple[Diagnosis, Diagnosis]:
    """Pair routes only on the same labelled corpus, needs and permission cuts."""

    def scope(rows: tuple[Trace, ...]) -> dict[UUID, tuple[object, ...]]:
        return {r.need: (r.proofs, r.available, r.permitted, r.allowed) for r in rows}

    if scope(left) != scope(right):
        raise ValueError("unpaired_retrieval")
    return diagnose(left), diagnose(right)


@dataclass(frozen=True, order=True, slots=True)
class Unit:
    origin: UUID
    version: UUID
    passage: UUID


@dataclass(frozen=True, slots=True)
class Corpus:
    query: UUID
    version: UUID
    permission: UUID
    allowed: frozenset[Unit]


@dataclass(frozen=True, slots=True)
class BranchRanking:
    corpus: Corpus
    branch: str
    hits: tuple[Unit, ...]
    ties: tuple[frozenset[Unit], ...] = ()

    def positions(self) -> Iterable[tuple[int, Unit]]:
        if not self.ties:
            yield from enumerate(dict.fromkeys(self.hits), 1)
            return
        if self.hits:
            raise ValueError("ambiguous ranking")
        seen: set[Unit] = set()
        for tier in self.ties:
            if not isinstance(tier, frozenset) or not tier or not seen.isdisjoint(tier):
                raise ValueError("invalid ranking tier")
            position = len(seen) + 1
            seen.update(tier)
            for item in tier:
                yield position, item


@dataclass(frozen=True, slots=True)
class Fusion:
    groups: tuple[tuple[Unit, frozenset[Unit]], ...]
    scores: tuple[Fraction, ...]
    missing: frozenset[str]
    policy: tuple[int, int, tuple[tuple[str, int], ...]]


def fuse(
    corpus: Corpus,
    batches: tuple[BranchRanking, ...],
    dependencies: dict[Unit, frozenset[Unit]],
    *,
    weights: dict[str, int],
    offset: int,
) -> Fusion:
    """Offline weighted reciprocal ranks. Unions precede any top-k cut.

    A branch contributes the best distinct position across its variants.
    A correction stays with its passage even if it did not appear in a list.
    """
    if (
        type(offset) is not int
        or offset < 1
        or not weights
        or any(type(w) is not int or w < 0 for w in weights.values())
    ):
        raise ValueError("invalid ranking policy")
    for item, refs in dependencies.items():
        if item not in corpus.allowed or not refs <= corpus.allowed:
            raise ValueError("unavailable dependency")
    ranks: dict[str, dict[Unit, int]] = {}
    for batch in batches:
        if batch.corpus != corpus or batch.branch not in weights:
            raise ValueError("unpaired ranking")
        best = ranks.setdefault(batch.branch, {})
        for i, item in batch.positions():
            if item not in corpus.allowed:
                raise ValueError("foreign item")
            best[item] = min(best.get(item, i), i)
    scores: dict[Unit, Fraction] = {}
    for branch, positions in ranks.items():
        if weights[branch]:
            for item, position in positions.items():
                scores[item] = scores.get(item, Fraction()) + Fraction(
                    weights[branch], offset + position
                )
    groups = []
    for item in sorted(scores, key=lambda u: (-scores[u], u)):
        closed = {item}
        pending = [item]
        while pending:
            for child in dependencies.get(pending.pop(), frozenset()):
                if child not in closed:
                    pending.append(child)
                    closed.add(child)
        groups.append((item, frozenset(closed)))
    return Fusion(
        tuple(groups),
        tuple(scores[item] for item, _ in groups),
        frozenset(weights.keys() - ranks.keys()),
        (1, offset, tuple(sorted(weights.items()))),
    )


def _normalize(vector: list[float]) -> list[float]:
    if not isinstance(vector, list) or any(
        type(v) not in (int, float) or not math.isfinite(v) for v in vector
    ):
        raise ValueError("invalid vector")
    norm = math.hypot(*vector)
    if not norm or not math.isfinite(norm):
        raise ValueError("invalid vector norm")
    return [v / norm for v in vector]


@dataclass(frozen=True, slots=True)
class VectorGeneration:
    """One trusted laboratory snapshot. Epoch is the owner's revision, not a row ID."""

    epoch: int
    corpus: Corpus
    model: str
    dimensions: int
    normalization: str
    segmentation: str = "passage-v1"
    metric: str = "cosine"

    def __post_init__(self) -> None:
        if self.metric != "cosine":
            raise ValueError("unsupported vector metric")
        if (
            type(self.segmentation) is not str
            or not self.segmentation.strip()
            or type(self.epoch) is not int
            or self.epoch < 1
            or type(self.dimensions) is not int
            or self.dimensions < 1
            or type(self.model) is not str
            or not self.model.strip()
            or type(self.normalization) is not str
            or not self.normalization.strip()
            or type(self.corpus.allowed) is not frozenset
        ):
            raise ValueError("invalid vector generation")

    def normalize(self, vector: list[float]) -> tuple[float, ...]:
        if not isinstance(vector, list) or len(vector) != self.dimensions:
            raise ValueError("incompatible vector dimensions")
        return tuple(_normalize(vector))


@dataclass(frozen=True, slots=True)
class VectorBatch:
    generation: VectorGeneration
    rows: tuple[tuple[Unit, list[float]], ...]


@dataclass(frozen=True, slots=True)
class ProjectionReview:
    """Independent laboratory approval in this process's monotonic clock domain."""

    previous: VectorGeneration
    target: VectorGeneration
    manifest: str
    expires_ns: int

    def __post_init__(self) -> None:
        if self.previous.corpus != self.target.corpus:
            raise ValueError("different projection scope")
        if self.previous.epoch >= self.target.epoch:
            raise ValueError("obsolete vector generation")
        if type(self.expires_ns) is not int or type(self.manifest) is not str:
            raise ValueError("invalid projection review")


def _manifest(generation: VectorGeneration, rows: dict[Unit, tuple[float, ...]]) -> str:
    """Bind the normalized index to its exact source cut, independently of batch order."""
    scope = generation.corpus
    header = (
        "exact-index-v1",
        generation.epoch,
        scope.query.hex,
        scope.version.hex,
        scope.permission.hex,
        generation.model,
        generation.dimensions,
        generation.metric,
        generation.normalization,
        generation.segmentation,
        len(rows),
    )
    digest = sha256(json.dumps(header, separators=(",", ":")).encode())
    if rows:
        pack = Struct(f">{generation.dimensions}d").pack
        for item in sorted(rows):
            digest.update(item.origin.bytes + item.version.bytes + item.passage.bytes)
            digest.update(pack(*rows[item]))
    return digest.hexdigest()


class VectorIndex:
    """Offline exact cosine control. Fail closed during replacement, including old readers."""

    def __init__(self, generation: VectorGeneration) -> None:
        self._lock = Lock()
        self._current = generation
        self._active: dict[Unit, tuple[float, ...]] | None = None

    def advance(self, generation: VectorGeneration) -> None:
        with self._lock:
            if generation.epoch <= self._current.epoch:
                raise ValueError("obsolete vector generation")
            retired = self._active
            self._current = generation
            self._active = None
        # Release large dictionaries outside the publication lock.
        del retired

    @staticmethod
    def _stage(
        generation: VectorGeneration, batches: Iterable[VectorBatch]
    ) -> dict[Unit, tuple[float, ...]]:
        staged: dict[Unit, tuple[float, ...]] = {}
        for batch in batches:
            if batch.generation != generation:
                raise ValueError("incompatible vector generation")
            for item, vector in batch.rows:
                if item not in generation.corpus.allowed:
                    raise ValueError("foreign item")
                value = generation.normalize(vector)
                if staged.setdefault(item, value) != value:
                    raise ValueError("conflicting vector")
        if staged.keys() != generation.corpus.allowed:
            raise ValueError("incomplete vector generation")
        return staged

    def manifest(self, generation: VectorGeneration) -> str:
        """A fingerprint for a qualified fixture, never an authorization by itself."""
        with self._lock:
            active = self._active
            if generation != self._current or active is None:
                raise ValueError("unavailable vector generation")
        result = _manifest(generation, active)
        with self._lock:
            if self._active is not active:
                raise ValueError("obsolete vector generation")
            return result

    def _check_review(self, review: ProjectionReview) -> None:
        if self._current != review.previous or self._active is None:
            raise ValueError("obsolete vector generation")
        if monotonic_ns() >= review.expires_ns:
            raise ValueError("expired projection review")

    def switch(self, review: ProjectionReview, batches: Iterable[VectorBatch]) -> None:
        """Publish a qualified rebuild without mixing spaces or reviving an obsolete reader.

        The trusted owner must advance on any change to the authorized population.
        A return to a previous formulation needs a new epoch on the current source.
        """
        with self._lock:
            self._check_review(review)
        staged = self._stage(review.target, batches)
        if _manifest(review.target, staged) != review.manifest:
            raise ValueError("unqualified projection manifest")
        with self._lock:
            self._check_review(review)
            retired = self._active
            self._current = review.target
            self._active = staged
        del retired

    def install(self, generation: VectorGeneration, batches: Iterable[VectorBatch]) -> None:
        """Stage privately. An owner revision during the scan requires a fresh build."""
        with self._lock:
            if self._current != generation:
                raise ValueError("obsolete vector generation")
        staged = self._stage(generation, batches)
        with self._lock:
            if self._current != generation:
                raise ValueError("obsolete vector generation")
            if self._active is not None:
                if self._active != staged:
                    raise ValueError("conflicting vector generation")
                return
            self._active = staged

    def release(self, selection: Selection) -> frozenset[Unit]:
        """Simulated final handoff, serialized against advance. No sender or live data."""
        with self._lock:
            if self._active is None or self._current != selection.generation:
                return frozenset()
            if not selection.context <= selection.expanded <= self._current.corpus.allowed:
                raise ValueError("foreign context")
            return selection.context

    def rank(self, generation: VectorGeneration, query: list[float]) -> tuple[frozenset[Unit], ...]:
        """Keep ties intact. No distances leave this generation."""
        with self._lock:
            active = self._active
            if generation != self._current or active is None:
                raise ValueError("unavailable vector generation")
        vector = generation.normalize(query)
        groups: dict[float, set[Unit]] = {}
        for item, row in active.items():
            groups.setdefault(math.sumprod(vector, row), set()).add(item)
        result = tuple(frozenset(groups[key]) for key in sorted(groups, reverse=True))
        with self._lock:
            if self._active is not active:
                raise ValueError("obsolete vector generation")
            return result


def cosine(x: list[float], y: list[float]) -> float:
    return math.sumprod(_normalize(x), _normalize(y))


def rank(scores: list[float], index: int) -> dict[str, float]:
    if not all(math.isfinite(x) for x in scores):
        raise ValueError("invalid score")
    above = sum(v > scores[index] for v in scores)
    tied = scores.count(scores[index])
    return {
        "hit": 0 if above else 1 / tied,
        "rr": sum(1 / (above + k + 1) for k in range(tied)) / tied,
    }


def baseline(q: str, d: str) -> tuple[int, int]:
    def words(text: str) -> set[str]:
        return set(re.findall(r"\w+", text.casefold()))

    return int(q.casefold() == d.casefold()), len(words(q) & words(d))


@dataclass(frozen=True, slots=True, repr=False)
class Selection:
    """Transient offline evidence. No expected answer is available during packing."""

    generation: VectorGeneration
    branch: str
    candidates: frozenset[Unit]
    expanded: frozenset[Unit]
    context: frozenset[Unit]
    used_bytes: int

    def coverage(
        self, index: VectorIndex, proofs: tuple[tuple[Unit, frozenset[Unit]], ...]
    ) -> tuple[bool, bool, bool, bool]:
        """Follow one complete proof across stages, including the last permission cut."""
        if not proofs or any(anchor not in support for anchor, support in proofs):
            raise ValueError("invalid proof set")
        anchored = [support for anchor, support in proofs if anchor in self.candidates]
        expanded = [group for group in anchored if group <= self.expanded]
        packed = [group for group in expanded if group <= self.context]
        delivered = index.release(self)
        return (
            bool(anchored),
            bool(expanded),
            bool(packed),
            any(group <= delivered for group in packed),
        )


def paired_contexts(
    generation: VectorGeneration,
    index: VectorIndex,
    text: dict[Unit, str],
    dependencies: dict[Unit, frozenset[Unit]],
    *,
    query: str,
    vector: list[float],
    direct: frozenset[Unit],
    budget: int,
    offset: int,
) -> tuple[Selection, ...]:
    """One authorized subset, same UTF-8 payload limit and fixed reciprocal-rank policy.

    Direct hits must come from the frozen subject resolver. Ties share one
    position and either fit together or are skipped. A correction cannot be
    cut off its anchor. Overlapping groups pay only for new passages.
    """
    corpus = generation.corpus
    if (
        type(budget) is not int
        or budget < 0
        or text.keys() != corpus.allowed
        or not isinstance(direct, frozenset)
        or not direct <= corpus.allowed
        or not isinstance(query, str)
        or not query.strip()
        or any(not isinstance(value, str) or not value.strip() for value in text.values())
    ):
        raise ValueError("invalid paired scope")
    sizes = {item: len(value.encode("utf-8")) for item, value in text.items()}
    lexical: dict[tuple[int, int], set[Unit]] = {}
    for item, value in text.items():
        score = baseline(query, value)
        if score != (0, 0):
            lexical.setdefault(score, set()).add(item)
    rankings = (
        BranchRanking(corpus, "direct", (), (direct,) if direct else ()),
        BranchRanking(
            corpus, "text", (), tuple(frozenset(lexical[s]) for s in sorted(lexical, reverse=True))
        ),
        BranchRanking(corpus, "exact", (), index.rank(generation, vector)),
    )
    selections = []
    for group in (*((branch,) for branch in rankings), rankings):
        combined = fuse(
            corpus,
            group,
            dependencies,
            weights={branch.branch: 1 for branch in group},
            offset=offset,
        )
        used = 0
        expanded: set[Unit] = set()
        chosen: set[Unit] = set()
        ordered = zip(combined.scores, combined.groups, strict=True)
        for _, tier in groupby(ordered, key=lambda entry: entry[0]):
            block = {item for _, (_, members) in tier for item in members}
            expanded.update(block)
            block.difference_update(chosen)
            extra = sum(sizes[item] for item in block)
            if extra <= budget - used:
                chosen.update(block)
                used += extra
        selections.append(
            Selection(
                generation,
                group[0].branch if len(group) == 1 else "fusion",
                frozenset(item for item, _ in combined.groups),
                frozenset(expanded),
                frozenset(chosen),
                used,
            )
        )
    return tuple(selections)


def measure(
    client: http.Client,
    name: str,
    lang: str,
    *,
    corpus: tuple[tuple[str, ...], tuple[str, ...]] | None = None,
) -> list[dict[str, float]]:
    docs, queries = corpus or DATA[lang]
    model = WEIGHTS[name].model
    if name == "rerank":
        matrix = []
        for q in queries:
            result = (
                client.post("/v1/rerank", json={"model": model, "query": q, "documents": docs})
                .raise_for_status()
                .json()["results"]
            )
            if sorted(x["index"] for x in result) != list(range(len(docs))):
                raise ValueError("missing rank")
            matrix.append(
                [item["relevance_score"] for item in sorted(result, key=lambda r: r["index"])]
            )
    else:
        response = (
            client.post(
                "/v1/embeddings",
                json={"model": model, "input": [*docs, *queries], "encoding_format": "float"},
            )
            .raise_for_status()
            .json()
        )
        data = response["data"]
        normalization = response.get("normalization")
        if response.get("model", model) != model or any(
            type(row.get("index")) is not int
            or row.get("model", model) != model
            or row.get("normalization", normalization) != normalization
            for row in data
        ):
            raise ValueError("incompatible vector metadata")
        ordered = sorted(data, key=lambda r: r["index"])
        if [item["index"] for item in ordered] != list(range(len(docs) + len(queries))):
            raise ValueError("missing vector")
        vectors = [_normalize(item["embedding"]) for item in ordered]
        if len({len(v) for v in vectors}) != 1:
            raise ValueError("incompatible vector dimensions")
        documents = vectors[: len(docs)]
        matrix = [[math.sumprod(x, y) for y in documents] for x in vectors[len(docs) :]]
    return [rank(scores, i) for i, scores in enumerate(matrix)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--start-local", required=True, action="store_true")
    args = parser.parse_args()
    args.out.mkdir()
    results: dict[str, Any] = {}
    for lang, (docs, queries) in DATA.items():
        for k, mode in enumerate(("exact", "lexical")):
            results[lang + "-" + mode] = [
                rank([float(baseline(q, d)[k]) for d in docs], i) for i, q in enumerate(queries)
            ]
    for name in ("embed", "bge", "rerank"):
        stats: dict[str, Any] = {}
        with (
            serve(WEIGHTS[name], 4096, "off", stats) as server,
            http.Client(
                transport=http.HTTPTransport(uds=str(server.sock)),
                base_url="http://localhost",
                trust_env=False,
                timeout=30,
            ) as c,
        ):
            for lang in DATA:
                results[lang + "-" + name] = measure(c, name, lang)
        (args.out / (name + ".json")).write_text(json.dumps(stats))
        (args.out / "result.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
