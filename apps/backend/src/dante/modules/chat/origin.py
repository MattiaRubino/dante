"""Classify an authenticated Home gesture under the conversation lock.

A turn can record a refusal. Only a verified step can consume a proposal.
The owning adapter still verifies the exact command and live domain revision.
"""

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from dante.platform.database.mappings.chat import ChatTurnRow

from .contracts import ChatSend, problem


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
