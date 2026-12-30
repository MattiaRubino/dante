"""Voluntary, silent panel projections. One contact identity across visit and preflight."""

from collections.abc import AsyncIterator, Callable, Iterable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid5, uuid7

from sqlalchemy import any_, bindparam, or_, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.intelligence.application.attention import (
    Origin,
    Route,
    origin_permission,
    panel_decision,
)
from dante.modules.memory import cleanup
from dante.modules.temporal.availability import Question, Status, Window, assess
from dante.modules.temporal.course_plan import MINUTE, Witness, verify
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Context,
)
from dante.platform.database.mappings.attention import AttentionEntryRow as Entry
from dante.platform.time import resolve_local_time

from . import authority
from .attention_budget import entry, get
from .authority import Fence, Owner, WorkError, authorized, guard, lock_owner
from .availability import Policy
from .opportunities import Candidate, Catalog, Coordinator, Interest, Proof, Signal, Snapshot
from .panel import Panel


@dataclass(frozen=True, slots=True)
class HomeSuggestion:
    ref: UUID
    version: UUID
    zone: str
    deadline: datetime
    windows: tuple[Window, ...]
    origin: Origin
    title: str | None
    detail: str | None


@dataclass(frozen=True, slots=True)
class SuggestionPage:
    version: UUID | None
    policy_ref: UUID | None
    available: tuple[Origin, ...]
    origins: tuple[Origin, ...]
    cards: tuple[HomeSuggestion, ...] = ()


async def current_catalog(
    db: AsyncSession, owner: Owner, catalog: Catalog | None
) -> Catalog | None:
    """Called under the owner context read lock, including on first enable."""
    if catalog and catalog.memory_generation is not None:
        # Check before enumeration, after expensive work and on cache reuse.
        current = await db.scalar(
            select(Context.memory_generation).where(
                Context.account_ref == owner.account,
                Context.self_person_ref == owner.person,
                Context.memory_paused.is_not(True),
            )
        )
        if current != catalog.memory_generation:
            return None
    return catalog


async def _entries(
    db: AsyncSession,
    owner: Owner,
    kind: Literal["TOPIC", "PANEL"],
    refs: Iterable[UUID],
) -> dict[UUID, Entry]:
    """One bounded lookup per authority check, including after lock reacquisition."""
    keys = list(dict.fromkeys(refs))
    if not keys:
        return {}
    rows = await db.scalars(
        select(Entry)
        .where(
            Entry.account_ref == owner.account,
            Entry.self_person_ref == owner.person,
            Entry.kind == kind,
            Entry.entry_ref == any_(bindparam("refs", keys, type_=ARRAY(PG_UUID(as_uuid=True)))),
        )
        .execution_options(populate_existing=True)
    )
    return {row.entry_ref: row for row in rows}


def _suppressed(prior: Entry | None, now: datetime) -> bool:
    return prior is not None and (
        prior.state == "DISMISSED" or (prior.resume_at is not None and now < prior.resume_at)
    )


async def effective(
    topic_ref: UUID, db: AsyncSession, owner: Owner, catalog: Catalog | None
) -> tuple[SuggestionPage, Catalog | None]:
    catalog = await current_catalog(db, owner, catalog)
    origins = sorted(catalog.origins) if catalog else []
    keys = {origin: origin_permission(topic_ref, origin) for origin in origins}
    grants = await _entries(db, owner, "TOPIC", (topic_ref, *keys.values()))
    topic = grants.get(topic_ref)
    enabled = []
    if topic and topic.state == "ON" and catalog and topic.basis_ref == catalog.revision:
        for origin, key in keys.items():
            grant = grants.get(key)
            if grant and grant.state == "ON" and grant.basis_ref == topic.version_ref:
                enabled.append(origin)
    page = SuggestionPage(
        topic.version_ref if topic else None,
        catalog.revision if catalog else None,
        tuple(origins),
        tuple(enabled),
    )
    return page, replace(catalog, origins=frozenset(enabled)) if catalog and enabled else None


def allowed(policy: Policy, source: Coordinator, f: Fence, now: datetime) -> Catalog | None:
    profile = policy.profile(f, None)
    if (
        profile.revoked is not False
        or profile.controls is not True
        or profile.expose is not True
        or profile.publish is not True
        or profile.source != "AVAILABLE"
        or now >= f.valid_until
    ):
        return None
    catalog = source.policy(f)
    return catalog if catalog and now < catalog.until else None


async def panel_outputs(
    db: AsyncSession,
    owner: Owner,
    topic: UUID,
    candidates: Iterable[Candidate],
    catalog: Catalog,
) -> frozenset[UUID]:
    """Veto panel output identities even if relabelled as a new root by a producer.

    Read only owner-scoped opaque keys. One bounded array parameter across
    producers, aliases and topics. Absence of a receipt grants no authority.
    """
    refs = {
        ref
        for row in candidates
        if (item := row.opportunity).topic == topic
        and item.owner == item.recipient == owner.person
        and item.origin in catalog.origins
        and isinstance(item.cause_ref, UUID)
        for ref in (
            (item.cause_ref,)
            if row.discovery is None
            else (item.cause_ref, *row.discovery.references())
        )
    }
    blocked: set[UUID] = set()
    if refs:
        keys = any_(bindparam("causes", list(refs), type_=ARRAY(PG_UUID(as_uuid=True))))
        receipts = await db.execute(
            select(Entry.entry_ref, Entry.version_ref).where(
                Entry.account_ref == owner.account,
                Entry.self_person_ref == owner.person,
                Entry.kind == "PANEL",
                or_(Entry.entry_ref == keys, Entry.version_ref == keys),
            )
        )
        for identity, revision in receipts:
            blocked.update((identity, revision))
    return frozenset(blocked)


@dataclass(frozen=True, slots=True)
class Prepared:
    fence: Fence
    version: UUID
    policy: Catalog
    results: tuple[tuple[Candidate, Proof], ...] = field(repr=False)
    handle: cleanup.Handle | None = None


@dataclass(slots=True)
class Suggestions:
    source: Coordinator
    _ready: dict[Owner, Prepared] = field(default_factory=dict, init=False, repr=False)

    instance: UUID = field(default_factory=uuid7, init=False, repr=False)

    def retire(self, h: cleanup.Handle) -> None:
        owner = Owner(h.account, h.person)
        prior = self._ready.get(owner)
        if prior and prior.handle == h:
            self._ready.pop(owner, None)

    async def _take(
        self, db: AsyncSession, owner: Owner, catalog: Catalog, now: datetime
    ) -> Prepared | None:
        ready = self._ready.pop(owner, None)
        if (
            ready
            and ready.handle
            and not await cleanup.consume_preparation(
                db,
                ready.handle,
                owner.key,
                catalog.memory_generation,
                self.instance,
                catalog.revision,
                now,
            )
        ):
            return None
        return ready

    def clear(self) -> None:
        self._ready.clear()

    async def _active_sources(
        self, db: AsyncSession, f: Fence, catalog: Catalog
    ) -> dict[UUID, Entry | None]:
        """The owner lock keeps the persisted gates stable through the decision."""
        active: dict[UUID, Entry | None] = {}
        keys = {source: uuid5(source, "attention-source:v1") for source in sorted(catalog.sources)}
        gates = await _entries(db, f.owner, "TOPIC", keys.values())
        for source, key in keys.items():
            gate = gates.get(key)
            if gate is None or gate.state == "ON":
                active[source] = gate
        return active

    def _collect(
        self,
        db: AsyncSession,
        f: Fence,
        catalog: Catalog,
        now: datetime,
        active: dict[UUID, Entry | None],
        outputs: frozenset[UUID],
        snapshot: tuple[tuple[Snapshot, ...], set[UUID]] | None = None,
    ) -> tuple[Candidate, ...]:
        """Reject known returns before ranking. Publication also requires an exact proven row."""
        if snapshot is None:
            isolated: set[UUID] = set()
            pages = self.source.snapshots(f, replace(catalog, sources=frozenset(active)), isolated)
        else:
            pages, isolated = snapshot
        rows = self.source.candidates(f, catalog, now, isolated, pages, outputs)
        for source in isolated:
            key = uuid5(source, "attention-source:v1")
            gate = active[source]
            if gate is None:
                db.add(entry(f.owner, "TOPIC", key, key, catalog.revision, "OFF", now))
            else:
                gate.version_ref, gate.changed_at, gate.state, gate.basis_ref = (
                    uuid7(),
                    now,
                    "OFF",
                    catalog.revision,
                )
        return rows

    async def _snapshot(
        self, db: AsyncSession, f: Fence, catalog: Catalog, now: datetime
    ) -> tuple[tuple[Candidate, ...], frozenset[UUID]]:
        active = await self._active_sources(db, f, catalog)
        isolated: set[UUID] = set()
        pages = self.source.snapshots(f, replace(catalog, sources=frozenset(active)), isolated)
        outputs = await panel_outputs(
            db, f.owner, self.source.topic, (r for page in pages for r in page.records), catalog
        )
        return self._collect(db, f, catalog, now, active, outputs, (pages, isolated)), outputs

    async def probe(
        self,
        factory: async_sessionmaker[AsyncSession],
        policy: Policy,
        f: Fence,
        source: UUID,
        expected: UUID,
    ) -> bool:
        """One read-only recovery probe per isolation revision. Never returns data."""
        async with factory.begin() as db:
            root = await guard(db, f)
            await lock_owner(db, f.owner)
            key = uuid5(source, "attention-source:v1")
            gate = await get(db, f.owner, "TOPIC", key)
            if not gate or gate.version_ref != expected or gate.state != "OFF":
                return False
            now = await authorized(db, policy, f, root)
            _, catalog = await effective(
                self.source.topic, db, f.owner, allowed(policy, self.source, f, now)
            )
            if not catalog or source not in catalog.sources or now >= root.ends_at:
                return False
            isolated: set[UUID] = set()
            pages = self.source.snapshots(
                f, replace(catalog, sources=frozenset({source})), isolated
            )
            outputs = await panel_outputs(
                db, f.owner, self.source.topic, (r for page in pages for r in page.records), catalog
            )
            self.source.candidates(f, catalog, now, isolated, pages, outputs)
            gate.version_ref, gate.changed_at = uuid7(), now
            if isolated:
                return False
            gate.state, gate.basis_ref = "ON", catalog.revision
            return True

    async def _unsuppressed(
        self, db: AsyncSession, f: Fence, catalog: Catalog, now: datetime, *, advance: bool
    ) -> tuple[tuple[Candidate, ...], frozenset[UUID]]:
        candidates, outputs = await self._snapshot(db, f, catalog, now)
        rows = tuple(r for r in candidates if not advance or r.origin is not Origin.VISIT)
        prior = await _entries(db, f.owner, "PANEL", (r.opportunity.key for r in rows))
        return tuple(r for r in rows if not _suppressed(prior.get(r.opportunity.key), now)), outputs

    @asynccontextmanager
    async def _preparation(self, owner: Owner) -> AsyncIterator[None]:
        """Do not retain a private proof if authorization fails or is cancelled."""
        prior = self._ready.get(owner)
        checked = False
        try:
            yield
            checked = True
        finally:
            if not checked and prior is not None and self._ready.get(owner) is prior:
                self._ready.pop(owner, None)

    @asynccontextmanager
    async def _staging(self, owner: Owner) -> AsyncIterator[Callable[[Prepared], None]]:
        staged: Prepared | None = None

        def stage(value: Prepared) -> None:
            nonlocal staged
            staged = value
            self._ready[owner] = value

        try:
            yield stage
        except BaseException:
            # Commit failure or cancellation may race a replacement after lock release.
            if staged is not None and self._ready.get(owner) is staged:
                self._ready.pop(owner, None)
            raise

    async def review(
        self, factory: async_sessionmaker[AsyncSession], policy: Policy, f: Fence, source: UUID
    ) -> None:
        """Preflight only. Persist a revocation handle for personal proofs, never their payload."""
        async with self._preparation(f.owner), factory.begin() as db:
            root = await guard(db, f)
            await lock_owner(db, f.owner)
            now = await authorized(db, policy, f, root)
            settings, catalog = await effective(
                self.source.topic, db, f.owner, allowed(policy, self.source, f, now)
            )
            if (
                not catalog
                or source not in catalog.sources
                or not settings.version
                or now >= root.ends_at
            ):
                self._ready.pop(f.owner, None)
                return
            version = settings.version
            if not catalog.origins - {Origin.VISIT}:
                self._ready.pop(f.owner, None)
                return
            # A replacement may be cancelled, denied or yield no proof. Retire
            # its predecessor before touching the source, not on successful return.
            saved = await self._take(db, f.owner, catalog, now)
            rows, outputs = await self._unsuppressed(db, f, catalog, now, advance=True)
            if (
                saved
                and (saved.fence, saved.policy, saved.version) == (f, catalog, version)
                and tuple(r for r, _ in saved.results) == rows
            ):
                proofs = saved.results
                self.source.counts[Signal.DUPLICATE] += 1
            else:
                proofs = ()
            del saved
        if not proofs:
            proofs = await self.source.compute(f.owner, rows, catalog)
        if not proofs:
            return
        async with self._staging(f.owner) as stage, factory.begin() as db:
            root = await guard(db, f)
            await lock_owner(db, f.owner)
            now = await authorized(db, policy, f, root)
            allowed_at_start = allowed(policy, self.source, f, now)
            settings, live = await effective(self.source.topic, db, f.owner, allowed_at_start)
            if settings.version != version or now >= root.ends_at or live != catalog:
                return
            prior = await _entries(db, f.owner, "PANEL", (r.opportunity.key for r, _ in proofs))
            eligible = {
                r: proof
                for r, proof in proofs
                if not _suppressed(prior.get(r.opportunity.key), now)
            }
            if not eligible:
                return
            gates = await self._active_sources(db, f, catalog)
            # Receipts may have appeared while computing. No unproven row
            # from the final local snapshot can be staged.
            outputs |= await panel_outputs(db, f.owner, self.source.topic, eligible, catalog)
            at = await authorized(db, policy, f, root)
            if allowed(policy, self.source, f, at) != allowed_at_start:
                return
            # The host view can change independently of SQL and the catalog revision.
            current = self._collect(db, f, catalog, at, gates, outputs)
            valid = tuple((row, eligible[row]) for row in current if row in eligible)
            if valid:
                handle = None
                if catalog.memory_generation is not None:
                    until = min(root.ends_at, catalog.until, f.valid_until)
                    if at >= until:
                        return
                    handle = await cleanup.register(
                        db,
                        f.owner.key,
                        catalog.memory_generation,
                        cleanup.Surface.PREPARATION,
                        self.instance,
                        catalog.revision,
                        until,
                        at,
                    )
                stage(Prepared(f, version, catalog, valid, handle))

    async def switch(
        self,
        panel: Panel,
        version: UUID | None,
        requested: frozenset[Origin],
        expected: UUID | None,
    ) -> None:
        """CAS all origin permissions together. Re-enabling requires a fresh policy."""
        async with panel.factory.begin() as db:
            f, now, until = await panel._scope(db, stop=not requested)
            old = await get(db, panel.owner, "TOPIC", self.source.topic)
            if (old.version_ref if old else None) != version:
                raise WorkError("revision_conflict")
            catalog = (
                await current_catalog(db, panel.owner, allowed(panel.policy, self.source, f, now))
                if requested
                else None
            )
            if requested and (
                catalog is None
                or catalog.revision != expected
                or not requested <= catalog.origins
                or now >= until
            ):
                raise WorkError("unavailable")
            if old is None:
                if not catalog:
                    return
                old = entry(
                    panel.owner,
                    "TOPIC",
                    self.source.topic,
                    self.source.topic,
                    catalog.revision,
                    "ON",
                    now,
                )
                db.add(old)
            else:
                old.version_ref, old.state, old.changed_at = (
                    uuid7(),
                    "ON" if requested else "OFF",
                    now,
                )
                if catalog:
                    old.basis_ref = catalog.revision
            for origin in Origin:
                key = origin_permission(self.source.topic, origin)
                grant = await get(db, panel.owner, "TOPIC", key)
                if grant:
                    grant.basis_ref, grant.version_ref, grant.changed_at = (
                        old.version_ref,
                        uuid7(),
                        now,
                    )
                    grant.state = "ON" if origin in requested else "OFF"
                elif origin in requested:
                    db.add(entry(panel.owner, "TOPIC", key, key, old.version_ref, "ON", now))
            if requested:
                # The last origin can still be dirty after the final lookup.
                await db.flush()
                at = await authority.now(db)
                if (
                    at < now
                    or at >= until
                    or panel.policy.current(f.owner, f.epoch) != f
                    or allowed(panel.policy, self.source, f, at) != catalog
                ):
                    raise WorkError("unavailable")
            self._ready.pop(panel.owner, None)
        if not requested:
            self.source.counts[Signal.DISABLED] += 1

    async def respond(
        self,
        panel: Panel,
        ref: UUID,
        version: UUID,
        action: Literal["dismiss", "later"],
        local: str | None = None,
    ) -> None:
        async with panel.factory.begin() as db:
            fence, now, until = await panel._scope(db, stop=action == "dismiss")
            row = await get(db, panel.owner, "PANEL", ref)
            if not row or row.topic_ref != self.source.topic:
                raise WorkError("missing")
            if row.version_ref != version or row.state == "DISMISSED":
                raise WorkError("revision_conflict")
            resume = None
            if action == "later":
                initial = allowed(panel.policy, self.source, fence, now)
                _, live = await effective(self.source.topic, db, panel.owner, initial)
                if not live:
                    raise WorkError("unavailable")
                try:
                    resume = resolve_local_time(
                        datetime.fromisoformat(local or ""), panel.ctx.effective_zone_id
                    )
                except (ValueError, OverflowError) as exc:
                    raise WorkError("invalid_deadline") from exc
                if not row.use_before or not now < resume < row.use_before or now >= until:
                    raise WorkError("invalid_deadline")
            elif action != "dismiss" or local is not None:
                raise WorkError("intent_conflict")
            row.state = "LATER" if resume else "DISMISSED"
            row.resume_at, row.changed_at, row.version_ref = resume, now, uuid7()
            if resume is not None:
                await db.flush()
                checked = await authority.now(db)
                if not now <= checked < min(until, resume):
                    raise WorkError("invalid_deadline")
                if (
                    panel.policy.current(fence.owner, fence.epoch) != fence
                    or allowed(panel.policy, self.source, fence, checked) != initial
                ):
                    raise WorkError("unavailable")
        self._ready.pop(panel.owner, None)
        self.source.counts[Signal.SNOOZED if resume else Signal.DISMISSED] += 1

    async def preferences(self, panel: Panel) -> SuggestionPage:
        """Settings never read the catalog contents or authorize publication."""
        async with self._preparation(panel.owner), panel.factory.begin() as db:
            f, now, until = await panel._scope(db, stop=True)
            page, catalog = await effective(
                self.source.topic, db, panel.owner, allowed(panel.policy, self.source, f, now)
            )
            ready = self._ready.get(panel.owner)
            if ready and (
                now >= until
                or (ready.fence, ready.version, ready.policy) != (f, page.version, catalog)
            ):
                self._ready.pop(panel.owner, None)
            return page

    async def visit(self, panel: Panel) -> SuggestionPage:
        async with self._preparation(panel.owner), panel.factory.begin() as db:
            f, now, until = await panel._scope(db)
            initial, catalog = await effective(
                self.source.topic, db, panel.owner, allowed(panel.policy, self.source, f, now)
            )
            if not catalog or not initial.version or now >= until:
                self._ready.pop(panel.owner, None)
                return initial
            rows, _ = await self._unsuppressed(db, f, catalog, now, advance=False)
            version = initial.version
            ready = await self._take(db, panel.owner, catalog, now)
        cached = (
            dict(ready.results)
            if ready and (ready.fence, ready.version, ready.policy) == (f, version, catalog)
            else {}
        )
        proofs = dict(
            await self.source.compute(
                panel.owner, tuple(r for r in rows if r not in cached), catalog
            )
        )
        proofs.update(cached)
        async with panel.factory.begin() as db:
            active, now, until = await panel._scope(db)
            settings, live = await effective(
                self.source.topic, db, panel.owner, allowed(panel.policy, self.source, active, now)
            )
            if active != f or settings.version != version or live != catalog or now >= until:
                return settings
            pending: dict[Candidate, tuple[Entry | None, tuple[Window, ...], datetime]] = {}
            candidates, outputs = await self._snapshot(db, f, catalog, now)
            still_current = set(candidates)
            prior = await _entries(
                db,
                panel.owner,
                "PANEL",
                (r.opportunity.key for r in rows if r in still_current and r in proofs),
            )
            for row in rows:
                if row not in still_current:
                    continue
                proof = proofs.get(row)
                if not proof:
                    continue
                item = row.opportunity
                old = prior.get(item.key)
                if _suppressed(old, now):
                    continue
                limit = min(item.deadline, catalog.until)
                if row.discovery is not None:
                    limit = min(limit, row.discovery.until)
                if now >= limit:
                    continue
                if isinstance(row, Interest):
                    if proof == row:
                        pending[row] = (old, (), limit)
                    continue
                if (
                    not isinstance(proof, Witness)
                    or proof.problem != row.problem
                    or row.problem.zone != panel.ctx.effective_zone_id
                ):
                    continue
                verified = verify(row.problem, proof.sittings)
                windows = tuple(Window(s.start, s.end) for s in verified.sittings)
                for window in windows:
                    evidence = await assess(
                        db,
                        panel.ctx,
                        Question(window, (window.end - window.start) // MINUTE, row.problem.zone),
                        until=min(limit, until),
                    )
                    if (
                        evidence.status != Status.WINDOW
                        or evidence.first != window
                        or evidence.basis is None
                    ):
                        self.source.counts[Signal.RECHECK] += 1
                        break
                else:
                    pending[row] = (old, windows, limit)
            # Re-read even negative dependencies (new blockers) under Temporal writer
            # guards above. No solver or external I/O after this fence.
            active, now, until = await panel._scope(db)
            base = allowed(panel.policy, self.source, active, now)
            settings, live = await effective(self.source.topic, db, panel.owner, base)
            if active != f or settings.version != version or live != catalog or now >= until:
                return settings
            gates = await self._active_sources(db, f, catalog)
            now = await authority.now(db)
            if (
                now >= until
                or panel.policy.current(f.owner, f.epoch) != f
                or allowed(panel.policy, self.source, f, now) != base
            ):
                raise WorkError("unavailable")
            cards = []
            created = 0
            publishing: set[Candidate] = set()
            # No await between the final local snapshot and staging publication.
            # Only proven rows can survive, in the order of the current view.
            present = self._collect(db, f, catalog, now, gates, outputs)
            for row in present:
                if row not in pending:
                    continue
                old, windows, limit = pending.pop(row)
                item = row.opportunity
                verdict = panel_decision(
                    authorized=True,
                    current=True,
                    available=True,
                    now=now,
                    limit=limit,
                    published=old is not None,
                    dismissed=old is not None and old.state == "DISMISSED",
                    resume=old.resume_at if old else None,
                )
                if verdict.route is not Route.PANEL:
                    self.source.counts[Signal.EXPIRED if now >= limit else Signal.RECHECK] += 1
                    continue
                material = item.material
                # Window bounds belong to the offer. A change of actual start
                # within those bounds also invalidates a previous response.
                if not isinstance(row, Interest) and windows != row.problem.slots:
                    material = uuid5(
                        item.material,
                        "verified-intervals/v1:"
                        + repr(tuple((w.start.isoformat(), w.end.isoformat()) for w in windows)),
                    )
                if old is None:
                    old = entry(
                        panel.owner,
                        "PANEL",
                        item.key,
                        self.source.topic,
                        material,
                        "SHOWN",
                        now,
                        limit,
                    )
                    db.add(old)
                    created += 1
                elif old.basis_ref != material or old.state == "LATER" or old.use_before != limit:
                    old.state, old.resume_at, old.changed_at = "SHOWN", None, now
                    old.basis_ref, old.version_ref, old.use_before = material, uuid7(), limit
                publishing.add(row)
                cards.append(
                    HomeSuggestion(
                        item.key,
                        old.version_ref,
                        panel.ctx.effective_zone_id,
                        limit,
                        windows,
                        row.origin,
                        row.title if isinstance(row, Interest) else None,
                        row.detail if isinstance(row, Interest) else None,
                    )
                )
            # A blocked INSERT or UPDATE can outlive the last source check.
            # The batch has no externally visible receipt until commit.
            if cards and (db.new or db.dirty):
                await db.flush()
                at = await authority.now(db)
                if (
                    at < now
                    or at >= until
                    or any(at >= card.deadline for card in cards)
                    or panel.policy.current(f.owner, f.epoch) != f
                    or allowed(panel.policy, self.source, f, at) != base
                    or not publishing.issubset(self._collect(db, f, catalog, at, gates, outputs))
                ):
                    await db.rollback()
                    self.source.counts[Signal.RECHECK] += len(cards)
                    return settings
        self.source.counts[Signal.RECHECK] += len(pending)
        self.source.counts[Signal.ELIGIBLE] += len(cards)
        self.source.counts[Signal.PUBLISHED] += created
        return replace(settings, cards=tuple(cards))
