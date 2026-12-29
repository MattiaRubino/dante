"""Consequence review for the offline Calendar boundary. No effect or approval rights."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from dante.modules.intelligence.application.connector_boundary import (
    MissingCapabilityError,
    NotPermittedError,
)
from dante.modules.intelligence.contracts.connector import Command, Window

from .availability import SlotObservation, SlotPlan, observe_slot
from .effects import check_patch_scope, review_private_patch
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
