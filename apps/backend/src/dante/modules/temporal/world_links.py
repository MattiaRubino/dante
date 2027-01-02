"""World availability. All writes participate in the caller's temporal transaction."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import UUID7, AfterValidator, BaseModel, ConfigDict, Field
from sqlalchemy import delete, insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.worlds import WorldRow
from dante.platform.database.mappings.worlds import WorldTimelineLinkRow as Link
from dante.platform.http.problem import ProblemError

Subject = Literal["activity", "event", "occurrence", "series"]


def _unique(values: list[UUID]) -> list[UUID]:
    if len(set(values)) != len(values):
        raise ValueError("Duplicate world reference.")
    return values


WorldRefs = Annotated[list[UUID7], Field(max_length=99), AfterValidator(_unique)]


class WorldChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected: WorldRefs
    refs: WorldRefs


class WorldOption(BaseModel):
    id: UUID
    name: str
    icon: str
    color: str


class WorldCatalog(BaseModel):
    items: list[WorldOption]
    selected: list[UUID]


def _conflict() -> ProblemError:
    return ProblemError(
        status=409,
        code="temporal.worlds.conflict",
        category="conflict",
        title="World links changed",
        detail="Reload the element and check the available worlds.",
    )


class WorldLinks:
    def __init__(self, session: AsyncSession, account: UUID, actor: UUID) -> None:
        self.db = session
        self.account = account
        self.actor = actor

    async def catalog(self, kind: Subject | None, ref: UUID | None) -> WorldCatalog:
        if (kind is None) != (ref is None):
            raise _conflict()
        selected: list[UUID] = []
        if kind is not None and ref is not None:
            _, _, selected = await self.resolve(kind, ref)
        rows = await self.db.execute(
            select(WorldRow.world_ref, WorldRow.name, WorldRow.icon_key, WorldRow.color_key)
            .where(WorldRow.account_ref == self.account, WorldRow.self_person_ref == self.actor)
            .order_by(WorldRow.name, WorldRow.world_ref)
        )
        return WorldCatalog(
            items=[WorldOption(id=w, name=n, icon=i, color=c) for w, n, i, c in rows],
            selected=selected,
        )

    async def _read(self, kind: str, ref: UUID) -> list[UUID | None]:
        return list(
            await self.db.scalars(
                select(Link.world_ref)
                .where(
                    Link.account_ref == self.account,
                    Link.self_person_ref == self.actor,
                    Link.kind == kind,
                    Link.target_ref == ref,
                )
                .order_by(Link.slot)
            )
        )

    async def resolve(self, kind: Subject, ref: UUID) -> tuple[str, UUID, list[UUID]]:
        params = {"actor": self.actor, "ref": ref}
        if kind in ("activity", "event"):
            check = (
                "SELECT 1 FROM dante.activity_intention WHERE activity_ref=:ref AND self_person_ref=:actor"
                if kind == "activity"
                else "SELECT 1 FROM dante.event_expectation WHERE event_ref=:ref AND self_person_ref=:actor"
            )
            if not await self.db.scalar(text(check), params):
                raise _conflict()
            if kind == "activity":
                occurrence = await self.db.scalar(
                    text("SELECT dante.get_self_materialized_activity_occurrence(:actor,:ref)"),
                    params,
                )
                if occurrence:
                    return await self.resolve("occurrence", occurrence)
            return kind, ref, [w for w in await self._read(kind, ref) if w]
        row = (
            await self.db.execute(
                text(
                    "SELECT source_native_ref, governing_recurrence_state_ref FROM dante.get_self_occurrence(:actor,:ref)"
                ),
                params,
            )
        ).one_or_none()
        if row is None:
            raise _conflict()
        if kind == "occurrence":
            local = await self._read(kind, ref)
            if local:
                return kind, ref, [w for w in local if w]
        event = await self.db.scalar(
            text(
                "SELECT 1 FROM dante.event_expectation WHERE event_ref=:ref AND self_person_ref=:actor"
            ),
            {"actor": self.actor, "ref": row.source_native_ref},
        )
        state = row.governing_recurrence_state_ref
        if kind == "series":
            state = await self.db.scalar(
                text(
                    "SELECT recurrence_state_ref FROM dante.get_self_occurrence_edit_revision(:actor,:ref)"
                ),
                params,
            )
        elif event:
            state = (
                await self.db.scalar(
                    text(
                        "SELECT effective_structure_state_ref FROM dante.get_self_event_recurring_first_structure(:actor,:ref)"
                    ),
                    params,
                )
                or state
            )
        if state is None:
            raise _conflict()
        source = "event_state" if event else "routine_state"
        refs = [w for w in await self._read(source, state) if w]
        return (source, state, refs) if kind == "series" else (kind, ref, refs)

    async def replace(self, kind: str, ref: UUID, refs: list[UUID]) -> None:
        if refs:
            available = set(
                await self.db.scalars(
                    select(WorldRow.world_ref).where(
                        WorldRow.account_ref == self.account,
                        WorldRow.self_person_ref == self.actor,
                        WorldRow.world_ref.in_(refs),
                    )
                )
            )
            if len(refs) > 99 or len(available) != len(refs):
                raise _conflict()
        await self.db.execute(
            delete(Link).where(
                Link.account_ref == self.account,
                Link.self_person_ref == self.actor,
                Link.kind == kind,
                Link.target_ref == ref,
            )
        )
        slots: list[UUID | None] = [None] if kind == "occurrence" else []
        slots.extend(refs)
        if slots:
            await self.db.execute(
                insert(Link),
                [
                    {
                        "account_ref": self.account,
                        "self_person_ref": self.actor,
                        "kind": kind,
                        "target_ref": ref,
                        kind + "_ref": ref,
                        "slot": i,
                        "world_ref": w,
                    }
                    for i, w in enumerate(slots, start=0 if kind == "occurrence" else 1)
                ],
            )

    async def edit(self, kind: Subject, ref: UUID, change: WorldChange) -> None:
        target, key, current = await self.resolve(kind, ref)
        if current == change.refs:
            return
        if current != change.expected:
            raise _conflict()
        await self.replace(target, key, change.refs)

    async def inherit(self, owner: str, old: UUID, new: UUID, change: WorldChange | None) -> None:
        kind = owner + "_state"
        current = [w for w in await self._read(kind, old) if w]
        if change is not None and change.expected != current:
            raise _conflict()
        if change is not None or current:
            await self.replace(kind, new, current if change is None else change.refs)

    async def convert(self, kind: str, ref: UUID, source: str, state: UUID) -> None:
        refs = [w for w in await self._read(kind, ref) if w]
        if refs:
            await self.replace(source, state, refs)
            await self.replace(kind, ref, [])
