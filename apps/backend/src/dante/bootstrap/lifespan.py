"""FastAPI lifecycle ownership for process-scoped technical resources."""

import gc
from collections import deque
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager
from typing import cast

from fastapi import FastAPI, routing

from dante.auth.email_runtime import create_email_platform_runtime
from dante.auth.lifecycle_runtime import create_auth_lifecycle_runtime
from dante.auth.provider_flow_runtime import create_provider_flow_runtime
from dante.auth.service import create_auth_runtime
from dante.modules.chat import presentation_retention
from dante.modules.chat.ledger import recovery_worker
from dante.modules.memory import cleanup, period_work
from dante.platform.config.receipts import RECEIPT_KEYS
from dante.platform.config.settings import Environment, Settings
from dante.platform.database.runtime import create_database_runtime
from dante.platform.observability.metrics import (
    AI_STAGE_TELEMETRY,
    EXPLANATION_TELEMETRY,
    AIStageTelemetry,
    ExplanationTelemetry,
)
from dante.platform.observability.runtime import ObservabilityRuntime


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create process-scoped DB/Auth resources and dispose them in reverse order."""
    settings = cast(Settings, app.state.settings)
    observability_runtime = cast(ObservabilityRuntime, app.state.observability_runtime)

    async with AsyncExitStack() as stack:
        stack.push_async_callback(observability_runtime.aclose)

        # FastAPI resolves included routers lazily. Consume their contexts
        # once before serving concurrent Home reads, without invoking handlers
        # or building OpenAPI. The router owns the cache.
        deque(routing.iter_route_contexts(app.routes), maxlen=0)

        session_info: dict[str, object] = {
            EXPLANATION_TELEMETRY: ExplanationTelemetry(observability_runtime.meter),
            AI_STAGE_TELEMETRY: AIStageTelemetry(observability_runtime.meter),
        }
        database_runtime = create_database_runtime(
            settings.database, telemetry=observability_runtime.database, session_info=session_info
        )
        stack.push_async_callback(database_runtime.dispose)
        receipt_keys = settings.receipt_keys()
        if receipt_keys is not None:
            database_runtime.session_factory.configure(
                info={**session_info, RECEIPT_KEYS: receipt_keys}
            )
        app.state.database_runtime = database_runtime
        if settings.env in {Environment.LOCAL, Environment.UAT}:
            await stack.enter_async_context(recovery_worker(database_runtime.session_factory))

        watches = getattr(app.state, "watch_authority", None)
        if watches is not None and settings.env in {
            Environment.LOCAL,
            Environment.UAT,
            Environment.DEV,
        }:
            await stack.enter_async_context(watches.running(database_runtime.session_factory))

        if settings.env in {Environment.LOCAL, Environment.UAT, Environment.DEV}:
            await stack.enter_async_context(
                presentation_retention.running(
                    database_runtime.session_factory, settings.auth.session_idle_timeout_seconds
                )
            )
            await stack.enter_async_context(period_work.running(database_runtime.session_factory))
            services = (watches.suggestions, watches.interests) if watches else ()
            await stack.enter_async_context(
                cleanup.running(
                    database_runtime.session_factory,
                    consumers={svc.instance: svc.retire for svc in services if svc is not None},
                )
            )

        auth_runtime = await create_auth_runtime(
            settings=settings.auth,
            database_runtime=database_runtime,
            release_sha=str(settings.release_sha),
            telemetry=observability_runtime.auth,
        )
        stack.push_async_callback(auth_runtime.aclose)
        app.state.auth_runtime = auth_runtime

        email_platform_runtime = (
            await create_email_platform_runtime(
                settings=settings.auth,
                database_runtime=database_runtime,
            )
            if settings.auth.email_platform_enabled
            else None
        )
        if email_platform_runtime is not None:
            stack.push_async_callback(email_platform_runtime.aclose)
            app.state.email_platform_runtime = email_platform_runtime

        auth_lifecycle_runtime = await create_auth_lifecycle_runtime(
            settings=settings.auth,
            database_runtime=database_runtime,
            auth_runtime=auth_runtime,
            email_platform=email_platform_runtime,
        )
        stack.push_async_callback(auth_lifecycle_runtime.aclose)
        app.state.auth_lifecycle_runtime = auth_lifecycle_runtime

        app.state.auth_provider_flow_runtime = create_provider_flow_runtime(
            settings=settings.auth,
            database_runtime=database_runtime,
            auth_runtime=auth_runtime,
            lifecycle_runtime=auth_lifecycle_runtime,
        )

        # Reclaim temporary cycles from startup before the first burst of
        # requests. Leave automatic collection and its thresholds unchanged.
        gc.collect()
        yield
