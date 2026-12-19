"""Application-owned ModelAccess port; provider SDK/protocols stay behind adapters."""

from collections.abc import Callable
from typing import Protocol

from dante.modules.intelligence.contracts.model_access import (
    ModelInvocationRequest,
    ModelInvocationResult,
    ProviderInvocationRequest,
)
from dante.modules.intelligence.contracts.route_config import RouteConfigSnapshot


class CancellationSignal(Protocol):
    """Request-owned cancellation signal with no provider semantics."""

    @property
    def cancelled(self) -> bool: ...

    async def wait(self) -> None:
        """Return once cancellation has been requested."""
        ...


class ModelAccessPort(Protocol):
    """Execute one logical cognition request through DANTE-owned routing."""

    async def invoke(
        self,
        request: ModelInvocationRequest,
        cancellation: CancellationSignal | None = None,
    ) -> ModelInvocationResult: ...


class AdmittedModelAccessPort(Protocol):
    """Single-attempt path with an exclusive, synchronous last check before dispatch."""

    @property
    def route_config(self) -> RouteConfigSnapshot: ...

    async def invoke(
        self,
        request: ModelInvocationRequest,
        cancellation: CancellationSignal | None = None,
        *,
        admit: Callable[[ProviderInvocationRequest], str | None],
    ) -> ModelInvocationResult: ...
