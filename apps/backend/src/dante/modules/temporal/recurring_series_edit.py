"""Authoritative, bounded preparation of a structural recurring-series revision.

The returned plan is intentionally private to the transaction. A browser
fingerprint alone never grants permission to replace Recurrence or facts.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from copy import deepcopy
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta
from itertools import pairwise
from typing import Literal, cast
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.temporal.availability_guard import lock_roots
from dante.modules.temporal.event import _read_event_in_session
from dante.modules.temporal.event_occurrence_policy import EventOccurrencePolicyApplication
from dante.modules.temporal.life_area import (
    change_life_area_color_in_session,
    create_life_area_in_session,
)
from dante.modules.temporal.objective_measurements import validate_template_measures
from dante.modules.temporal.occurrence import (
    CalendarCoordinate,
    OccurrenceApplication,
    OccurrenceSourceNotFoundError,
    _calendar_candidates,
    _candidate_instant,
    _occurrence,
    _zone,
)
from dante.modules.temporal.occurrence_edit_inventory import OccurrenceEditInventoryApplication
from dante.modules.temporal.occurrence_edit_scope import RecurrenceEditScopePlan
from dante.modules.temporal.recurrence import (
    CalendarRecurrence,
    RecurrenceApplication,
    RecurrencePersistenceError,
    _validate,
    _view,
)
from dante.modules.temporal.recurring_series_reconciliation import (
    SeriesReconciliation,
    SeriesReconciliationError,
    SeriesReconciliationWindow,
)
from dante.modules.temporal.recurring_structure_policy import (
    RecurringStructurePolicyApplication,
    RecurringStructurePolicyError,
)
from dante.modules.temporal.recurring_structure_preview import (
    RecurringStructurePreviewApplication,
)
from dante.modules.temporal.routine_occurrence_policy import RoutineOccurrencePolicyApplication
from dante.modules.temporal.world_links import WorldChange, WorldLinks
from dante.platform.database.references import NativeRef
from dante.platform.observability.logging import log_event

_LOGGER = logging.getLogger(__name__)
_MAX_SERIALIZATION_ATTEMPTS = 3
_SERIALIZATION_RETRY_DELAY_SECONDS = 0.025


def _is_serialization_failure(exc: BaseException) -> bool:
    """Only SQLSTATE 40001 permits repeating a fully rolled-back transaction.

    Governed temporal dependencies sometimes wrap DBAPI errors in domain
    exceptions; preserve their causal chain without retrying stale edits,
    malformed requests, unique violations or unrelated database errors.
    """
    current: BaseException | None = exc
    while current is not None:
        original = getattr(current, "orig", None)
        if (
            getattr(original, "sqlstate", None) == "40001"
            or getattr(original, "pgcode", None) == "40001"
        ):
            return True
        current = current.__cause__
    return False


type SeriesScope = Literal["this_and_following", "from_next"]
type SeriesOwner = Literal["routine", "event"]
type ProtectionReason = Literal["registration", "skipped", "local_change", "legacy_unknown"]


class RecurringSeriesEditConflictError(RuntimeError):
    """The source, preview, selected identity or inventory changed."""


@dataclass(frozen=True, slots=True)
class RecurringSeriesPrepared:
    source_ref: UUID
    owner: SeriesOwner
    selected_ref: UUID
    prior_state_ref: UUID
    replacement_recurrence: CalendarRecurrence
    scope: RecurrenceEditScopePlan
    reconciliation: SeriesReconciliation
    # Provenance of the inventory only. Later dates are governed by the template.
    materialized_window: SeriesReconciliationWindow
    fingerprint: str
    source_fingerprint: str
    protected_occurrences: tuple[tuple[UUID, ProtectionReason, datetime], ...]


@dataclass(frozen=True, slots=True)
class RecurringSeriesAccepted:
    source_ref: UUID
    recurrence_state_ref: UUID
    superseded_count: int
    protected_count: int
    preserved_occurrence_ref: UUID | None = None
    replayed: bool = False


@dataclass(frozen=True, slots=True)
class RecurringSeriesSource:
    source_ref: UUID
    owner: SeriesOwner
    edit_revision: int
    recurrence_state_ref: UUID
    recurrence: CalendarRecurrence
    structure_snapshot: dict[str, object]
    title: str
    selected_date: date
    description: str | None
    location: str | None
    color_code: str | None
    remaining_including_selected: int | None
    remaining_after_selected: int | None


def _remaining_expected_calendar_counts(
    recurrence: CalendarRecurrence, selected_date: date
) -> tuple[int | None, int | None]:
    """Respect an existing finite series when editing its later segment.

    Count the source's canonical civil candidates rather than subtracting
    weeks/months in the browser. Count all wall times on the selected day
    for the exclusive from-next boundary. A locally edited occurrence still
    has its original recurrence coordinate.
    """
    if recurrence.range_kind != "expected_count":
        return None, None
    if recurrence.expected_occurrence_count is None:
        raise SeriesReconciliationError("Finite series count is missing.")
    if selected_date < recurrence.effective_from:
        raise SeriesReconciliationError("Selected instance precedes its series.")

    candidates = _calendar_candidates(
        UUID(int=0),
        recurrence,
        recurrence.effective_from,
        selected_date + timedelta(days=1),
        ZoneInfo(recurrence.zone_id or "UTC"),
    )
    dates = [
        coordinate.generated_date
        for candidate in candidates
        if isinstance(coordinate := candidate.coordinate, CalendarCoordinate)
    ]
    before = sum(day < selected_date for day in dates)
    through = sum(day <= selected_date for day in dates)
    if before == through:
        raise SeriesReconciliationError(
            "Selected instance is not in the current finite recurrence."
        )
    remaining = recurrence.expected_occurrence_count
    return remaining - before, remaining - through


def _future_series_suffix(
    rule: CalendarRecurrence, *, captured_at: datetime, effective_zone_id: str
) -> CalendarRecurrence:
    """Apply the from-next cutover to the rule that checkpoints will actually read.

    The structural editor accepts at most one start per civil day. Keep the
    phase anchor and debit only real calendar candidates (including DST skips
    in the generator). A finite edit must never extend its original last day
    merely because some of its proposed days already elapsed.
    """
    _validate(rule)
    zone = _zone(rule.zone_id if rule.wall_times and rule.zone_id else effective_zone_id)
    today = captured_at.astimezone(zone).date()
    if rule.effective_from > today:
        return rule
    tomorrow = today + timedelta(days=1)
    remaining = rule.expected_occurrence_count
    # Open and date-bounded rules need only today's start. Count-bounded
    # rules have at most 730 candidates and use their full elapsed prefix.
    candidates = _calendar_candidates(
        UUID(int=0), rule, rule.effective_from if remaining is not None else today, tomorrow, zone
    )
    boundary = today
    for candidate in candidates:
        coordinate = candidate.coordinate
        if not isinstance(coordinate, CalendarCoordinate):
            raise SeriesReconciliationError("Expected a calendar coordinate.")
        if _candidate_instant(coordinate, zone) <= captured_at:
            if remaining is not None:
                remaining -= 1
            if coordinate.generated_date == today:
                boundary = tomorrow
    if remaining == 0 or (rule.effective_until is not None and rule.effective_until <= boundary):
        raise SeriesReconciliationError("Non ci sono istanze future da modificare.")
    return replace(rule, effective_from=boundary, expected_occurrence_count=remaining)


def _child_operation(parent: str, purpose: str) -> str:
    return f"series:{purpose}:{hashlib.sha256(parent.encode()).hexdigest()}"


def _protection_reason(value: str) -> ProtectionReason:
    if value == "registration":
        return "registration"
    if value == "skipped":
        return "skipped"
    if value == "local_change":
        return "local_change"
    if value == "legacy_unknown":
        return "legacy_unknown"
    raise RecurringSeriesEditConflictError("Unknown future-instance protection.")


def _request_hash(
    *,
    self_person_ref: NativeRef,
    selected_occurrence_ref: UUID,
    requested_scope: SeriesScope,
    expected_revision: int,
    expected_state_ref: UUID,
    effective_zone_id: str,
    proposed_recurrence: CalendarRecurrence,
    proposed_structure: dict[str, object],
    worlds: WorldChange | None = None,
    profile_patch: dict[str, str | None] | None,
) -> str:
    intent = {
        "actor": str(self_person_ref),
        "selected": str(selected_occurrence_ref),
        "scope": requested_scope,
        "revision": expected_revision,
        "state": str(expected_state_ref),
        "zone": effective_zone_id,
        "recurrence": asdict(proposed_recurrence),
        "structure": proposed_structure,
        **({"worlds": worlds.model_dump(mode="json")} if worlds is not None else {}),
        "profile": profile_patch,
    }
    return hashlib.sha256(
        json.dumps(intent, sort_keys=True, default=str, separators=(",", ":")).encode()
    ).hexdigest()


def _validate_series_area_intent(owner: SeriesOwner, structure: dict[str, object]) -> None:
    """Validate the explicit, mutually exclusive Life Area write intents.

    The preview fingerprint includes these immutable draft values. No area is
    created or recolored until the matching preview is accepted atomically.
    """
    template = structure.get("activity_template") if owner == "routine" else structure
    if not isinstance(template, dict):
        raise SeriesReconciliationError("Recurring Life Area template is invalid.")
    assigned = template.get("life_area_ref")
    created = structure.get("new_life_area")
    appearance = structure.get("area_color_change")
    if created is not None and appearance is not None:
        raise SeriesReconciliationError("Choose one Life Area change.")
    if created is not None:
        if not isinstance(created, dict) or set(created) != {"name", "color_code"}:
            raise SeriesReconciliationError("New recurring Life Area is invalid.")
        name = created.get("name")
        color = created.get("color_code")
        if (
            assigned is not None
            or not isinstance(name, str)
            or not name.strip()
            or len(name) > 100
            or name != name.strip()
            or not isinstance(color, str)
            or len(color) != 7
            or color[0] != "#"
            or any(ch not in "0123456789ABCDEF" for ch in color[1:])
        ):
            raise SeriesReconciliationError("New recurring Life Area is invalid.")
    if appearance is not None:
        if not isinstance(appearance, dict) or set(appearance) != {
            "life_area_ref",
            "expected_revision",
            "color_code",
        }:
            raise SeriesReconciliationError("Recurring Life Area appearance is invalid.")
        ref = appearance.get("life_area_ref")
        revision = appearance.get("expected_revision")
        color = appearance.get("color_code")
        try:
            canonical = str(UUID(str(ref)))
        except (TypeError, ValueError, AttributeError) as exc:
            raise SeriesReconciliationError("Recurring Life Area reference is invalid.") from exc
        if (
            canonical != ref
            or ref != assigned
            or type(revision) is not int
            or revision < 1
            or not isinstance(color, str)
            or len(color) != 7
            or color[0] != "#"
            or any(ch not in "0123456789ABCDEF" for ch in color[1:])
        ):
            raise SeriesReconciliationError("Recurring Life Area appearance is invalid.")


def _validate_structure(
    owner: SeriesOwner,
    recurrence: CalendarRecurrence,
    structure: dict[str, object],
    *,
    strict_objective_ranges: bool = False,
) -> None:
    if structure.get("version") != 1:
        raise SeriesReconciliationError("Unsupported series structure version.")
    _validate_series_area_intent(owner, structure)
    duration_minutes = structure.get("duration_minutes")
    duration_days = structure.get("duration_days")
    reminder = structure.get("reminder_lead_minutes")
    if reminder is not None and (type(reminder) is not int or not 0 <= reminder <= 10_080):
        raise SeriesReconciliationError("Recurring Reminder is invalid.")

    def window(value: object) -> tuple[int, int]:
        if not isinstance(value, dict) or set(value) != {
            "start_offset_minutes",
            "duration_minutes",
        }:
            raise SeriesReconciliationError("Recurring Activity window is invalid.")
        start = value["start_offset_minutes"]
        length = value["duration_minutes"]
        if (
            type(start) is not int
            or type(length) is not int
            or not -525_600 <= start <= 525_600
            or not 1 <= length <= 525_600
        ):
            raise SeriesReconciliationError("Recurring Activity window is invalid.")
        return start, start + length

    def text_value(value: object, *, limit: int = 300) -> bool:
        return (
            isinstance(value, str)
            and bool(value)
            and value == value.strip()
            and len(value) <= limit
        )

    def objectives(value: object, activity: dict[str, object] | None = None) -> None:
        try:
            validate_template_measures(value, activity)
        except ValueError as exc:
            raise SeriesReconciliationError(str(exc)) from exc
        if not isinstance(value, list) or len(value) > 100:
            raise SeriesReconciliationError("Recurring Objectives are invalid.")
        for item in value:
            if not isinstance(item, dict) or not text_value(item.get("label")):
                raise SeriesReconciliationError("Recurring Objective is invalid.")
            kind = item.get("result_kind")
            if kind not in {"boolean", "quantity", "range", "qualitative"}:
                raise SeriesReconciliationError("Recurring Objective kind is invalid.")
            if type(item.get("presentation_order")) is not int:
                raise SeriesReconciliationError("Recurring Objective order is invalid.")
            if kind == "quantity" and (
                item.get("comparator_code") not in {"eq", "gte", "lte"}
                or type(item.get("target_value")) not in {float, int}
            ):
                raise SeriesReconciliationError("Recurring Objective quantity is invalid.")
            if kind == "range" and (
                item.get("comparator_code") != "between"
                or type(item.get("target_min")) not in {float, int}
                or type(item.get("target_max")) not in {float, int}
                or (
                    item["target_min"] >= item["target_max"]
                    if strict_objective_ranges
                    else item["target_min"] > item["target_max"]
                )
            ):
                raise SeriesReconciliationError("Recurring Objective range is invalid.")

    if owner == "routine":
        template = structure.get("activity_template")
        all_day = isinstance(template, dict) and template.get("placement_kind") == "all_day"
        if (
            recurrence.clock_basis_code != "named_zone"
            or len(recurrence.wall_times) != (0 if all_day else 1)
            or not isinstance(template, dict)
            or template.get("version") != 1
            or type(duration_minutes) is not int
            or not 1 <= duration_minutes <= 525_600
        ):
            raise SeriesReconciliationError(
                "Recurring Activity requires a named-zone calendar and a complete template."
            )
        objectives(template.get("objectives"), template)
        if all_day:
            days = template.get("duration_days")
            if (
                type(days) is not int
                or not 1 <= days <= 365
                or duration_minutes != days * 1440
                or template.get("root_window") is not None
                or reminder is not None
            ):
                raise SeriesReconciliationError("Recurring all-day Activity duration is invalid.")
        else:
            root_start, root_end = window(template.get("root_window"))
            if root_end - root_start != duration_minutes:
                raise SeriesReconciliationError(
                    "Recurring Activity duration disagrees with its plan."
                )
            if reminder is not None and root_start != 0:
                raise SeriesReconciliationError("Recurring Reminder needs the root plan.")
        if (
            template.get("session_capture_mode")
            not in {"disabled", "record", "live", "record_and_live"}
            or template.get("reality_mode")
            not in {"manual", "review_on_end", "auto_confirm_outcome"}
            or template.get("child_guard_mode") not in {"none", "confirm", "block"}
        ):
            raise SeriesReconciliationError("Recurring Activity execution policy is invalid.")
        if type(template.get("placement_protected")) is not bool:
            raise SeriesReconciliationError("Recurring Activity placement policy is invalid.")
        for field in ("description", "location", "item_color_code"):
            value = template.get(field)
            if value is not None and not text_value(value, limit=2000):
                raise SeriesReconciliationError("Recurring Activity text is invalid.")
        minimum = template.get("minimum_session_duration_microseconds")
        if minimum is not None and (type(minimum) is not int or minimum <= 0):
            raise SeriesReconciliationError("Recurring Session minimum is invalid.")
        for key in ("activity_intervals", "planned_slices", "children"):
            if not isinstance(template.get(key), list) or len(template[key]) > 100:
                raise SeriesReconciliationError(f"Recurring Activity {key} is invalid.")
        if all_day and template["activity_intervals"]:
            raise SeriesReconciliationError("An all-day Activity cannot have timed intervals.")
        intervals = sorted(window(value) for value in template["activity_intervals"])
        if (
            not all_day
            and intervals
            and (
                intervals[0][0] != root_start
                or intervals[-1][1] != root_end
                or any(left[1] > right[0] for left, right in pairwise(intervals))
            )
        ):
            raise SeriesReconciliationError("Recurring Activity intervals disagree with the root.")
        for item in template["planned_slices"]:
            if not isinstance(item, dict) or not text_value(item.get("name")):
                raise SeriesReconciliationError("Recurring Session name is invalid.")
            if item.get("time_enabled") is False:
                if set(item) != {"name", "time_enabled"}:
                    raise SeriesReconciliationError("Untimed recurring Session is invalid.")
            else:
                if all_day:
                    raise SeriesReconciliationError("An all-day Session cannot have a clock.")
                window({key: item.get(key) for key in ("start_offset_minutes", "duration_minutes")})
        for child in template["children"]:
            if not isinstance(child, dict) or not text_value(child.get("title")):
                raise SeriesReconciliationError("Recurring child Activity is invalid.")
            if (
                child.get("requirement_code") not in {"required", "optional"}
                or child.get("session_capture_mode")
                not in {"disabled", "record", "live", "record_and_live"}
                or child.get("reality_mode")
                not in {"manual", "review_on_end", "auto_confirm_outcome"}
            ):
                raise SeriesReconciliationError("Recurring child policy is invalid.")
            if child.get("placement") is not None:
                if all_day:
                    raise SeriesReconciliationError(
                        "An all-day child cannot have a timed placement."
                    )
                window(child["placement"])
            planned = child.get("planned_slices")
            if not isinstance(planned, list) or len(planned) > 100:
                raise SeriesReconciliationError("Recurring child Sessions are invalid.")
            for planned_item in planned:
                if not isinstance(planned_item, dict) or not text_value(planned_item.get("name")):
                    raise SeriesReconciliationError("Recurring child Session name is invalid.")
                if all_day:
                    raise SeriesReconciliationError("An all-day child cannot have a timed Session.")
                window(
                    {
                        key: planned_item.get(key)
                        for key in ("start_offset_minutes", "duration_minutes")
                    }
                )
        if "life_area_ref" in template and template["life_area_ref"] is not None:
            try:
                UUID(str(template["life_area_ref"]))
            except (TypeError, ValueError) as exc:
                raise SeriesReconciliationError("Recurring Life Area is invalid.") from exc
    else:
        objectives(structure.get("objectives"))
        if type(structure.get("placement_protected", False)) is not bool:
            raise SeriesReconciliationError("Recurring Event placement policy is invalid.")
        participants = structure.get("expected_participants")
        if participants is not None:
            if not isinstance(participants, list) or len(participants) > 100:
                raise SeriesReconciliationError("Recurring Event participants are invalid.")
            seen: set[str] = set()
            for item in participants:
                if (
                    not isinstance(item, dict)
                    or set(item) != {"person_ref", "requirement_code"}
                    or item["requirement_code"] not in ("required", "optional")
                ):
                    raise SeriesReconciliationError("Recurring Event participant is invalid.")
                person_ref = item["person_ref"]
                if person_ref != "self":
                    try:
                        canonical = str(UUID(str(person_ref)))
                    except (TypeError, ValueError, AttributeError) as exc:
                        raise SeriesReconciliationError(
                            "Recurring Event participant is invalid."
                        ) from exc
                    if canonical != person_ref:
                        raise SeriesReconciliationError("Recurring Event participant is invalid.")
                if person_ref in seen:
                    raise SeriesReconciliationError("Recurring Event participant is invalid.")
                seen.add(person_ref)
        kind = structure.get("placement_kind")
        if kind == "timed":
            valid = (
                len(recurrence.wall_times) == 1
                and recurrence.clock_basis_code == "named_zone"
                and type(duration_minutes) is int
                and 1 <= duration_minutes <= 525_600
                and duration_days is None
            )
        elif kind == "all_day":
            valid = (
                len(recurrence.wall_times) == 0
                and recurrence.clock_basis_code == "named_zone"
                and recurrence.zone_id is not None
                and type(duration_days) is int
                and 1 <= duration_days <= 3_660
                and duration_minutes is None
            )
        else:
            valid = False
        if (
            not valid
            or (kind == "all_day" and reminder is not None)
            or structure.get("reality_mode")
            not in {"manual", "review_on_end", "auto_confirm_outcome"}
        ):
            raise SeriesReconciliationError("Recurring Event structure is invalid.")
        if "agenda_parts" not in structure or "life_area_ref" not in structure:
            raise SeriesReconciliationError("Recurring Event structure is incomplete.")
        agenda = structure["agenda_parts"]
        if (
            not isinstance(agenda, list)
            or len(agenda) > 100
            or any(not text_value(part, limit=1000) for part in agenda)
        ):
            raise SeriesReconciliationError("Recurring Event agenda is invalid.")
        area = structure.get("life_area_ref")
        if area is not None:
            try:
                UUID(str(area))
            except (TypeError, ValueError) as exc:
                raise SeriesReconciliationError("Recurring Event Life Area is invalid.") from exc


class RecurringSeriesEditApplication:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._recurrences = RecurrenceApplication(session_factory)
        self._occurrences = OccurrenceApplication(session_factory)
        self._policies = RecurringStructurePolicyApplication(session_factory)
        self._previews = RecurringStructurePreviewApplication(session_factory)
        self._inventories = OccurrenceEditInventoryApplication(session_factory)
        self._initial_routine = RoutineOccurrencePolicyApplication(session_factory)
        self._initial_event = EventOccurrencePolicyApplication(session_factory)

    async def _exclude_converted_first_on_revised_state(
        self,
        session: AsyncSession,
        *,
        self_person_ref: NativeRef,
        source_ref: UUID,
        new_state_ref: UUID,
        proposed_recurrence: CalendarRecurrence,
        effective_zone_id: str,
        operation_id: str,
        already_excluded: tuple[CalendarCoordinate, ...],
    ) -> None:
        """Keep the converted first Event represented by its original Schedule.

        A versioned Recurrence creates NEW Occurrence identities on checkpoint.
        The converted first Event is backed by a *physical* Event/Schedule,
        however, not the old Occurrence's transient material-state identity.
        Without a structural exclusion on the replacement state, a following
        edit can generate a second first-day Occurrence and a second card.

        Exclude only a candidate generated on the linked first Event's day.
        A series revised from a later boundary has no such candidate. Both
        links and exclusions are owner-scoped and updated in the same
        serializable transaction as the new recurrence policy.
        """
        seed = (
            await session.execute(
                text(
                    "SELECT first_occurrence_ref FROM "
                    "dante.get_self_event_recurring_first_by_source(:actor,:source)"
                ),
                {"actor": self_person_ref, "source": source_ref},
            )
        ).scalar_one_or_none()
        if seed is None:
            return  # Native recurring Event, without an original first Event.

        first_row = (
            (
                await session.execute(
                    text("SELECT * FROM dante.get_self_occurrence(:actor,:first)"),
                    {"actor": self_person_ref, "first": seed},
                )
            )
            .mappings()
            .one_or_none()
        )
        if first_row is None:
            raise RecurringSeriesEditConflictError(
                "Converted first Event identity is no longer available."
            )
        first_coordinate = _occurrence(first_row).coordinate
        if not isinstance(first_coordinate, CalendarCoordinate):
            raise RecurringSeriesEditConflictError(
                "Converted first Event has no calendar coordinate."
            )
        first_day = first_coordinate.generated_date
        generated = [
            candidate.coordinate
            for candidate in _calendar_candidates(
                source_ref,
                proposed_recurrence,
                first_day,
                first_day + timedelta(days=1),
                ZoneInfo(effective_zone_id),
            )
            if isinstance(candidate.coordinate, CalendarCoordinate)
            and candidate.coordinate.generated_date == first_day
        ]
        if len(generated) > 1:
            raise SeriesReconciliationError(
                "Converted first Event cannot have multiple first-day occurrences."
            )
        if not generated:
            return  # From-next or another boundary that excludes the first day.

        coordinate = generated[0]
        if any(
            protected.generated_date == coordinate.generated_date
            and protected.generated_wall_time == coordinate.generated_wall_time
            for protected in already_excluded
        ):
            return  # Protection reconciliation already excludes this coordinate.

        await self._occurrences.exclude_in_session(
            session,
            owner="event",
            self_person_ref=self_person_ref,
            source_ref=source_ref,
            governing_recurrence_state_ref=new_state_ref,
            operation_id=_child_operation(operation_id, "converted-first"),
            coordinate=coordinate,
        )

    async def _advance_converted_first_structure(
        self,
        session: AsyncSession,
        *,
        self_person_ref: NativeRef,
        source_ref: UUID,
        selected_ref: UUID,
        requested_scope: SeriesScope,
        previous_state_ref: UUID,
        new_state_ref: UUID,
    ) -> None:
        """Move the first linked Event's EFFECTIVE series structure forward.

        Keep the original first Occurrence and its physical Schedule current.
        The accepted source structure is already persisted against the new
        Recurrence state in this SERIALIZABLE transaction. The owner-scoped
        database capability binds that revision to the first physical Event
        only when the user edits it via "this_and_following".

        This is *not* a local-only Occurrence edit: inherited series structure
        must never mark the first instance as locally protected and thereby
        prevent future full-series edits.
        """
        if requested_scope != "this_and_following":
            return
        first = await session.scalar(
            text(
                "SELECT first_occurrence_ref FROM "
                "dante.get_self_event_recurring_first_by_source(:actor,:source)"
            ),
            {"actor": self_person_ref, "source": source_ref},
        )
        if first is None or UUID(str(first)) != selected_ref:
            return
        await session.execute(
            text(
                "SELECT dante.advance_self_event_recurring_first_structure("
                ":actor,:source,:first,:previous,:new_state)"
            ),
            {
                "actor": self_person_ref,
                "source": source_ref,
                "first": first,
                "previous": previous_state_ref,
                "new_state": new_state_ref,
            },
        )

    async def source(
        self, *, self_person_ref: NativeRef, selected_occurrence_ref: UUID
    ) -> RecurringSeriesSource:
        """Hydrate an editor from one current, owner-scoped source snapshot."""
        async with self._session_factory() as session, session.begin():
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            revision = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.get_self_occurrence_edit_revision(:actor,:selected)"
                        ),
                        {"actor": self_person_ref, "selected": selected_occurrence_ref},
                    )
                )
                .mappings()
                .one_or_none()
            )
            if revision is None or revision["recurrence_state_ref"] is None:
                raise RecurringSeriesEditConflictError("Recurring source is unavailable.")
            selected_row = (
                (
                    await session.execute(
                        text("SELECT * FROM dante.get_self_occurrence(:actor,:selected)"),
                        {"actor": self_person_ref, "selected": selected_occurrence_ref},
                    )
                )
                .mappings()
                .one_or_none()
            )
            if (
                selected_row is None
                or selected_row["origin_code"] != "recurrence_generated"
                or selected_row["generated_date"] is None
            ):
                raise RecurringSeriesEditConflictError("Selected calendar instance is unavailable.")
            source_ref = UUID(str(revision["source_native_ref"]))
            routine = (
                (
                    await session.execute(
                        text(
                            "SELECT title,life_area_ref FROM dante.list_self_routines(:actor) "
                            "WHERE routine_ref=:source"
                        ),
                        {"actor": self_person_ref, "source": source_ref},
                    )
                )
                .mappings()
                .one_or_none()
            )
            owner: SeriesOwner = "routine" if routine is not None else "event"
            recurrence_query = (
                text("SELECT * FROM dante.get_self_routine_recurrence(:actor,:source)")
                if owner == "routine"
                else text("SELECT * FROM dante.get_self_event_recurrence(:actor,:source)")
            )
            row = (
                (
                    await session.execute(
                        recurrence_query,
                        {"actor": self_person_ref, "source": source_ref},
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                raise RecurringSeriesEditConflictError("Recurring source is unavailable.")
            recurrence_view = _view(row)
            if recurrence_view.material_state_ref != revision[
                "recurrence_state_ref"
            ] or not isinstance(recurrence_view.recurrence, CalendarRecurrence):
                raise RecurringSeriesEditConflictError("Recurring source changed. Reload Edit.")
            structure = await self._policies.get_snapshot_in_session(
                session,
                self_person_ref=self_person_ref,
                owner=owner,
                source_ref=source_ref,
                recurrence_state_ref=recurrence_view.material_state_ref,
            )
            if owner == "routine":
                if routine is None:
                    raise RecurringSeriesEditConflictError("Activity source is unavailable.")
                initial = await self._initial_routine.get_in_session(
                    session, self_person_ref=self_person_ref, routine_ref=source_ref
                )
                if initial is None or not initial.activity_template:
                    raise RecurringSeriesEditConflictError(
                        "Activity source has no complete template."
                    )
                structure = structure or {
                    "version": 1,
                    "duration_minutes": initial.duration_minutes,
                    "reminder_lead_minutes": initial.reminder_lead_minutes,
                    "activity_template": {
                        **initial.activity_template,
                        "life_area_ref": (
                            str(routine["life_area_ref"])
                            if routine["life_area_ref"] is not None
                            else None
                        ),
                    },
                }
                title = str(routine["title"])
                template_description = structure["activity_template"]
                if not isinstance(template_description, dict):
                    raise RecurringSeriesEditConflictError("Activity template is invalid.")
                description = template_description.get("description")
                location = template_description.get("location")
                color_code = template_description.get("item_color_code")
            else:
                initial_event = await self._initial_event.get_in_session(
                    session, self_person_ref=self_person_ref, event_ref=source_ref
                )
                event = await _read_event_in_session(
                    session, self_person_ref=self_person_ref, event_ref=NativeRef(source_ref)
                )
                if initial_event is None or event is None:
                    raise RecurringSeriesEditConflictError("Event source is unavailable.")
                structure = structure or {
                    "version": 1,
                    "placement_kind": initial_event.placement_kind,
                    "duration_minutes": initial_event.duration_minutes,
                    "duration_days": initial_event.duration_days,
                    "reminder_lead_minutes": initial_event.reminder_lead_minutes,
                    "reality_mode": initial_event.reality_mode,
                    "objectives": list(initial_event.objectives),
                    "placement_protected": initial_event.placement_protected,
                }
                structure = {
                    **structure,
                    "placement_protected": structure.get(
                        "placement_protected", initial_event.placement_protected
                    ),
                    "agenda_parts": structure.get("agenda_parts", list(event.agenda_parts)),
                    "life_area_ref": structure.get(
                        "life_area_ref", str(event.life_area_ref) if event.life_area_ref else None
                    ),
                }
                if "expected_participants" not in structure:
                    participants = (
                        (
                            await session.execute(
                                text(
                                    "SELECT participant_person_ref,requirement_code "
                                    "FROM dante.list_self_event_expected_participation(:actor,:event)"
                                ),
                                {"actor": self_person_ref, "event": source_ref},
                            )
                        )
                        .mappings()
                        .all()
                    )
                    structure["expected_participants"] = [
                        {
                            "person_ref": (
                                "self"
                                if item["participant_person_ref"] == self_person_ref
                                else str(item["participant_person_ref"])
                            ),
                            "requirement_code": item["requirement_code"],
                        }
                        for item in participants
                        if item["requirement_code"] is not None
                    ]
                title = event.title
                description = event.description
                location = event.location
                color_code = event.color_code
            _validate_structure(owner, recurrence_view.recurrence, structure)
            remaining_inclusive, remaining_exclusive = _remaining_expected_calendar_counts(
                recurrence_view.recurrence, selected_row["generated_date"]
            )
            return RecurringSeriesSource(
                source_ref=source_ref,
                owner=owner,
                edit_revision=int(revision["edit_revision"]),
                recurrence_state_ref=recurrence_view.material_state_ref,
                recurrence=recurrence_view.recurrence,
                structure_snapshot=structure,
                title=title,
                selected_date=selected_row["generated_date"],
                description=description if isinstance(description, str) else None,
                location=location if isinstance(location, str) else None,
                color_code=color_code if isinstance(color_code, str) else None,
                remaining_including_selected=remaining_inclusive,
                remaining_after_selected=remaining_exclusive,
            )

    async def preview(
        self,
        *,
        self_person_ref: NativeRef,
        selected_occurrence_ref: UUID,
        requested_scope: SeriesScope,
        expected_revision: int,
        expected_state_ref: UUID,
        effective_zone_id: str,
        proposed_recurrence: CalendarRecurrence,
        proposed_structure: dict[str, object],
        worlds: WorldChange | None = None,
        world_account: UUID | None = None,
        profile_patch: dict[str, str | None] | None = None,
    ) -> RecurringSeriesPrepared:
        async with self._session_factory() as session, session.begin():
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            return await self.prepare_in_session(
                session,
                self_person_ref=self_person_ref,
                selected_occurrence_ref=selected_occurrence_ref,
                requested_scope=requested_scope,
                expected_revision=expected_revision,
                expected_state_ref=expected_state_ref,
                effective_zone_id=effective_zone_id,
                proposed_recurrence=proposed_recurrence,
                proposed_structure=proposed_structure,
                worlds=worlds,
                world_account=world_account,
                profile_patch=profile_patch,
            )

    async def accept(
        self,
        *,
        self_person_ref: NativeRef,
        selected_occurrence_ref: UUID,
        requested_scope: SeriesScope,
        expected_revision: int,
        expected_state_ref: UUID,
        effective_zone_id: str,
        proposed_recurrence: CalendarRecurrence,
        proposed_structure: dict[str, object],
        worlds: WorldChange | None = None,
        world_account: UUID | None = None,
        profile_patch: dict[str, str | None] | None,
        expected_fingerprint: str,
        operation_id: str,
    ) -> RecurringSeriesAccepted:
        """Retry only serialization aborts, re-running the complete CAS command.

        A SERIALIZABLE abort rolls back even the newly created Life Area.
        The new transaction re-checks the preview fingerprint, source revision,
        selected protection, occurrence inventory and idempotency receipt. An
        actual stale edit must still fail; it is not eligible for retry.
        """
        for attempt in range(_MAX_SERIALIZATION_ATTEMPTS):
            try:
                return await self._accept_once(
                    self_person_ref=self_person_ref,
                    selected_occurrence_ref=selected_occurrence_ref,
                    requested_scope=requested_scope,
                    expected_revision=expected_revision,
                    expected_state_ref=expected_state_ref,
                    effective_zone_id=effective_zone_id,
                    proposed_recurrence=proposed_recurrence,
                    proposed_structure=proposed_structure,
                    worlds=worlds,
                    world_account=world_account,
                    profile_patch=profile_patch,
                    expected_fingerprint=expected_fingerprint,
                    operation_id=operation_id,
                )
            except (
                SQLAlchemyError,
                RecurrencePersistenceError,
                RecurringStructurePolicyError,
                RecurringSeriesEditConflictError,
            ) as exc:
                if not _is_serialization_failure(exc):
                    raise
                if attempt + 1 == _MAX_SERIALIZATION_ATTEMPTS:
                    raise RecurringSeriesEditConflictError(
                        "Could not serialize recurring-series acceptance after bounded retries."
                    ) from exc
                await asyncio.sleep(_SERIALIZATION_RETRY_DELAY_SECONDS * (2**attempt))
        raise AssertionError("Unreachable retry state.")

    async def _accept_once(
        self,
        *,
        self_person_ref: NativeRef,
        selected_occurrence_ref: UUID,
        requested_scope: SeriesScope,
        expected_revision: int,
        expected_state_ref: UUID,
        effective_zone_id: str,
        proposed_recurrence: CalendarRecurrence,
        proposed_structure: dict[str, object],
        worlds: WorldChange | None = None,
        world_account: UUID | None = None,
        profile_patch: dict[str, str | None] | None,
        expected_fingerprint: str,
        operation_id: str,
    ) -> RecurringSeriesAccepted:
        """One SERIALIZABLE attempt, with a fresh transaction and full CAS."""
        request_hash = _request_hash(
            self_person_ref=self_person_ref,
            selected_occurrence_ref=selected_occurrence_ref,
            requested_scope=requested_scope,
            expected_revision=expected_revision,
            expected_state_ref=expected_state_ref,
            effective_zone_id=effective_zone_id,
            proposed_recurrence=proposed_recurrence,
            proposed_structure=proposed_structure,
            worlds=worlds,
            profile_patch=profile_patch,
        )
        failure_stage = "operation_lookup"
        try:
            async with self._session_factory() as session, session.begin():
                await session.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
                prior = (
                    (
                        await session.execute(
                            text(
                                "SELECT * FROM dante.get_self_recurring_structure_policy_operation("
                                ":actor,:operation)"
                            ),
                            {"actor": self_person_ref, "operation": operation_id},
                        )
                    )
                    .mappings()
                    .one_or_none()
                )
                if prior is not None:
                    if (
                        prior["request_hash"] != request_hash
                        or prior["preview_fingerprint"] != expected_fingerprint
                        or prior["previous_state_ref"] != expected_state_ref
                    ):
                        raise RecurringSeriesEditConflictError("Operation id was reused.")
                    # Preserve the owner-scoped identity on idempotent replay.
                    # Do not infer a preserved instance from count differences.
                    replay_first = (
                        await session.scalar(
                            text(
                                "SELECT first_occurrence_ref FROM "
                                "dante.get_self_event_recurring_first_by_source(:actor,:source)"
                            ),
                            {"actor": self_person_ref, "source": prior["source_native_ref"]},
                        )
                        if requested_scope == "this_and_following"
                        else None
                    )
                    return RecurringSeriesAccepted(
                        source_ref=prior["source_native_ref"],
                        recurrence_state_ref=prior["recurrence_state_ref"],
                        superseded_count=prior["superseded_count"],
                        protected_count=prior["protected_count"],
                        preserved_occurrence_ref=(
                            replay_first if replay_first == selected_occurrence_ref else None
                        ),
                        replayed=True,
                    )
                failure_stage = "prepare"
                prepared = await self.prepare_in_session(
                    session,
                    self_person_ref=self_person_ref,
                    selected_occurrence_ref=selected_occurrence_ref,
                    requested_scope=requested_scope,
                    expected_revision=expected_revision,
                    expected_state_ref=expected_state_ref,
                    effective_zone_id=effective_zone_id,
                    proposed_recurrence=proposed_recurrence,
                    proposed_structure=proposed_structure,
                    worlds=worlds,
                    world_account=world_account,
                    profile_patch=profile_patch,
                )
                if prepared.fingerprint != expected_fingerprint:
                    raise RecurringSeriesEditConflictError(
                        "Series preview changed before acceptance."
                    )
                # The preview and operation hash cover the original area intent.
                # Resolve that intent only after CAS admission, then persist the
                # normalized structure (never the authoring-only intent fields).
                persisted_structure = deepcopy(proposed_structure)
                new_area = persisted_structure.pop("new_life_area", None)
                color_change = persisted_structure.pop("area_color_change", None)
                if isinstance(new_area, dict):
                    failure_stage = "life_area_create"
                    area_ref = await create_life_area_in_session(
                        session,
                        actor=self_person_ref,
                        operation_id=_child_operation(operation_id, "life-area"),
                        name=cast(str, new_area["name"]),
                        color_code=cast(str, new_area["color_code"]),
                    )
                    if prepared.owner == "routine":
                        template = cast(dict[str, object], persisted_structure["activity_template"])
                        template["life_area_ref"] = str(area_ref)
                        template["item_color_code"] = None
                    else:
                        persisted_structure["life_area_ref"] = str(area_ref)
                elif isinstance(color_change, dict):
                    await change_life_area_color_in_session(
                        session,
                        actor=self_person_ref,
                        operation_id=_child_operation(operation_id, "life-area-color"),
                        life_area_ref=UUID(cast(str, color_change["life_area_ref"])),
                        expected_revision=cast(int, color_change["expected_revision"]),
                        color_code=cast(str, color_change["color_code"]),
                    )
                if profile_patch:
                    failure_stage = "profile_patch_accept"
                    await session.execute(
                        text(
                            "SELECT * FROM dante.accept_self_occurrence_profile_edit_previewed("
                            ":actor,:selected,:operation,:revision,:state,:scope,:zone,"
                            "CAST(:patch AS jsonb),:fingerprint)"
                        ),
                        {
                            "actor": self_person_ref,
                            "selected": selected_occurrence_ref,
                            "operation": _child_operation(operation_id, "profile"),
                            "revision": expected_revision,
                            "state": expected_state_ref,
                            "scope": requested_scope,
                            "zone": effective_zone_id,
                            "patch": json.dumps(profile_patch, sort_keys=True),
                            "fingerprint": prepared.source_fingerprint,
                        },
                    )
                failure_stage = "recurrence_replace"
                replacement = await self._recurrences.replace_in_session(
                    session,
                    owner=prepared.owner,
                    self_person_ref=self_person_ref,
                    owner_ref=prepared.source_ref,
                    operation_id=_child_operation(operation_id, "recurrence"),
                    expected_material_state_ref=expected_state_ref,
                    recurrence=prepared.replacement_recurrence,
                )
                new_state = replacement.recurrence.material_state_ref
                if world_account is not None:
                    await WorldLinks(session, world_account, self_person_ref).inherit(
                        prepared.owner, expected_state_ref, new_state, worlds
                    )
                # A converted original Event is a physical FIRST instance of
                # the series (same ownership model as a linked Activity). It
                # must remain the current Occurrence across source revisions:
                # superseding it makes "Solo questa" impossible afterward.
                failure_stage = "event_first_lookup"
                first_event_ref = (
                    await session.scalar(
                        text(
                            "SELECT first_occurrence_ref FROM "
                            "dante.get_self_event_recurring_first_by_source(:actor,:source)"
                        ),
                        {"actor": self_person_ref, "source": prepared.source_ref},
                    )
                    if prepared.owner == "event"
                    else None
                )
                failure_stage = "supersede_clean"
                superseded_count = 0
                preserved_first_ref: UUID | None = None
                for index, ref in enumerate(prepared.scope.target_occurrence_refs):
                    if first_event_ref is not None and ref == first_event_ref:
                        if (
                            requested_scope != "this_and_following"
                            or ref != selected_occurrence_ref
                        ):
                            raise RecurringSeriesEditConflictError(
                                "Converted first Event has an invalid preservation scope."
                            )
                        preserved_first_ref = ref
                        continue
                    await self._policies.supersede_clean_in_session(
                        session,
                        self_person_ref=self_person_ref,
                        occurrence_ref=ref,
                        source_ref=prepared.source_ref,
                        replacement_state_ref=new_state,
                        operation_id=_child_operation(operation_id, f"supersede:{index}"),
                        effective_zone_id=effective_zone_id,
                    )
                    superseded_count += 1
                failure_stage = "exclude_protected"
                for index, coordinate in enumerate(
                    prepared.reconciliation.protected_matching_coordinates
                ):
                    await self._occurrences.exclude_in_session(
                        session,
                        owner=prepared.owner,
                        self_person_ref=self_person_ref,
                        source_ref=prepared.source_ref,
                        governing_recurrence_state_ref=new_state,
                        operation_id=_child_operation(operation_id, f"exception:{index}"),
                        coordinate=coordinate,
                    )
                if prepared.owner == "event":
                    failure_stage = "exclude_converted_first"
                    await self._exclude_converted_first_on_revised_state(
                        session,
                        self_person_ref=self_person_ref,
                        source_ref=prepared.source_ref,
                        new_state_ref=new_state,
                        proposed_recurrence=prepared.replacement_recurrence,
                        effective_zone_id=effective_zone_id,
                        operation_id=operation_id,
                        already_excluded=(prepared.reconciliation.protected_matching_coordinates),
                    )
                failure_stage = "persist_structure"
                await self._policies.replace_in_session(
                    session,
                    self_person_ref=self_person_ref,
                    owner=prepared.owner,
                    source_ref=prepared.source_ref,
                    previous_state_ref=expected_state_ref,
                    recurrence_state_ref=new_state,
                    operation_id=operation_id,
                    structure_snapshot=persisted_structure,
                    request_hash=request_hash,
                    preview_fingerprint=expected_fingerprint,
                    superseded_count=superseded_count,
                    protected_count=len(prepared.scope.protected_future_occurrence_refs),
                )
                if prepared.owner == "event":
                    failure_stage = "advance_converted_first"
                    await self._advance_converted_first_structure(
                        session,
                        self_person_ref=self_person_ref,
                        source_ref=prepared.source_ref,
                        selected_ref=selected_occurrence_ref,
                        requested_scope=requested_scope,
                        previous_state_ref=expected_state_ref,
                        new_state_ref=new_state,
                    )
                failure_stage = "transaction_commit"
                return RecurringSeriesAccepted(
                    source_ref=prepared.source_ref,
                    recurrence_state_ref=new_state,
                    superseded_count=superseded_count,
                    protected_count=len(prepared.scope.protected_future_occurrence_refs),
                    preserved_occurrence_ref=preserved_first_ref,
                )
        except SQLAlchemyError as exc:
            # Keep SQL and bound values private. Emit only stable coordinates
            # so a failing real-stack journey identifies the violated DB
            # invariant instead of losing its cause behind a generic 409.
            origin = getattr(exc, "orig", None)
            diagnostic = getattr(origin, "diag", None)
            log_event(
                _LOGGER,
                logging.WARNING if _is_serialization_failure(exc) else logging.ERROR,
                "temporal.recurring_series.accept_sql_failure",
                fields={
                    "failure_stage": failure_stage,
                    "sqlstate": getattr(origin, "sqlstate", None) or "unknown",
                    "error_code": getattr(diagnostic, "constraint_name", None) or "unknown",
                    "subject_kind": "recurring_series",
                    "error_category": "database",
                },
                exception=exc,
            )
            if _is_serialization_failure(exc):
                raise  # Caller retries only after the session context rolled back.
            raise RecurringSeriesEditConflictError("Series changed during acceptance.") from exc

    async def prepare_in_session(
        self,
        session: AsyncSession,
        *,
        self_person_ref: NativeRef,
        selected_occurrence_ref: UUID,
        requested_scope: SeriesScope,
        expected_revision: int,
        expected_state_ref: UUID,
        effective_zone_id: str,
        proposed_recurrence: CalendarRecurrence,
        proposed_structure: dict[str, object],
        worlds: WorldChange | None = None,
        world_account: UUID | None = None,
        profile_patch: dict[str, str | None] | None = None,
    ) -> RecurringSeriesPrepared:
        """Re-read every materialized source instance under one admission lock.

        The caller opens a transaction and repeats this preparation on accept.
        It must retain the same session until all canonical writes commit.
        """
        selected_row = (
            (
                await session.execute(
                    text("SELECT * FROM dante.get_self_occurrence(:actor,:selected)"),
                    {"actor": self_person_ref, "selected": selected_occurrence_ref},
                )
            )
            .mappings()
            .one_or_none()
        )
        if selected_row is None:
            raise RecurringSeriesEditConflictError("Selected instance is no longer available.")
        selected = _occurrence(selected_row)
        source_ref = selected.source_native_ref
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
            {"key": f"dante:recurrence-materialization:{source_ref}"},
        )
        await lock_roots(session, self_person_ref)
        routine_owned = await session.scalar(
            text(
                "SELECT EXISTS(SELECT 1 FROM dante.list_self_routines(:actor) "
                "WHERE routine_ref=:source)"
            ),
            {"actor": self_person_ref, "source": source_ref},
        )
        owner: SeriesOwner = "routine" if routine_owned else "event"
        _validate_structure(
            owner,
            proposed_recurrence,
            proposed_structure,
            strict_objective_ranges=True,
        )
        # An assigned area is always self-owned. An appearance edit also
        # performs a preview-time CAS against its current revision.
        template_area = (
            cast(dict[str, object], proposed_structure["activity_template"])
            if owner == "routine"
            else proposed_structure
        )
        assigned_area = template_area.get("life_area_ref")
        if assigned_area is not None:
            area_row = (
                (
                    await session.execute(
                        text(
                            "SELECT revision,archived FROM dante.list_self_life_areas(:actor) "
                            "WHERE life_area_ref=:area"
                        ),
                        {"actor": self_person_ref, "area": UUID(str(assigned_area))},
                    )
                )
                .mappings()
                .one_or_none()
            )
            if area_row is None:
                raise SeriesReconciliationError("Recurring Life Area is unavailable.")
            appearance = proposed_structure.get("area_color_change")
            if isinstance(appearance, dict) and (
                int(area_row["revision"]) != appearance["expected_revision"]
                or bool(area_row["archived"])
            ):
                raise RecurringSeriesEditConflictError("Life Area changed before series preview.")
        if owner == "event" and "expected_participants" in proposed_structure:
            owned_people = {
                str(row[0])
                for row in (
                    await session.execute(
                        text("SELECT person_ref FROM dante.list_self_person_referents(:actor)"),
                        {"actor": self_person_ref},
                    )
                ).all()
            }
            owned_people.add("self")
            if any(
                item["person_ref"] not in owned_people
                for item in cast(list[dict[str, str]], proposed_structure["expected_participants"])
            ):
                raise SeriesReconciliationError("Recurring Event participant is unavailable.")
        try:
            inventory = await self._inventories.read_in_session(
                session,
                self_person_ref=self_person_ref,
                selected_occurrence_ref=selected_occurrence_ref,
            )
        except OccurrenceSourceNotFoundError as exc:
            # An owned historical row can still exist after another acceptance
            # superseded it. The current edit inventory excludes that row.
            raise RecurringSeriesEditConflictError(
                "Selected instance is no longer available."
            ) from exc
        by_ref: dict[UUID, CalendarCoordinate] = {}
        for item in inventory.occurrences:
            if item.origin_code != "recurrence_generated":
                continue
            if not isinstance(item.coordinate, CalendarCoordinate):
                raise SeriesReconciliationError("Only calendar series can use this editor.")
            by_ref[item.occurrence_ref] = item.coordinate
        if not by_ref:
            raise SeriesReconciliationError("No generated calendar instances are available.")
        selected_coordinate = by_ref.get(selected_occurrence_ref)
        if selected_coordinate is None:
            raise RecurringSeriesEditConflictError("Selected instance has no calendar coordinate.")
        if proposed_recurrence.effective_from < selected_coordinate.generated_date:
            raise SeriesReconciliationError("Revised cadence begins before the selected boundary.")
        if (
            requested_scope == "from_next"
            and proposed_recurrence.effective_from <= selected_coordinate.generated_date
        ):
            raise SeriesReconciliationError("From-next cadence must begin after the selected day.")
        replacement = (
            _future_series_suffix(
                proposed_recurrence,
                captured_at=inventory.captured_at,
                effective_zone_id=effective_zone_id,
            )
            if requested_scope == "from_next"
            else proposed_recurrence
        )
        earliest = min(item.generated_date for item in by_ref.values())
        latest = max(item.generated_date for item in by_ref.values())
        try:
            window = SeriesReconciliationWindow(earliest, latest + timedelta(days=1))
        except OverflowError as exc:
            raise SeriesReconciliationError(
                "Materialized horizon exceeds calendar bounds."
            ) from exc
        preview = await self._previews.preview_in_session(
            session,
            self_person_ref=self_person_ref,
            selected_occurrence_ref=selected_occurrence_ref,
            scope_code=requested_scope,
            proposed_recurrence=replacement,
            window=window,
            effective_zone_id=effective_zone_id,
        )
        if (
            preview.source_native_ref != source_ref
            or preview.profile_edit_revision != expected_revision
            or preview.recurrence_state_ref != expected_state_ref
        ):
            raise RecurringSeriesEditConflictError("Series preview has changed.")
        protected_detail: tuple[tuple[UUID, ProtectionReason, datetime], ...] = tuple(
            (
                UUID(str(entry["occurrence_ref"])),
                _protection_reason(str(entry["reason"])),
                datetime.fromisoformat(str(entry["expected_at"])),
            )
            for entry in preview.protected_occurrences
        )
        protected = tuple((ref, reason) for ref, reason, _ in protected_detail)
        scope = preview.scope_plan
        if set(scope.target_occurrence_refs) & set(scope.protected_future_occurrence_refs):
            raise RecurringSeriesEditConflictError("Future target and exception sets overlap.")
        reconciliation = preview.reconciliation
        intent = {
            "source": str(source_ref),
            "selected": str(selected_occurrence_ref),
            "scope": requested_scope,
            "source_fingerprint": preview.source_preview_fingerprint,
            "structural_fingerprint": preview.proposed_preview_fingerprint,
            "recurrence": asdict(proposed_recurrence),
            "structure": proposed_structure,
            **({"worlds": worlds.model_dump(mode="json")} if worlds is not None else {}),
            "profile_patch": profile_patch,
            "reconciled_targets": [str(ref) for ref in scope.target_occurrence_refs],
            "protected": [(str(ref), reason) for ref, reason in protected],
        }
        fingerprint = hashlib.sha256(
            json.dumps(intent, sort_keys=True, default=str, separators=(",", ":")).encode()
        ).hexdigest()
        return RecurringSeriesPrepared(
            source_ref=source_ref,
            owner=owner,
            selected_ref=selected_occurrence_ref,
            prior_state_ref=expected_state_ref,
            replacement_recurrence=replacement,
            scope=scope,
            reconciliation=reconciliation,
            materialized_window=window,
            fingerprint=fingerprint,
            source_fingerprint=preview.source_preview_fingerprint,
            protected_occurrences=protected_detail,
        )
