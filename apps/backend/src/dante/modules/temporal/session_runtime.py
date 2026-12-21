"""B08 Session runtime over the existing immutable timing substrate."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.exc import DBAPIError, IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.platform.database.references import (
    MaterialStateRef,
    NativeRef,
    ScopedRecordRef,
    new_material_state_ref,
    new_native_ref,
)

from .session_recording_deletion import (
    SessionRecordingDeletions,
    apply_recording_deletions,
    deletion_intent,
)

SubjectKind = Literal["activity", "occurrence"]


class SessionInputError(ValueError):
    """The Session command is outside the B08 contract."""


class SessionCaptureDisabledError(RuntimeError):
    """The Activity has no accepted policy admitting a live Session Start."""


class SessionNotFoundError(LookupError):
    """The Session subject is outside the authenticated self scope."""


class SessionOperationReuseError(RuntimeError):
    """One Session operation id was reused for a different intent."""


class SessionEndConflictError(RuntimeError):
    """The expected current timing state cannot be ended."""


class SessionPauseConflictError(RuntimeError):
    """The Session is already paused or its state is stale."""


class SessionResumeConflictError(RuntimeError):
    """The Session is not paused or its state is stale."""


class SessionEditorConflictError(RuntimeError):
    """A concluded Session cannot be recorded or corrected with stale facts."""


class SessionPersistenceError(RuntimeError):
    """Canonical Session persistence could not complete safely."""


@dataclass(frozen=True, slots=True)
class SessionEditorWrite:
    """One factual Session edit inside an atomic Activity recording group."""

    operation_id: str
    planned_schedule_ref: ScopedRecordRef | None
    session_ref: NativeRef | None
    expected_material_state_ref: MaterialStateRef | None
    started_at: datetime
    ended_at: datetime
    pause_ranges: tuple[tuple[datetime, datetime], ...]


@dataclass(frozen=True, slots=True)
class SessionDurationEvaluation:
    """Current direct Activity rule evaluated against this Session's active time."""

    constraint_ref: ScopedRecordRef
    material_state_ref: MaterialStateRef
    minimum_duration_microseconds: int
    strength: Literal["soft"]
    evaluation: Literal["pending", "satisfied", "violated"]


@dataclass(frozen=True, slots=True)
class SessionView:
    """Authoritative Session projection derived from canonical timing facts."""

    session_ref: NativeRef
    subject_native_ref: NativeRef
    timing_material_state_ref: MaterialStateRef
    started_at: datetime
    ended_at: datetime | None
    planned_schedule_ref: ScopedRecordRef | None = None
    replayed: bool = False
    paused: bool = False
    evaluated_at: datetime | None = None
    elapsed_seconds: float = 0.0
    paused_seconds: float = 0.0
    active_seconds: float = 0.0
    duration_evaluations: tuple[SessionDurationEvaluation, ...] = ()

    @property
    def open(self) -> bool:
        return self.ended_at is None


def _normalize_operation_id(value: str) -> str:
    normalized = value.strip()
    if not normalized or len(normalized) > 200:
        raise SessionInputError("Session operation id must contain 1 to 200 characters.")
    return normalized


def _fingerprint(payload: dict[str, str]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _constraint_name(exc: BaseException) -> str | None:
    diagnostic = getattr(getattr(exc, "orig", None), "diag", None)
    value = getattr(diagnostic, "constraint_name", None)
    return value if isinstance(value, str) else None


def _view(row: RowMapping, *, replayed: bool) -> SessionView:
    ended = row["ended_at"]
    return SessionView(
        session_ref=NativeRef(UUID(str(row["session_ref"]))),
        subject_native_ref=NativeRef(UUID(str(row["subject_native_ref"]))),
        timing_material_state_ref=MaterialStateRef(UUID(str(row["timing_material_state_ref"]))),
        started_at=row["started_at"],
        ended_at=ended if isinstance(ended, datetime) else None,
        replayed=replayed,
    )


class SessionApplication:
    """Self-scoped immutable Session transitions and fact-derived runtime reads."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def start(
        self,
        *,
        self_person_ref: NativeRef,
        operation_id: str,
        subject_kind: SubjectKind,
        subject_native_ref: NativeRef,
    ) -> SessionView:
        if subject_kind not in {"activity", "occurrence"}:
            raise SessionInputError("Session subjects are Activity and Occurrence only.")
        normalized = _normalize_operation_id(operation_id)
        fingerprint = _fingerprint(
            {
                "version": "1",
                "command": "start",
                "subject_kind": subject_kind,
                "subject_native_ref": str(subject_native_ref),
            }
        )
        view = await self._call(
            """
            SELECT session_ref, subject_native_ref, timing_material_state_ref,
                   started_at, ended_at, replayed
              FROM dante.start_self_session(
                :actor, :operation_id, :fingerprint, :session_ref, :state_ref,
                :subject_kind, :subject
              )
            """,
            {
                "actor": self_person_ref,
                "operation_id": normalized,
                "fingerprint": fingerprint,
                "session_ref": new_native_ref(),
                "state_ref": new_material_state_ref(),
                "subject_kind": subject_kind,
                "subject": subject_native_ref,
            },
        )
        return await self._hydrate(self_person_ref, view)

    async def start_planned(
        self,
        *,
        self_person_ref: NativeRef,
        operation_id: str,
        activity_ref: NativeRef,
        schedule_ref: ScopedRecordRef,
    ) -> SessionView:
        normalized = _normalize_operation_id(operation_id)
        fingerprint = _fingerprint(
            {
                "version": "1",
                "command": "start_planned",
                "activity_ref": str(activity_ref),
                "schedule_ref": str(schedule_ref),
            }
        )
        view = await self._call(
            """
            SELECT session_ref, subject_native_ref, timing_material_state_ref,
                   started_at, ended_at, replayed
              FROM dante.start_self_planned_activity_session(
                :actor, :operation_id, :fingerprint, :session_ref, :state_ref,
                :activity_ref, :schedule_ref
              )
            """,
            {
                "actor": self_person_ref,
                "operation_id": normalized,
                "fingerprint": fingerprint,
                "session_ref": new_native_ref(),
                "state_ref": new_material_state_ref(),
                "activity_ref": activity_ref,
                "schedule_ref": schedule_ref,
            },
        )
        return await self._hydrate(self_person_ref, view)

    async def record_manual(
        self,
        *,
        self_person_ref: NativeRef,
        operation_id: str,
        activity_ref: NativeRef,
        started_at: datetime,
        ended_at: datetime,
    ) -> SessionView:
        normalized = _normalize_operation_id(operation_id)
        if (
            started_at.tzinfo is None
            or ended_at.tzinfo is None
            or started_at >= ended_at
            or ended_at > datetime.now(UTC)
        ):
            raise SessionInputError("Manual Session requires a past, ordered absolute interval.")
        fingerprint = _fingerprint(
            {
                "version": "1",
                "command": "record_manual",
                "activity_ref": str(activity_ref),
                "started_at": started_at.astimezone(UTC).isoformat(),
                "ended_at": ended_at.astimezone(UTC).isoformat(),
            }
        )
        view = await self._call(
            """
            SELECT session_ref, subject_native_ref, timing_material_state_ref,
                   started_at, ended_at, replayed
              FROM dante.record_self_activity_session(
                :actor, :operation_id, :fingerprint, :session_ref, :state_ref,
                :activity_ref, :started_at, :ended_at
              )
            """,
            {
                "actor": self_person_ref,
                "operation_id": normalized,
                "fingerprint": fingerprint,
                "session_ref": new_native_ref(),
                "state_ref": new_material_state_ref(),
                "activity_ref": activity_ref,
                "started_at": started_at,
                "ended_at": ended_at,
            },
        )
        return await self._hydrate(self_person_ref, view)

    async def write_editor(
        self,
        *,
        self_person_ref: NativeRef,
        operation_id: str,
        activity_ref: NativeRef,
        planned_schedule_ref: ScopedRecordRef | None,
        session_ref: NativeRef | None,
        expected_material_state_ref: MaterialStateRef | None,
        started_at: datetime,
        ended_at: datetime,
        pause_ranges: Sequence[tuple[datetime, datetime]],
    ) -> SessionView:
        """Record or version a concluded attempt, preserving its Session identity."""
        if (
            started_at.tzinfo is None
            or ended_at.tzinfo is None
            or started_at >= ended_at
            or ended_at > datetime.now(UTC)
            or (session_ref is None) != (expected_material_state_ref is None)
        ):
            raise SessionInputError("Inserisci un intervallo concluso e valido.")
        if len(pause_ranges) > 99:
            raise SessionInputError("Sono ammessi al massimo 100 intervalli attivi.")
        previous = started_at
        for pause_start, pause_end in sorted(pause_ranges):
            if (
                pause_start.tzinfo is None
                or pause_end.tzinfo is None
                or pause_start <= previous
                or pause_start >= pause_end
                or pause_end > ended_at
            ):
                raise SessionInputError("Le pause devono essere ordinate e interne alla Sessione.")
            previous = pause_end
        normalized_pauses = [
            {
                "started_at": start.astimezone(UTC).isoformat(),
                "ended_at": end.astimezone(UTC).isoformat(),
            }
            for start, end in sorted(pause_ranges)
        ]
        identity = session_ref or new_native_ref()
        resulting_state = new_material_state_ref()
        normalized = _normalize_operation_id(operation_id)
        fingerprint = _fingerprint(
            {
                "version": "1",
                "command": "session_editor",
                "activity_ref": str(activity_ref),
                "planned_schedule_ref": str(planned_schedule_ref),
                "session_ref": str(session_ref),
                "expected_material_state_ref": str(expected_material_state_ref),
                "started_at": started_at.astimezone(UTC).isoformat(),
                "ended_at": ended_at.astimezone(UTC).isoformat(),
                "pause_ranges": json.dumps(normalized_pauses, sort_keys=True),
            }
        )
        view = await self._call(
            """SELECT session_ref,subject_native_ref,timing_material_state_ref,
                      started_at,ended_at,replayed
                 FROM dante.write_self_activity_session_editor(
                     :actor,:operation_id,:fingerprint,:activity,:planned,:session,
                     :expected_state,:result_state,:started_at,:ended_at,CAST(:pauses AS jsonb)
                 )""",
            {
                "actor": self_person_ref,
                "operation_id": normalized,
                "fingerprint": fingerprint,
                "activity": activity_ref,
                "planned": planned_schedule_ref,
                "session": identity,
                "expected_state": expected_material_state_ref,
                "result_state": resulting_state,
                "started_at": started_at,
                "ended_at": ended_at,
                "pauses": json.dumps(normalized_pauses),
            },
        )
        return await self._hydrate(self_person_ref, view)

    async def write_editor_batch(
        self,
        *,
        self_person_ref: NativeRef,
        activity_ref: NativeRef,
        commands: Sequence[SessionEditorWrite],
        not_performed: Sequence[ScopedRecordRef | None] = (),
        reopen_not_performed: Sequence[ScopedRecordRef | None] = (),
        outcome_operation_id: str | None = None,
        deletions: SessionRecordingDeletions | None = None,
        joined_serializable: bool = False,
    ) -> tuple[SessionView, ...]:
        """Apply all intended factual edits in one PostgreSQL transaction.

        A child can be recorded in this request only after its real main
        recording has been written. If any command fails, the whole
        transaction—including already inserted main attempts—is rolled back.
        """
        if (
            (not commands and not not_performed and not reopen_not_performed and deletions is None)
            or len(commands) + len(not_performed) > 101
            or len(reopen_not_performed) > 101
        ):
            raise SessionInputError("Inserisci da 1 a 101 registrazioni.")
        if deletions is not None:
            if not outcome_operation_id:
                raise SessionInputError("Le eliminazioni richiedono un identificativo operazione.")
            if set(deletions.session_refs).intersection(
                command.session_ref for command in commands
            ):
                raise SessionInputError(
                    "Una registrazione eliminata non può essere corretta insieme."
                )
        deletion_fingerprint = deletion_intent(
            {
                "scope": "session_editor",
                "activity": activity_ref,
                "commands": [asdict(command) for command in commands],
                "not_performed": not_performed,
                "reopen": reopen_not_performed,
                "deletions": deletions.model_dump(mode="json") if deletions else None,
            }
        )
        if len(set(not_performed)) != len(not_performed):
            raise SessionInputError("Sessioni non svolte duplicate.")
        if set(not_performed).intersection(command.planned_schedule_ref for command in commands):
            raise SessionInputError("Una Sessione non può essere registrata e non svolta insieme.")
        if None in not_performed and commands:
            raise SessionInputError("La principale non svolta esclude registrazioni interne.")
        planned_seen: set[ScopedRecordRef | None] = set()
        operation_seen: set[str] = set()
        ordered = sorted(commands, key=lambda command: command.planned_schedule_ref is not None)
        prepared: list[dict[str, object]] = []
        for command in ordered:
            normalized = _normalize_operation_id(command.operation_id)
            if normalized in operation_seen:
                raise SessionInputError(
                    "Gli identificativi delle operazioni devono essere distinti."
                )
            operation_seen.add(normalized)
            if command.planned_schedule_ref in planned_seen:
                raise SessionInputError(
                    "Una Sessione può comparire una sola volta nel salvataggio."
                )
            planned_seen.add(command.planned_schedule_ref)
            if (
                command.started_at.tzinfo is None
                or command.ended_at.tzinfo is None
                or command.started_at >= command.ended_at
                or command.ended_at > datetime.now(UTC)
                or (command.session_ref is None) != (command.expected_material_state_ref is None)
            ):
                raise SessionInputError("Inserisci intervalli conclusi e validi.")
            if len(command.pause_ranges) > 99:
                raise SessionInputError("Sono ammessi al massimo 100 intervalli attivi.")
            previous = command.started_at
            for pause_start, pause_end in sorted(command.pause_ranges):
                if (
                    pause_start.tzinfo is None
                    or pause_end.tzinfo is None
                    or pause_start <= previous
                    or pause_start >= pause_end
                    or pause_end > command.ended_at
                ):
                    raise SessionInputError(
                        "Le pause devono essere ordinate e interne alla Sessione."
                    )
                previous = pause_end
            normalized_pauses = [
                {
                    "started_at": start.astimezone(UTC).isoformat(),
                    "ended_at": end.astimezone(UTC).isoformat(),
                }
                for start, end in sorted(command.pause_ranges)
            ]
            fingerprint = _fingerprint(
                {
                    "version": "1",
                    "command": "session_editor",
                    "activity_ref": str(activity_ref),
                    "planned_schedule_ref": str(command.planned_schedule_ref),
                    "session_ref": str(command.session_ref),
                    "expected_material_state_ref": str(command.expected_material_state_ref),
                    "started_at": command.started_at.astimezone(UTC).isoformat(),
                    "ended_at": command.ended_at.astimezone(UTC).isoformat(),
                    "pause_ranges": json.dumps(normalized_pauses, sort_keys=True),
                }
            )
            prepared.append(
                {
                    "actor": self_person_ref,
                    "operation_id": normalized,
                    "fingerprint": fingerprint,
                    "activity": activity_ref,
                    "planned": command.planned_schedule_ref,
                    "session": command.session_ref or new_native_ref(),
                    "expected_state": command.expected_material_state_ref,
                    "result_state": new_material_state_ref(),
                    "started_at": command.started_at,
                    "ended_at": command.ended_at,
                    "pauses": json.dumps(normalized_pauses),
                }
            )
        statement = text(
            """SELECT session_ref,subject_native_ref,timing_material_state_ref,
                      started_at,ended_at,replayed
                 FROM dante.write_self_activity_session_editor(
                     :actor,:operation_id,:fingerprint,:activity,:planned,:session,
                     :expected_state,:result_state,:started_at,:ended_at,CAST(:pauses AS jsonb)
                 )"""
        )
        views: list[SessionView] = []
        try:
            async with self._session_factory() as database_session, database_session.begin():
                if joined_serializable:
                    if (
                        await database_session.scalar(text("SHOW transaction_isolation"))
                        != "serializable"
                    ):
                        raise SessionPersistenceError(
                            "A serializable parent transaction is required."
                        )
                else:
                    await database_session.execute(
                        text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
                    )
                replayed = False
                if deletions is not None:
                    receipt = await apply_recording_deletions(
                        database_session,
                        actor=self_person_ref,
                        activity=activity_ref,
                        changes=deletions,
                        operation_id=outcome_operation_id or "",
                        fingerprint=deletion_fingerprint,
                    )
                    replayed = bool(receipt["replayed"])
                    if replayed:
                        views = [
                            SessionView(
                                session_ref=NativeRef(UUID(item["session_ref"])),
                                subject_native_ref=activity_ref,
                                timing_material_state_ref=MaterialStateRef(
                                    UUID(item["timing_material_state_ref"])
                                ),
                                started_at=datetime.fromisoformat(item["started_at"]),
                                ended_at=datetime.fromisoformat(item["ended_at"]),
                                replayed=True,
                            )
                            for item in receipt["result"]
                        ]
                if not replayed:
                    if not_performed or reopen_not_performed:
                        await database_session.execute(
                            text(
                                "SELECT dante.apply_self_session_outcomes(:actor,:activity,:operation,:fingerprint,CAST(:reopen AS jsonb),CAST(:marks AS jsonb))"
                            ),
                            {
                                "actor": self_person_ref,
                                "activity": activity_ref,
                                "operation": _normalize_operation_id(
                                    outcome_operation_id or str(new_native_ref())
                                ),
                                "fingerprint": _fingerprint(
                                    {
                                        "activity": str(activity_ref),
                                        "reopen": json.dumps(
                                            [
                                                str(ref) if ref else None
                                                for ref in reopen_not_performed
                                            ]
                                        ),
                                        "marks": json.dumps(
                                            [str(ref) if ref else None for ref in not_performed]
                                        ),
                                        "commands": "|".join(
                                            str(item["fingerprint"]) for item in prepared
                                        ),
                                    }
                                ),
                                "reopen": json.dumps(
                                    [str(ref) if ref else None for ref in reopen_not_performed]
                                ),
                                "marks": json.dumps(
                                    [str(ref) if ref else None for ref in not_performed]
                                ),
                            },
                        )
                    for parameters in prepared:
                        result = await database_session.execute(statement, parameters)
                        row = result.mappings().one()
                        views.append(_view(row, replayed=bool(row["replayed"])))
                    if deletions is not None and any(ref is not None for ref in not_performed):
                        orphaned_outcome = await database_session.scalar(
                            text("""SELECT policy.mode_code IN ('live','record_and_live')
                              AND NOT EXISTS(SELECT 1 FROM dante.list_self_subject_sessions(:actor,:activity) real
                                WHERE dante.get_self_session_planned_schedule(:actor,real.session_ref) IS NULL)
                              AND NOT EXISTS(SELECT 1 FROM dante.list_self_session_not_performed(:actor,:activity) mark
                                WHERE mark.activity_ref=:activity AND mark.planned_schedule_ref IS NULL)
                              FROM dante.get_self_activity_execution_policy(:actor,:activity) policy"""),
                            {"actor": self_person_ref, "activity": activity_ref},
                        )
                        if orphaned_outcome:
                            raise SessionInputError(
                                "Registra la principale prima delle Sessioni secondarie."
                            )
                    if deletions is not None:
                        await apply_recording_deletions(
                            database_session,
                            actor=self_person_ref,
                            activity=activity_ref,
                            changes=deletions,
                            operation_id=outcome_operation_id or "",
                            fingerprint=deletion_fingerprint,
                            result=[
                                {
                                    "session_ref": str(view.session_ref),
                                    "timing_material_state_ref": str(
                                        view.timing_material_state_ref
                                    ),
                                    "started_at": view.started_at.isoformat(),
                                    "ended_at": view.ended_at.isoformat()
                                    if view.ended_at
                                    else None,
                                }
                                for view in views
                            ],
                        )
        except (IntegrityError, DBAPIError) as exc:
            self._raise_known(exc)
            raise SessionPersistenceError("Salvataggio delle registrazioni annullato.") from exc
        except SQLAlchemyError as exc:
            raise SessionPersistenceError("Salvataggio delle registrazioni annullato.") from exc
        hydrated = [await self._hydrate(self_person_ref, view) for view in views]
        return tuple(hydrated)

    async def end(
        self,
        *,
        self_person_ref: NativeRef,
        operation_id: str,
        session_ref: NativeRef,
        expected_material_state_ref: MaterialStateRef,
    ) -> SessionView:
        normalized = _normalize_operation_id(operation_id)
        fingerprint = _fingerprint(
            {
                "version": "1",
                "command": "end",
                "session_ref": str(session_ref),
                "expected_material_state_ref": str(expected_material_state_ref),
            }
        )
        resulting_state_ref = new_material_state_ref()
        view = await self._call(
            """
            SELECT session_ref, subject_native_ref, timing_material_state_ref,
                   started_at, ended_at, replayed
              FROM dante.transition_self_activity_session_group(
                :actor, :operation_id, :fingerprint, :session_ref,
                :expected_state, :resulting_state, 'end'
              )
            """,
            {
                "actor": self_person_ref,
                "operation_id": normalized,
                "fingerprint": fingerprint,
                "session_ref": session_ref,
                "expected_state": expected_material_state_ref,
                "resulting_state": resulting_state_ref,
            },
        )
        return await self._hydrate(self_person_ref, view)

    async def pause(
        self,
        *,
        self_person_ref: NativeRef,
        operation_id: str,
        session_ref: NativeRef,
        expected_material_state_ref: MaterialStateRef,
    ) -> SessionView:
        view = await self._transition(
            "pause",
            self_person_ref,
            operation_id,
            session_ref,
            expected_material_state_ref,
        )
        return await self._hydrate(self_person_ref, view)

    async def resume(
        self,
        *,
        self_person_ref: NativeRef,
        operation_id: str,
        session_ref: NativeRef,
        expected_material_state_ref: MaterialStateRef,
    ) -> SessionView:
        view = await self._transition(
            "resume",
            self_person_ref,
            operation_id,
            session_ref,
            expected_material_state_ref,
        )
        return await self._hydrate(self_person_ref, view)

    async def _transition(
        self,
        command: Literal["pause", "resume"],
        self_person_ref: NativeRef,
        operation_id: str,
        session_ref: NativeRef,
        expected_material_state_ref: MaterialStateRef,
    ) -> SessionView:
        normalized = _normalize_operation_id(operation_id)
        fingerprint = _fingerprint(
            {
                "version": "1",
                "command": command,
                "session_ref": str(session_ref),
                "expected_material_state_ref": str(expected_material_state_ref),
            }
        )
        query = {
            "pause": """SELECT session_ref, subject_native_ref, timing_material_state_ref,
                              started_at, ended_at, replayed
                         FROM dante.transition_self_activity_session_group(
                           :actor, :operation_id, :fingerprint, :session_ref,
                           :expected_state, :resulting_state, 'pause'
                         )""",
            "resume": """SELECT session_ref, subject_native_ref, timing_material_state_ref,
                               started_at, ended_at, replayed
                          FROM dante.transition_self_activity_session_group(
                            :actor, :operation_id, :fingerprint, :session_ref,
                            :expected_state, :resulting_state, 'resume'
                          )""",
        }[command]
        return await self._call(
            query,
            {
                "actor": self_person_ref,
                "operation_id": normalized,
                "fingerprint": fingerprint,
                "session_ref": session_ref,
                "expected_state": expected_material_state_ref,
                "resulting_state": new_material_state_ref(),
            },
        )

    async def list_for_subjects(
        self, *, self_person_ref: NativeRef, subject_refs: Sequence[NativeRef]
    ) -> tuple[SessionView, ...]:
        # The same self-scoped capability rejects even an empty foreign subject.
        # Do not publish a partial list if any subject has disappeared.
        views = await self._call_many(
            """
            SELECT s.session_ref, s.subject_native_ref, s.timing_material_state_ref,
                   s.started_at, s.ended_at
              FROM unnest(CAST(:subjects AS uuid[])) WITH ORDINALITY AS r(ref, position)
              CROSS JOIN LATERAL dante.list_self_subject_sessions(:actor, r.ref) AS s
             ORDER BY r.position, s.started_at, s.session_ref
            """,
            {"actor": self_person_ref, "subjects": list(dict.fromkeys(subject_refs))},
        )
        return await self._hydrate_many(self_person_ref, views)

    async def list_for_subject(
        self, *, self_person_ref: NativeRef, subject_native_ref: NativeRef
    ) -> tuple[SessionView, ...]:
        views = await self._call_many(
            """
            SELECT session_ref, subject_native_ref, timing_material_state_ref,
                   started_at, ended_at
              FROM dante.list_self_subject_sessions(:actor, :subject)
            """,
            {"actor": self_person_ref, "subject": subject_native_ref},
        )
        return await self._hydrate_many(self_person_ref, views)

    async def get(self, *, self_person_ref: NativeRef, session_ref: NativeRef) -> SessionView:
        view = await self._call(
            """
            SELECT session_ref, subject_native_ref, timing_material_state_ref,
                   started_at, ended_at
              FROM dante.get_self_session(:actor, :session_ref)
            """,
            {"actor": self_person_ref, "session_ref": session_ref},
        )
        return await self._hydrate(self_person_ref, view)

    async def _hydrate(self, self_person_ref: NativeRef, view: SessionView) -> SessionView:
        return (await self._hydrate_many(self_person_ref, (view,)))[0]

    async def _hydrate_many(
        self, self_person_ref: NativeRef, views: Sequence[SessionView]
    ) -> tuple[SessionView, ...]:
        if not views:
            return ()
        # Bind the original timing tokens together. One statement timestamp
        # keeps a running main and its planned attempts on the same clock.
        rows = await self._rows(
            """
            SELECT ref.position, details.*
              FROM unnest(CAST(:sessions AS uuid[]), CAST(:states AS uuid[]),
                          CAST(:subjects AS uuid[])) WITH ORDINALITY
                   AS ref(session_ref, material_state_ref, subject_native_ref, position)
              CROSS JOIN LATERAL (
                  SELECT metrics.paused,
                         metrics.evaluated_at,
                         metrics.elapsed_seconds,
                         metrics.paused_seconds,
                         metrics.active_seconds,
                         constraint_row.constraint_ref,
                         state.material_state_ref AS constraint_material_state_ref,
                         state.strength_code,
                         duration_state.duration_microseconds,
                         dante.get_self_session_planned_schedule(:actor, ref.session_ref)
                           AS planned_schedule_ref
                    FROM dante.get_self_session_runtime_metrics(
                      :actor, ref.session_ref, ref.material_state_ref
                    ) AS metrics
                    LEFT JOIN dante.temporal_constraint AS constraint_row
                      ON constraint_row.subject_native_ref=ref.subject_native_ref
                    LEFT JOIN dante.native_address AS subject_address
                      ON subject_address.native_ref=constraint_row.subject_native_ref
                     AND subject_address.owner_family='activity'
                    LEFT JOIN dante.activity_intention AS activity
                      ON activity.activity_ref=constraint_row.subject_native_ref
                     AND activity.self_person_ref=:actor
                    LEFT JOIN dante.scoped_current_material_state AS current
                      ON current.scoped_owner_ref=constraint_row.constraint_ref
                     AND current.facet_code='temporal_constraint.rule'
                     AND activity.activity_ref IS NOT NULL
                    LEFT JOIN dante.temporal_constraint_state AS state
                      ON state.constraint_ref=constraint_row.constraint_ref
                     AND state.material_state_ref=current.material_state_ref
                     AND state.family_code='duration'
                     AND state.constrained_facet_code='session.active_duration'
                    LEFT JOIN dante.temporal_constraint_duration_state AS duration_state
                      ON duration_state.material_state_ref=state.material_state_ref
                     AND duration_state.duration_kind_code='minimum'
                   ORDER BY constraint_row.constraint_ref
              ) AS details
             ORDER BY ref.position, details.constraint_ref
            """,
            {
                "actor": self_person_ref,
                "sessions": [view.session_ref for view in views],
                "states": [view.timing_material_state_ref for view in views],
                "subjects": [view.subject_native_ref for view in views],
            },
            disable_jit=len(views) > 1,
        )
        # One attempt may have several duration rules. Never shift a later
        # attempt into the slot of an unavailable one.
        grouped: list[list[RowMapping]] = [[] for _ in views]
        for row in rows:
            grouped[row["position"] - 1].append(row)
        return tuple(
            self._with_metrics(view, details) for view, details in zip(views, grouped, strict=True)
        )

    def _with_metrics(self, view: SessionView, rows: list[RowMapping]) -> SessionView:
        if not rows:
            raise SessionNotFoundError("Session is not in the authenticated self scope.")
        row = rows[0]
        evaluated_at = row["evaluated_at"]
        if not isinstance(evaluated_at, datetime):
            raise SessionPersistenceError("Session runtime metrics are invalid.")
        return replace(
            view,
            paused=bool(row["paused"]),
            evaluated_at=evaluated_at,
            elapsed_seconds=float(row["elapsed_seconds"]),
            paused_seconds=float(row["paused_seconds"]),
            active_seconds=float(row["active_seconds"]),
            planned_schedule_ref=(
                ScopedRecordRef(UUID(str(row["planned_schedule_ref"])))
                if row["planned_schedule_ref"] is not None
                else None
            ),
            duration_evaluations=self._duration_evaluations(
                rows=rows,
                session=view,
            ),
        )

    @staticmethod
    def _duration_evaluations(
        *,
        rows: Sequence[RowMapping | Mapping[str, object]],
        session: SessionView,
    ) -> tuple[SessionDurationEvaluation, ...]:
        # Rule reads and metrics share one PostgreSQL statement snapshot. An
        # Occurrence gets no inherited rule because only direct Activity ownership joins.
        result: list[SessionDurationEvaluation] = []
        for row in rows:
            if row["duration_microseconds"] is None:
                continue
            strength = row["strength_code"]
            threshold = row["duration_microseconds"]
            active_seconds = row["active_seconds"]
            if (
                strength != "soft"
                or not isinstance(threshold, int)
                or threshold <= 0
                or not isinstance(active_seconds, (int, Decimal))
                or active_seconds < 0
            ):
                raise SessionPersistenceError("Stored Session duration constraint is invalid.")
            met = active_seconds * 1_000_000 >= threshold
            evaluation: Literal["pending", "satisfied", "violated"] = (
                "satisfied" if met else "pending" if session.open else "violated"
            )
            result.append(
                SessionDurationEvaluation(
                    constraint_ref=ScopedRecordRef(UUID(str(row["constraint_ref"]))),
                    material_state_ref=MaterialStateRef(
                        UUID(str(row["constraint_material_state_ref"]))
                    ),
                    minimum_duration_microseconds=threshold,
                    strength="soft",
                    evaluation=evaluation,
                )
            )
        return tuple(result)

    async def _call(self, statement: str, parameters: dict[str, object]) -> SessionView:
        rows = await self._rows(statement, parameters)
        if not rows:
            raise SessionNotFoundError("Session is not in the authenticated self scope.")
        replayed = bool(rows[0]["replayed"]) if "replayed" in rows[0] else False
        return _view(rows[0], replayed=replayed)

    async def _call_many(
        self, statement: str, parameters: dict[str, object]
    ) -> tuple[SessionView, ...]:
        return tuple(_view(row, replayed=False) for row in await self._rows(statement, parameters))

    async def _rows(
        self, statement: str, parameters: dict[str, object], *, disable_jit: bool = False
    ) -> list[RowMapping]:
        try:
            async with self._session_factory() as database_session, database_session.begin():
                # The lateral metrics function inflates row estimates on long
                # histories. Keep compilation out of that read transaction only.
                if disable_jit:
                    await database_session.execute(text("SET LOCAL jit = off"))
                result = await database_session.execute(text(statement), parameters)
                return list(result.mappings().all())
        except IntegrityError as exc:
            self._raise_known(exc)
            raise SessionPersistenceError("Session command was rejected.") from exc
        except DBAPIError as exc:
            self._raise_known(exc)
            raise SessionPersistenceError("Session command was rejected.") from exc
        except SQLAlchemyError as exc:
            raise SessionPersistenceError("Session command was rejected.") from exc

    def _raise_known(self, exc: BaseException) -> None:
        name = _constraint_name(exc)
        message = str(getattr(exc, "orig", exc))
        if (
            name
            in {
                "session_operation_reused",
                "session_manual_record_operation_reused",
                "session_planned_schedule_operation_conflict",
            }
            or "reused" in message
        ):
            raise SessionOperationReuseError("Session operation id was reused.") from exc
        if name in {
            "session_execution_policy_live_required",
            "session_manual_record_policy_required",
        }:
            raise SessionCaptureDisabledError(
                "Session capture is disabled by Activity policy."
            ) from exc
        if name == "session_internal_requires_running_main":
            raise SessionInputError(
                "Avvia prima la Sessione principale di questa Attività."
            ) from exc
        if name == "session_internal_before_planned_start":
            # Only a pre-lifecycle-v2 database can still report this removed
            # admission rule. Never misleadingly blame the main Session.
            raise SessionInputError(
                "La Sessione non può iniziare prima dell'orario previsto."
            ) from exc
        if name == "session_manual_record_invalid":
            raise SessionInputError(
                "Manual Session requires a past, ordered absolute interval."
            ) from exc
        if name == "session_end_conflict" or "conflicts with current timing" in message:
            raise SessionEndConflictError("Session end conflicts with current timing.") from exc
        if name == "session_pause_conflict":
            raise SessionPauseConflictError("Session pause conflicts with current timing.") from exc
        if name == "session_resume_conflict":
            raise SessionResumeConflictError(
                "Session resume conflicts with current timing."
            ) from exc
        if name == "session_not_performed_terminal":
            raise SessionInputError("Questa Sessione risulta non svolta.") from exc
        if name == "session_not_performed_recorded":
            raise SessionInputError(
                "Una Sessione già avviata o registrata non può essere segnata non svolta."
            ) from exc
        editor_conflicts = {
            "activity_lifecycle_stale": "Le registrazioni sono cambiate. Riapri il pannello.",
            "activity_main_session_has_recorded_children": "Elimina prima le registrazioni delle Sessioni secondarie.",
            "session_editor_stale": "La registrazione è cambiata. Ricarica i dati prima di salvarla.",
            "session_editor_already_recorded": "Questa Sessione è già registrata. Apri la correzione.",
            "session_editor_dependent_actual": (
                "Questa Sessione sostiene un risultato già registrato. "
                "Risolvi prima quel risultato."
            ),
        }
        if name in editor_conflicts:
            raise SessionEditorConflictError(editor_conflicts[name]) from exc
        if name in {"session_editor_invalid", "session_editor_outside_main"}:
            raise SessionInputError(
                "Gli intervalli devono essere passati e le Sessioni secondarie devono rientrare nei tratti attivi della principale."
            ) from exc
        if name == "session_editor_capture_disabled":
            raise SessionCaptureDisabledError("Sessione attività non configurata.") from exc
        if name in {"session_editor_activity_unavailable", "session_editor_planned_unavailable"}:
            raise SessionNotFoundError("Sessione non disponibile per questa Attività.") from exc
        if name == "session_editor_operation_reused":
            raise SessionOperationReuseError("Session operation id was reused.") from exc
        if (
            name in {"session_subject_unavailable", "session_manual_record_owner_unavailable"}
            or "unavailable" in message
        ):
            raise SessionNotFoundError("Session subject unavailable.") from exc
