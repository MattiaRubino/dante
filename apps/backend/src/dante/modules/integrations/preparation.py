"""Consequence review for the offline Calendar boundary. No effect or approval rights."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from dante.modules.intelligence.application.connector_boundary import (
    MissingCapabilityError,
    NotPermittedError,
)
from dante.modules.intelligence.contracts.connector import Command, Window
from dante.modules.watches.authority import WorkError

from .availability import SlotObservation, SlotPlan, observe_slot
from .effects import check_patch_scope, return_basis, review_private_patch
from .journal import Hub


@dataclass(frozen=True, slots=True)
class ProposalOnly:
    """The observation concerns this interval at its own instant. No command to accept."""

    slot: Window
    observation: SlotObservation
    limit: Literal["unprotected_collection"] = "unprotected_collection"


async def prepare_remote_effect(
    hub: Hub,
    command: Command,
    *,
    condition: SlotPlan | None = None,
    sources: tuple[Hub, ...] = (),
    current: Callable[[], SlotPlan | None] | None = None,
) -> Command | ProposalOnly:
    command = Command.model_validate(command)
    if not command.require_free:
        if condition is not None or sources or current is not None:
            raise MissingCapabilityError("unprotected_consequence")
        return await review_private_patch(hub, command)
    check_patch_scope(hub, command)
    if not condition or not sources or current is None:
        raise MissingCapabilityError("unprotected_consequence")
    # Never substitute another interval or a subset of the authorized sources.
    # A busy-only grant remains sufficient for a scoped read. No patch required.
    if (
        condition.slot != command.desired
        or condition.owner != hub.fence.owner.key
        or condition.purpose != hub.grant.purpose
        or hub.grant not in condition.grants
        or not any(source is hub for source in sources)
        or condition.deadline > command.expires
    ):
        raise NotPermittedError("wrong_scope")
    observation = await observe_slot(condition, sources, current)
    return ProposalOnly(condition.slot, observation)


async def review_remote_return(
    hub: Hub,
    original: UUID,
    *,
    condition: SlotPlan,
    sources: tuple[Hub, ...],
    current: Callable[[], SlotPlan | None],
) -> ProposalOnly:
    """An inverse needs a new decision. This profile cannot protect a collection at commit."""
    condition = SlotPlan.model_validate(condition)
    if (
        condition.owner != hub.fence.owner.key
        or condition.purpose != hub.grant.purpose
        or hub.grant not in condition.grants
        or not any(source is hub for source in sources)
        or len(sources) != len(condition.grants)
        or frozenset(source.grant for source in sources) != condition.grants
        or any(source.factory is not hub.factory or source.fence != hub.fence for source in sources)
        or current() != condition
    ):
        raise NotPermittedError("wrong_scope")
    basis = await return_basis(hub, original, sources=sources, deadline=condition.deadline)
    if condition.slot != basis[1]:
        raise NotPermittedError("wrong_scope")
    observation = await observe_slot(condition, sources, current)
    # No owner lock spans adapter I/O. Both the placement and the observation
    # authority can have changed independently during this read.
    if (
        await return_basis(hub, original, sources=sources, deadline=condition.deadline) != basis
        or current() != condition
    ):
        raise WorkError("reread_required")
    return ProposalOnly(condition.slot, observation)
