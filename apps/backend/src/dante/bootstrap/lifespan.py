"""FastAPI lifecycle ownership for process-scoped technical resources."""

import gc
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager
from datetime import timedelta
from typing import cast

from fastapi import FastAPI, routing

from dante.auth.email_runtime import create_email_platform_runtime
from dante.auth.lifecycle_runtime import create_auth_lifecycle_runtime
from dante.auth.provider_flow_runtime import create_provider_flow_runtime
from dante.auth.service import create_auth_runtime
from dante.bootstrap.capacity import Deployment, background_settings, verify_database
from dante.modules.chat import presentation_retention
from dante.modules.chat.diagnostics import exportable_event
from dante.modules.chat.ledger import recovery_worker
from dante.modules.memory import cleanup, period_work
from dante.modules.watches.runtime import ReaderLimits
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

        deployment = cast(Deployment | None, getattr(app.state, "deployment", None))
        watches = getattr(app.state, "watch_authority", None)
        spec = (
            deployment.bind(settings, reader=watches is not None)
            if deployment is not None
            else None
        )
        # FastAPI resolves included routers lazily. Consume their contexts
        # once before serving concurrent Home reads, without invoking handlers
        # or building OpenAPI. The router owns the cache.
        observability_runtime.projection.routes = frozenset(
            context.path
            for context in routing.iter_route_contexts(app.routes)
            if context.path is not None
            and context.path.startswith("/")
            and len(context.path) <= 160
        ) | {"unmatched"}
        observability_runtime.projection.check_event = exportable_event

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
            session_info = {**session_info, RECEIPT_KEYS: receipt_keys}
            database_runtime.session_factory.configure(info=session_info)
        app.state.database_runtime = database_runtime
        background = database_runtime
        if deployment is not None and spec is not None:
            engines = [database_runtime]
            if settings.env is not Environment.PROD:
                background = create_database_runtime(
                    background_settings(settings.database, spec),
                    telemetry=observability_runtime.database,
                    session_info=session_info,
                )
                stack.push_async_callback(background.dispose)
                engines.append(background)
            app.state.connection_headroom = await verify_database(deployment, *engines)
        app.state.background_runtime = background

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

        # No worker may dispatch before the required services have started.
        # ExitStack drains workers before closing their services and pools.
        if settings.env in {Environment.LOCAL, Environment.UAT}:
            await stack.enter_async_context(recovery_worker(background.session_factory))

        if settings.env in {Environment.LOCAL, Environment.UAT, Environment.DEV}:
            await stack.enter_async_context(
                presentation_retention.running(
                    background.session_factory, settings.auth.session_idle_timeout_seconds
                )
            )
            await stack.enter_async_context(period_work.running(background.session_factory))
            services = (watches.suggestions, watches.interests) if watches else ()
            await stack.enter_async_context(
                cleanup.running(
                    background.session_factory,
                    consumers={svc.instance: svc.retire for svc in services if svc is not None},
                )
            )

            if watches is not None:
                reader = (
                    watches.running(
                        background.session_factory,
                        drain=timedelta(milliseconds=spec.drain_ms),
                        limits=ReaderLimits(
                            spec.in_flight, spec.waiting, timedelta(milliseconds=spec.timeout_ms)
                        ),
                    )
                    if spec
                    else watches.running(background.session_factory)
                )
                await stack.enter_async_context(reader)

        # Reclaim temporary cycles from startup before the first burst of
        # requests. Leave automatic collection and its thresholds unchanged.
        gc.collect()
        yield
