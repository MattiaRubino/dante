"""Owner-scoped identity and inventory for personal preferences."""

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    ColumnElement,
    Integer,
    Select,
    Text,
    case,
    func,
    or_,
    select,
    text,
    values,
)
from sqlalchemy import (
    column as sql_column,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, aliased, load_only

from dante.context.contracts import DanteContext
from dante.modules.temporal import activity_window
from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule
from dante.platform.database.titles import title_expression

from .admission import SeriesName
from .rules import FieldChange, SeriesKind

KINDS: tuple[SeriesKind | None, ...] = (None, "routine", "event")
type Key = tuple[UUID, SeriesKind | None]


def key(row: Rule) -> Key:
    if row.routine_ref is not None:
        return row.routine_ref, "routine"
    if row.event_ref is not None:
        return row.event_ref, "event"
    if row.target_ref is None:
        raise ValueError("missing_subject")
    return row.target_ref, None


def by_subject(rows: list[Rule]) -> dict[Key, list[Rule]]:
    """One pass without conflating Activity, Routine and recurring Event."""
    grouped: dict[Key, list[Rule]] = {}
    for row in rows:
        grouped.setdefault(key(row), []).append(row)
    return grouped


def column(kind: SeriesKind | None) -> InstrumentedAttribute[UUID | None]:
    if kind == "routine":
        return Rule.routine_ref
    if kind == "event":
        return Rule.event_ref
    return Rule.target_ref


async def current(db: AsyncSession, person: UUID, kind: SeriesKind, ref: UUID) -> UUID | None:
    sql = (
        "SELECT material_state_ref FROM dante.get_self_routine_recurrence(:person,:ref)"
        if kind == "routine"
        else "SELECT material_state_ref FROM dante.get_self_event_recurrence(:person,:ref)"
    )
    state = await db.scalar(text(sql), {"person": person, "ref": ref})
    return state if isinstance(state, UUID) else None


@dataclass(frozen=True, slots=True)
class Series:
    ref: UUID
    kind: SeriesKind
    title: str
    state: UUID


# Reduce by exact name and owner before invoking the authorized recurrence
# readers. An ordinary Event and a Routine without a rule are not series.
_MATCH = text("""
WITH candidates AS MATERIALIZED (
  SELECT r.routine_ref AS ref,'routine' AS kind,r.title
  FROM dante.list_self_routines(:person) r
  WHERE :routine AND r.lifecycle_state='active'
    AND normalize(casefold(normalize(regexp_replace(trim(r.title),'[[:space:]]+',' ','g')) COLLATE "pg_unicode_fast"))
      = normalize(casefold(normalize(CAST(:name AS text)) COLLATE "pg_unicode_fast"))
  UNION ALL
  SELECT e.event_ref, 'event', e.title FROM dante.event_expectation e
  WHERE :event AND e.self_person_ref=:person
    AND normalize(casefold(normalize(regexp_replace(trim(e.title),'[[:space:]]+',' ','g')) COLLATE "pg_unicode_fast"))
      = normalize(casefold(normalize(CAST(:name AS text)) COLLATE "pg_unicode_fast"))
)
SELECT c.ref,c.kind,CASE WHEN CAST(:maximum AS integer) IS NOT NULL THEN c.title END AS title,
       s.material_state_ref FROM candidates c
CROSS JOIN LATERAL (
    SELECT material_state_ref, effective_from_date,effective_from_instant
    FROM dante.get_self_routine_recurrence(:person,c.ref) WHERE c.kind='routine'
    UNION ALL
    SELECT material_state_ref, effective_from_date,effective_from_instant
    FROM dante.get_self_event_recurrence(:person,c.ref) WHERE c.kind='event'
) s
WHERE s.material_state_ref IS NOT NULL AND (CAST(:ref AS uuid) IS NULL OR c.ref=CAST(:ref AS uuid)) AND
    (CAST(:day AS date) IS NULL OR coalesce(s.effective_from_date,
        (s.effective_from_instant AT TIME ZONE :zone)::date)=CAST(:day AS date))
ORDER BY c.ref,c.kind
LIMIT CAST(:maximum AS integer)
""")


async def versions(
    db: AsyncSession, person: UUID, title: str, kind: SeriesKind, zone: str
) -> tuple[tuple[UUID, UUID], ...]:
    """Full native identity set for a creation preview, not a truncated candidate list."""
    rows = await db.execute(
        _MATCH,
        {
            "person": person,
            "maximum": None,
            "name": " ".join(title.split()),
            "routine": kind == "routine",
            "event": kind == "event",
            "ref": None,
            "day": None,
            "zone": zone,
        },
    )
    return tuple((row.ref, row.material_state_ref) for row in rows)


async def planning_subjects(
    db: AsyncSession, account: UUID, person: UUID, titles: dict[int, str]
) -> dict[int, tuple[UUID | None, bool]]:
    """One result per matched input. Never pick an arbitrary namesake.

    The query returns an identity only for a singleton. An ambiguous match
    exposes only whether any matching subject has a planning restriction.
    """
    if not titles:
        return {}
    requested = values(
        sql_column("position", Integer), sql_column("title", Text), name="requested"
    ).data(list(titles.items()))
    restricted = (
        select(Rule.field_ref)
        .where(
            Rule.account_ref == account,
            Rule.self_person_ref == person,
            Rule.target_ref == Activity.activity_ref,
            Rule.disposition == "EXCLUDE",
        )
        .correlate(Activity)
        .exists()
    )
    statement = (
        select(
            requested.c.position,
            case((func.count() == 1, func.min(Activity.activity_ref.cast(Text)))),
            case((func.count() > 1, func.bool_or(restricted)), else_=False),
        )
        .select_from(requested)
        .join(Activity, title_expression(Activity.title) == title_expression(requested.c.title))
        .where(Activity.self_person_ref == person, Activity.retired_at.is_(None))
        .group_by(requested.c.position)
    )
    return {
        i: (UUID(ref) if ref is not None else None, bool(banned))
        for i, ref, banned in await db.execute(statement)
    }


async def on_day(db: AsyncSession, ctx: DanteContext, title: str, day: date) -> Activity | None:
    """Bind the same native identity as the move, independently of slot availability."""
    rows = await activity_window.window(db, ctx, day)
    matches = activity_window.matching(rows, title)
    if len(matches) != 1 or not (ref := getattr(matches[0], "activity_ref", None)):
        return None
    target = await referenced(db, ctx.self_person_ref, (ref, None))
    return target if isinstance(target, Activity) else None


async def activities(db: AsyncSession, person: UUID, title: str) -> list[Activity]:
    """Resolve a local title up to ambiguity, reading only the subject basis."""
    return list(
        await db.scalars(
            select(Activity)
            .options(load_only(Activity.activity_ref, Activity.title, Activity.profile_revision))
            .where(
                Activity.self_person_ref == person,
                Activity.retired_at.is_(None),
                title_expression(Activity.title) == title_expression(title),
            )
            .execution_options(populate_existing=True)
            .limit(2)
        )
    )


async def referenced(db: AsyncSession, person: UUID, key: Key) -> Activity | Series | None:
    """Resolve a typed receipt, never search by a demonstrative or by title."""
    ref, kind = key
    if kind is None:
        return (
            await db.scalars(
                select(Activity)
                .options(
                    load_only(Activity.activity_ref, Activity.title, Activity.profile_revision)
                )
                .where(
                    Activity.self_person_ref == person,
                    Activity.activity_ref == ref,
                    Activity.retired_at.is_(None),
                )
                .execution_options(populate_existing=True)
            )
        ).one_or_none()
    statement = (
        """SELECT r.title, s.material_state_ref
           FROM dante.list_self_routines(:person) r
           CROSS JOIN dante.get_self_routine_recurrence(:person,:ref) s
           WHERE r.routine_ref=:ref AND r.lifecycle_state='active'"""
        if kind == "routine"
        else """SELECT e.title, s.material_state_ref
           FROM dante.event_expectation e
           CROSS JOIN dante.get_self_event_recurrence(:person,:ref) s
           WHERE e.self_person_ref=:person AND e.event_ref=:ref"""
    )
    row = (await db.execute(text(statement), {"person": person, "ref": ref})).one_or_none()
    return (
        Series(ref, kind, row.title, row.material_state_ref)
        if row and row.material_state_ref
        else None
    )


async def matching(
    db: AsyncSession, person: UUID, name: SeriesName, zone: str, *, ref: UUID | None = None
) -> list[Series]:
    if not name.title:
        return []
    rows = await db.execute(
        _MATCH,
        {
            "person": person,
            "maximum": 2,
            "name": name.title,
            "ref": ref,
            "routine": name.kind != "event",
            "event": name.kind != "routine",
            "day": name.start,
            "zone": zone,
        },
    )
    return [Series(*r) for r in rows]


# Keep the namespaces distinct even if two native identifiers happen to coincide.
# Only the already authorized routine reader exposes source titles to the runtime.
# Choose the newest applicable version before testing its expiry. Otherwise
# an older weekly field with a later end would create an empty subject and
# displace a visible one at the page limit. Keep future changes separate.
_INVENTORY = text("""
WITH known AS (
  SELECT coalesce(target_ref, routine_ref, event_ref) AS ref,
         CASE WHEN target_ref IS NOT NULL THEN 0 WHEN routine_ref IS NOT NULL THEN 1 ELSE 2 END AS kind,
         dimension, since_at, ends_at, confirmed_at, generation, weekly
    FROM dante.activity_preference
   WHERE account_ref=:account AND self_person_ref=:person
     AND generation<=:generation AND confirmed_at<=:at
     AND (NOT :activities OR target_ref IS NOT NULL)
     AND (CAST(:target AS uuid) IS NULL OR target_ref=:target)
), fields AS MATERIALIZED (
  SELECT ref,kind,since_at,ends_at FROM known WHERE NOT weekly
  UNION ALL
  SELECT ref,kind,since_at,ends_at FROM (
    SELECT DISTINCT ON (kind,ref,dimension) ref,kind,dimension,since_at,ends_at
      FROM known WHERE weekly AND since_at<=:at
     ORDER BY kind,ref,dimension,greatest(confirmed_at,since_at) DESC,generation DESC
  ) latest WHERE ends_at>:at
), names AS (
    SELECT a.activity_ref AS ref, 0 AS kind, a.title, a.retired_at IS NOT NULL AS retired
      FROM dante.activity_intention a WHERE a.self_person_ref=:person
    UNION ALL
    SELECT r.routine_ref, 1, r.title, r.lifecycle_state='ended'
      FROM dante.list_self_routines(:person) r WHERE NOT :activities AND EXISTS (SELECT FROM fields WHERE kind=1)
    UNION ALL
    SELECT e.event_ref, 2, e.title, false
      FROM dante.event_expectation e WHERE NOT :activities AND e.self_person_ref=:person
), items AS (
    SELECT ref,kind,title,retired,
           least(min(since_at) FILTER (WHERE since_at>:at),min(ends_at)) AS boundary
      FROM fields JOIN names USING(ref,kind)
     WHERE :term='' OR strpos(normalize(casefold(normalize(regexp_replace(title,'[[:space:]]+',' ','g')) COLLATE "pg_unicode_fast")),normalize(casefold(normalize(CAST(:term AS text)) COLLATE "pg_unicode_fast")))>0
     GROUP BY ref,kind,title,retired
), checked AS (
    SELECT min(boundary) AS next_change,
           sha256(string_agg(uuid_send(ref)||int4send(kind)||boolsend(retired)||
                    sha256(convert_to(title,'UTF8')), ''::bytea ORDER BY ref,kind)) AS material
      FROM items WHERE NOT :activities
)
SELECT ref,kind,title,retired,next_change,material FROM items CROSS JOIN checked
 WHERE CAST(:after AS uuid) IS NULL OR CASE WHEN :activities THEN ref>:after ELSE (ref,kind) >= (CAST(:after AS uuid),:kind) END
 ORDER BY ref,kind LIMIT :limit
""")


async def activity_inventory(
    db: AsyncSession,
    owner: Owner,
    now: datetime,
    *,
    after: UUID | None,
    target: UUID | None,
    limit: int,
    search: str,
) -> list[tuple[UUID, str, bool]]:
    rows = (
        await db.execute(
            _INVENTORY,
            {
                "account": owner.account_ref,
                "person": owner.self_person_ref,
                "generation": owner.memory_generation,
                "at": now,
                "activities": True,
                "kind": 0,
                "target": target,
                "after": after,
                "limit": limit,
                "term": search,
            },
        )
    ).all()
    return [(row.ref, row.title, row.retired) for row in rows]


async def inventory(
    db: AsyncSession, owner: Owner, now: datetime, after: Key | None, term: str
) -> tuple[list[tuple[UUID, SeriesKind | None, str, bool]], datetime | None, bytes]:
    rows = (
        await db.execute(
            _INVENTORY,
            {
                "account": owner.account_ref,
                "person": owner.self_person_ref,
                "generation": owner.memory_generation,
                "at": now,
                "term": term,
                "activities": False,
                "limit": 27,
                "target": None,
                "after": after[0] if after else None,
                "kind": KINDS.index(after[1]) if after else 0,
            },
        )
    ).all()
    return (
        [(r.ref, KINDS[r.kind], r.title, r.retired) for r in rows],
        rows[0].next_change if rows else None,
        bytes(rows[0].material) if rows else b"",
    )


async def fields(
    db: AsyncSession,
    owner: Owner,
    keys: list[Key],
    at: datetime,
    *,
    changes: tuple[FieldChange, ...] | None = None,
) -> list[Rule]:
    """Inventory or an exact edit under the owner lock, after subject resolution."""
    if not keys:
        return []
    predicates = [
        column(kind).in_(refs) for kind in KINDS if (refs := [ref for ref, k in keys if k == kind])
    ]
    query = select(Rule).where(
        Rule.account_ref == owner.account_ref,
        Rule.self_person_ref == owner.self_person_ref,
        Rule.generation <= owner.memory_generation,
        Rule.confirmed_at <= at,
        or_(*predicates),
    )
    if changes is not None:
        if not changes:
            return []
        relevant: ColumnElement[bool] = Rule.dimension.in_({c.dimension for c in changes})
        if any(c.period is not None for c in changes):
            relevant = or_(relevant, Rule.disposition == "EXCLUDE")
        query = query.where(relevant)
    return list(await db.scalars(query))


def _for_use(
    account: UUID,
    person: UUID,
    known: datetime,
    *,
    open_duration: bool,
    open_start: bool,
    enforce_exclusions: bool,
) -> Select[tuple[Rule]]:
    """Check permission and generation in the statement that fetches the values."""
    dimensions = [
        name for name, enabled in (("minutes", open_duration), ("period", open_start)) if enabled
    ]
    # NULL is the initial state, before the first pause or resume.
    allowed: ColumnElement[bool] = Owner.memory_paused.is_not(True) & Rule.dimension.in_(dimensions)
    if enforce_exclusions:
        allowed = or_(allowed, Rule.disposition == "EXCLUDE")
    elif open_start:
        # Even a read-only comparison must mask a saved band that is now
        # forbidden. Do not fetch any optional evidence during a pause.
        allowed = or_(allowed, Owner.memory_paused.is_not(True) & (Rule.disposition == "EXCLUDE"))
    return (
        select(Rule)
        .join(
            Owner,
            (Owner.account_ref == Rule.account_ref)
            & (Owner.self_person_ref == Rule.self_person_ref),
        )
        .where(
            Rule.account_ref == account,
            Rule.self_person_ref == person,
            Rule.generation <= Owner.memory_generation,
            Rule.confirmed_at <= known,
            allowed,
        )
        .execution_options(populate_existing=True)
    )


async def activity_fields(
    db: AsyncSession,
    account: UUID,
    person: UUID,
    refs: set[UUID],
    known: datetime,
    *,
    open_duration: bool,
    open_start: bool,
    planning: bool,
) -> list[Rule]:
    """An explicit ban survives a pause for planning only."""
    if not refs or not (planning or open_duration or open_start):
        return []
    query = (
        _for_use(
            account,
            person,
            known,
            open_duration=open_duration,
            open_start=open_start,
            enforce_exclusions=planning,
        )
        .join(Activity, Activity.activity_ref == Rule.target_ref)
        .where(
            Activity.self_person_ref == person,
            Activity.retired_at.is_(None),
            Rule.target_ref.in_(refs),
        )
    )
    return list(await db.scalars(query))


async def comparison_periods(
    db: AsyncSession, owner: Owner, ref: UUID, known: datetime
) -> list[Rule] | None:
    """Distinguish a live activity with no rules from an unavailable subject in one read."""
    fields = aliased(
        Rule,
        _for_use(
            owner.account_ref,
            owner.self_person_ref,
            known,
            open_duration=False,
            open_start=True,
            enforce_exclusions=False,
        )
        .where(Rule.target_ref == ref)
        .subquery(),
    )
    query = (
        select(Activity.activity_ref, fields)
        .outerjoin(fields, fields.target_ref == Activity.activity_ref)
        .where(
            Activity.activity_ref == ref,
            Activity.self_person_ref == owner.self_person_ref,
            Activity.retired_at.is_(None),
        )
        .execution_options(populate_existing=True)
    )
    result = (await db.execute(query)).all()
    return [field for _, field in result if field is not None] if result else None


async def activity_periods(
    db: AsyncSession, owner: Owner, refs: set[UUID], known: datetime
) -> list[Rule]:
    """Only time-of-day preferences and their masks can affect a band review."""
    if owner.memory_paused:
        return []
    return await activity_fields(
        db,
        owner.account_ref,
        owner.self_person_ref,
        refs,
        known,
        open_duration=False,
        open_start=True,
        planning=False,
    )


class StaleSeriesError(Exception):
    """The proposed subject, independently of any optional preference, has changed."""


async def proposal_fields(
    db: AsyncSession,
    owner: Owner,
    kind: SeriesKind,
    ref: UUID,
    state: UUID,
    known: datetime,
    *,
    open_duration: bool,
    open_start: bool,
    require_subject: bool = False,
) -> list[Rule]:
    """A primary series must be current even if all optional fields are disabled."""
    allowed = not owner.memory_paused and (open_start or open_duration)
    if not allowed and not require_subject:
        return []
    if state != await current(db, owner.self_person_ref, kind, ref):
        if require_subject:
            raise StaleSeriesError
        return []
    if not allowed:
        return []
    query = _for_use(
        owner.account_ref,
        owner.self_person_ref,
        known,
        open_duration=open_duration,
        open_start=open_start,
        enforce_exclusions=False,
    ).where(column(kind) == ref, Owner.memory_generation == owner.memory_generation)
    return list(await db.scalars(query))
