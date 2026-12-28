"""Classify an authenticated Home gesture under the conversation lock.

A turn can record a refusal. Only a verified step can consume a proposal.
The owning adapter still verifies the exact command and live domain revision.
"""

import json
from dataclasses import dataclass
from datetime import UTC
from enum import StrEnum
from hashlib import sha256
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from dante.platform.database.mappings.chat import ChatTurnRow

from .contracts import ChatSend, problem


class TurnAction(BaseModel):
    """Server projection in the existing turn, never a client credential."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    turn_basis: str | None = Field(default=None, exclude_if=lambda value: value is None)

    def _basis(self, row: ChatTurnRow) -> str:
        # Bind the complete typed projection and the exact displayed branch. The
        # evolving list of display acknowledgements is deliberately independent.
        data = (
            "home-action/v1",
            row.chat_ref,
            row.turn_ref,
            row.request_ref,
            row.parent_ref,
            row.expected_head,
            row.source_ref,
            row.quote_ref,
            row.quotation,
            row.created_at.astimezone(UTC).isoformat(),
            row.request_language,
            row.view_zone_id,
            row.read_zone,
            row.question,
            row.answer,
            self.model_dump_json(exclude={"turn_basis"}),
        )
        return sha256(json.dumps(data, default=str, ensure_ascii=False).encode()).hexdigest()

    def for_turn(self, row: ChatTurnRow) -> str:
        if row.status != "completed" or not row.answer:
            raise problem("conflict")
        return self.model_copy(update={"turn_basis": self._basis(row)}).model_dump_json()

    def matches(self, row: ChatTurnRow) -> bool:
        return bool(
            row.status == "completed" and self.turn_basis and self.turn_basis == self._basis(row)
        )


class Operation(StrEnum):
    READ = "read"
    SIMULATE = "simulate"
    PROPOSE = "propose"
    REVISE = "revise"
    ACCEPT = "accept"
    INVERSE = "inverse"
    CONTROL = "control"
    PREFERENCE = "preference"
    CORRECT = "correct"
    SAVE = "save"
    DIALOGUE = "dialogue"
    RECEIPT = "receipt"


class Origin(StrEnum):
    USER_COMMAND = "user_command"
    CONTINUATION = "continuation"
    CONTROL = "control"
    REPLAY = "replay"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True, slots=True, repr=False)
class CommandBasis:
    conversation: UUID
    revision: int
    turn: UUID
    operation: Operation
    origin: Origin
    predecessor: UUID | None = None

    def permits(self, operation: Operation, parent: ChatTurnRow | None) -> bool:
        return (
            self.operation is operation
            and self.origin in {Origin.CONTINUATION, Origin.CONTROL}
            and parent is not None
            and parent.chat_ref == self.conversation
            and parent.turn_ref == self.predecessor
            and parent.status == "completed"
        )


def resolve(
    chat: UUID,
    revision: int,
    turn: UUID,
    operation: Operation,
    q: ChatSend,
    parent: ChatTurnRow | None,
) -> CommandBasis:
    """Only call with the owner-scoped row. A browser link is never a grant."""
    if not isinstance(operation, Operation) or revision < 1:
        raise problem("conflict")
    if operation is Operation.RECEIPT:
        return CommandBasis(chat, revision, turn, operation, Origin.REPLAY, turn)

    linked = (
        parent is not None
        and parent.chat_ref == chat
        and parent.status == "completed"
        and parent.turn_ref == q.head == q.parent
        and not q.source
        and not q.quote
        and not q.excerpt
    )
    if operation in {Operation.ACCEPT, Operation.SAVE, Operation.INVERSE, Operation.REVISE}:
        if (
            linked
            and parent
            and (
                parent.proposal_revision is not None
                if operation is Operation.SAVE
                else parent.timeline_action is not None
            )
        ):
            origin = Origin.CONTROL if operation is Operation.INVERSE else Origin.CONTINUATION
            return CommandBasis(chat, revision, turn, operation, origin, parent.turn_ref)
        return CommandBasis(chat, revision, turn, operation, Origin.UNRESOLVED)
    if operation is Operation.CONTROL:
        return CommandBasis(
            chat,
            revision,
            turn,
            operation,
            Origin.CONTROL,
            parent.turn_ref if linked and parent else None,
        )
    if q.source or q.quote:
        # A conversational variant can ask a question but cannot restart its source.
        return CommandBasis(chat, revision, turn, operation, Origin.UNRESOLVED)
    if operation is Operation.CORRECT:
        if linked and parent and parent.proposal_revision and parent.proposal_activity_ref:
            return CommandBasis(
                chat, revision, turn, operation, Origin.CONTINUATION, parent.turn_ref
            )
        return CommandBasis(chat, revision, turn, operation, Origin.UNRESOLVED)
    return CommandBasis(chat, revision, turn, operation, Origin.USER_COMMAND)
