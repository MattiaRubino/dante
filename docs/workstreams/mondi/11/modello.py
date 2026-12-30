"""Modello eseguibile circoscritto, a memoria singola. Non è il backend Dante."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Callable


class Stop(Exception):
    """Risultato negativo del protocollo semplificato."""


def require(ok: bool, code: str) -> None:
    if not ok:
        raise Stop(code)


@dataclass
class Source:
    owner: str
    subject: str
    unit: str
    observations: dict[str, Decimal] = field(default_factory=dict)
    rev: int = 1
    allowed: bool = True


@dataclass
class View:
    source: str
    kind: str
    period: str = "week"


@dataclass
class World:
    title: str
    pages: dict[str, dict[str, View]]
    landing: str
    rev: int = 1
    archived: bool = False


@dataclass(frozen=True)
class Impact:
    world: str
    revision: int
    # (fonte, revisione, quanti altri Mondi sono collegati)
    refs: tuple[tuple[str, int, tuple[str, ...]], ...]
    future: tuple[str, ...]


@dataclass
class Lab:
    worlds: dict[str, World]
    sources: dict[str, Source]
    future: dict[str, tuple[str, ...]] = field(default_factory=dict)
    receipts: dict[tuple[str, str], tuple] = field(default_factory=dict)
    principal: str = "demo"

    def resolve(self, key: str) -> Source:
        s = self.sources.get(key)
        require(s is not None and s.allowed and s.subject == self.principal, "unavailable")
        return s

    def current(self, key: str, expected: int, *, archived=False) -> World:
        world = self.worlds.get(key)
        require(world is not None, "missing")
        require(world.rev == expected, "stale")
        require(archived or not world.archived, "archived")
        return world

    @staticmethod
    def links(w: World) -> set[str]:
        return {v.source for page in w.pages.values() for v in page.values()}

    def check(self, worlds: dict[str, World]) -> None:
        pages, views = set(), set()
        for w in worlds.values():
            require(bool(w.title.strip()), "name")
            require(w.landing in w.pages, "landing")
            for pid, page in w.pages.items():
                require(pid not in pages, "page_id")
                pages.add(pid)
                for vid, v in page.items():
                    require(vid not in views, "view_id")
                    require(v.source in self.sources, "dangling")
                    views.add(vid)

    def commit(self, wid: str, rev: int, change: Callable[[World], None]) -> None:
        old = self.current(wid, rev)
        proposed = deepcopy(old)
        change(proposed)
        proposed.rev = rev + 1
        candidate = self.worlds | {wid: proposed}
        self.check(candidate)
        self.worlds = candidate

    def add(self, wid, rev, pid, vid, v):
        self.resolve(v.source)
        def include(w):
            require(pid in w.pages, "page_id")
            require(vid not in w.pages[pid], "view_id")
            w.pages[pid][vid] = deepcopy(v)
        self.commit(wid, rev, include)

    def duplicate(self, wid, rev, pid, target):
        def clone(w):
            require(pid in w.pages and target not in w.pages, "page_id")
            for v in w.pages[pid].values():
                self.resolve(v.source)
            w.pages[target] = {target + "/" + i: deepcopy(v) for i, v in w.pages[pid].items()}
        self.commit(wid, rev, clone)

    def move(self, src, sr, page, vid, dst, dr, target):
        require(src != dst, "cross_world_only")
        a = deepcopy(self.current(src, sr))
        b = deepcopy(self.current(dst, dr))
        require(vid in a.pages.get(page, {}) and target in b.pages, "missing")
        view = a.pages[page].pop(vid)
        self.resolve(view.source)
        require(vid not in b.pages[target], "view_id")
        b.pages[target][vid] = view
        a.rev += 1
        b.rev += 1
        candidate = self.worlds | {src: a, dst: b}
        self.check(candidate)
        self.worlds = candidate

    def library(self):
        used = set().union(*(self.links(w) for w in self.worlds.values()))
        return {k for k, s in self.sources.items() if s.allowed and s.subject == self.principal
                and s.owner == "local" and k not in used}

    def impact(self, wid) -> Impact:
        w = self.worlds[wid]
        refs = tuple((k, self.resolve(k).rev, tuple(sorted(other for other, z in self.worlds.items()
                      if other != wid and k in self.links(z))))
                     for k in sorted(self.links(w)))
        return Impact(wid, w.rev, refs, self.future.get(wid, ()))

    def remove(self, shown: Impact):
        self.current(shown.world, shown.revision, archived=True)
        require(shown == self.impact(shown.world), "review")
        require(not shown.future, "resolve_future")
        del self.worlds[shown.world]

    def distance(self, worlds: list[str]):
        refs = set().union(*(self.links(self.worlds[w]) for w in worlds))
        facts = {}
        for ref in sorted(refs):
            s = self.resolve(ref)
            require(s.unit == "km", "metric")
            for rid, value in s.observations.items():
                key = (s.owner, s.subject, rid)
                require(facts.get(key, value) == value, "conflict")
                facts[key] = value
        return sum(facts.values(), Decimal(0)) if facts else None

    def correct(self, ref, expected, rid, value, op, actor="demo"):
        require(actor == self.principal, "unavailable")
        s = self.resolve(ref)
        key = (actor, op)
        payload = (ref, expected, rid, value)
        if key in self.receipts:
            require(self.receipts[key] == payload, "key_conflict")
            return "already"
        require(s.rev == expected, "stale")
        require(rid in s.observations, "missing")
        require(isinstance(value, Decimal) and value.is_finite() and value >= 0, "value")
        changed = s.observations[rid] != value
        if changed:
            s.observations[rid] = value
            s.rev += 1
        self.receipts[key] = payload
        return "applied" if changed else "unchanged"


def template(name: str, layout: list[tuple[str, str, str]]) -> Lab:
    """Ogni slot del modello crea una fonte vuota condivisa nel solo esempio."""
    w = World(name, {}, layout[0][0])
    sources = {}
    for i, (page, slot, kind) in enumerate(layout):
        sources.setdefault(slot, Source("local", "demo", "kg"))
        w.pages.setdefault(page, {})[f"view-{i}"] = View(slot, kind)
    return Lab({"w": w}, sources)


@dataclass(frozen=True)
class Assignment:
    occurrence: str
    plan_revision: int
    scheduled_day: int
    expected_g: int
    actual_g: int | None = None
    status: str = "unknown"


def fortnight() -> dict[str, Assignment]:
    return {f"{day}-{slot}": Assignment(f"{day}-{slot}", 1, day, 80)
            for day in range(1, 15) for slot in ("morning", "noon", "evening")}


def reschedule(plan, key, day):
    from dataclasses import replace
    return {**plan, key: replace(plan[key], scheduled_day=day)}


def replace_future(plan, from_day, grams):
    from dataclasses import replace
    return {k: replace(v, plan_revision=2, expected_g=grams)
            if v.scheduled_day >= from_day and v.status == "unknown" else v
            for k, v in plan.items()}
