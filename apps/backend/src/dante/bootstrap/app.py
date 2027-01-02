"""FastAPI application factory for the DANTE backend process."""

from typing import cast

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from dante.auth.api import router as auth_router
from dante.auth.dependencies import AuthRequestBodyLimitMiddleware, BrowserAuthSecurityMiddleware
from dante.auth.m5_api import router as auth_m5_router
from dante.auth.m5_passkey_api import router as auth_m5_passkey_router
from dante.auth.m5_provider_api import router as auth_m5_provider_router
from dante.bootstrap.capacity import Deployment
from dante.bootstrap.lifespan import lifespan
from dante.modules.chat.api import router as chat_router
from dante.modules.memory.api import router as memory_router
from dante.modules.temporal.activity_edit_snapshot_api import (
    router as temporal_activity_edit_snapshot_router,
)
from dante.modules.temporal.activity_inspector_api import (
    router as temporal_activity_inspector_router,
)
from dante.modules.temporal.activity_replan_api import router as temporal_activity_replan_router
from dante.modules.temporal.actual_api import router as temporal_actual_router
from dante.modules.temporal.advanced_recurrence_api import (
    router as temporal_advanced_recurrence_router,
)
from dante.modules.temporal.api import router as temporal_router
from dante.modules.temporal.authoring_api import router as temporal_authoring_router
from dante.modules.temporal.conditional_temporal_api import (
    router as temporal_conditional_router,
)
from dante.modules.temporal.confirmation_api import router as temporal_confirmation_router
from dante.modules.temporal.constrained_activity_api import (
    router as temporal_constrained_activity_router,
)
from dante.modules.temporal.decomposition_api import router as temporal_decomposition_router
from dante.modules.temporal.decomposition_policy_api import (
    router as temporal_decomposition_policy_router,
)
from dante.modules.temporal.draft_vault_api import router as temporal_draft_vault_router
from dante.modules.temporal.event_api import router as temporal_event_router
from dante.modules.temporal.execution_policy_api import router as temporal_execution_policy_router
from dante.modules.temporal.life_area_api import router as temporal_life_area_router
from dante.modules.temporal.life_area_assignment_api import (
    router as temporal_life_area_assignment_router,
)
from dante.modules.temporal.movement_policy_api import router as temporal_movement_policy_router
from dante.modules.temporal.occurrence_api import router as temporal_occurrence_router
from dante.modules.temporal.open_recurrence_allowance_api import (
    router as temporal_open_recurrence_allowance_router,
)
from dante.modules.temporal.outcome_api import router as temporal_outcome_router
from dante.modules.temporal.outcome_review_policy_api import (
    router as temporal_outcome_review_policy_router,
)
from dante.modules.temporal.placement_lock_api import router as temporal_placement_lock_router
from dante.modules.temporal.plan_admission_api import router as temporal_plan_admission_router
from dante.modules.temporal.plan_candidate_api import router as temporal_plan_candidate_router
from dante.modules.temporal.plan_conflict_api import router as temporal_plan_conflict_router
from dante.modules.temporal.plan_dependency_api import router as temporal_plan_dependency_router
from dante.modules.temporal.plan_work_api import router as temporal_plan_work_router
from dante.modules.temporal.planning_tray_api import router as temporal_planning_tray_router
from dante.modules.temporal.product_tag_api import router as temporal_product_tag_router
from dante.modules.temporal.reality_objective_api import router as temporal_reality_objective_router
from dante.modules.temporal.reconciliation_api import router as temporal_reconciliation_router
from dante.modules.temporal.recurrence_api import router as temporal_recurrence_router
from dante.modules.temporal.recurring_authoring_api import (
    router as temporal_recurring_authoring_router,
)
from dante.modules.temporal.resolution_queue_api import router as temporal_resolution_queue_router
from dante.modules.temporal.responsibility_participation_api import (
    router as temporal_responsibility_router,
)
from dante.modules.temporal.routine_api import router as temporal_routine_router
from dante.modules.temporal.schedule_reminder_api import router as temporal_schedule_reminder_router
from dante.modules.temporal.session_api import router as temporal_session_router
from dante.modules.temporal.session_panel_api import router as temporal_session_panel_router
from dante.modules.temporal.temporal_constraint_api import (
    router as temporal_constraint_router,
)
from dante.modules.temporal.world_links_api import router as temporal_worlds_router
from dante.modules.watches.api import router as notification_router
from dante.modules.watches.api import suggestion_router
from dante.modules.watches.runtime import WatchRuntime
from dante.platform.config.settings import Environment, Settings
from dante.platform.database.runtime import DatabaseRuntime
from dante.platform.http.problem import RequestContextMiddleware, install_problem_handlers
from dante.platform.observability.middleware import ObservabilityMiddleware
from dante.platform.observability.runtime import create_observability_runtime


def create_app(
    settings: Settings | None = None,
    *,
    watches: WatchRuntime | None = None,
    deployment: Deployment | None = None,
) -> FastAPI:
    """Create a fully validated DANTE backend application instance."""
    effective_settings = settings if settings is not None else Settings()
    if deployment is not None:
        deployment.bind(effective_settings, reader=watches is not None)
    expose_openapi = effective_settings.env is not Environment.PROD
    observability_runtime = create_observability_runtime(
        settings=effective_settings.observability,
        environment=effective_settings.env.value,
        release_sha=str(effective_settings.release_sha),
        build_id=str(effective_settings.build_id),
    )

    app = FastAPI(
        title="DANTE Backend",
        version="0.1.0",
        debug=effective_settings.debug,
        docs_url="/docs" if expose_openapi else None,
        redoc_url=None,
        openapi_url="/openapi.json" if expose_openapi else None,
        lifespan=lifespan,
    )
    app.state.settings = effective_settings
    app.state.deployment = deployment
    app.state.watch_authority = watches if expose_openapi else None
    app.state.observability_runtime = observability_runtime

    app.add_middleware(AuthRequestBodyLimitMiddleware)
    app.add_middleware(
        BrowserAuthSecurityMiddleware,
        canonical_web_origin=effective_settings.auth.canonical_web_origin,
    )
    app.add_middleware(ObservabilityMiddleware, runtime=observability_runtime)
    app.add_middleware(RequestContextMiddleware)

    install_problem_handlers(app)
    app.include_router(auth_router)
    app.include_router(chat_router)
    app.include_router(notification_router)
    app.include_router(suggestion_router)
    app.include_router(memory_router)
    app.include_router(auth_m5_router)
    app.include_router(auth_m5_provider_router)
    app.include_router(auth_m5_passkey_router)
    app.include_router(temporal_router)
    app.include_router(temporal_activity_inspector_router)
    app.include_router(temporal_activity_edit_snapshot_router)
    app.include_router(temporal_activity_replan_router)
    app.include_router(temporal_authoring_router)
    app.include_router(temporal_event_router)
    app.include_router(temporal_execution_policy_router)
    app.include_router(temporal_outcome_review_policy_router)
    app.include_router(temporal_decomposition_policy_router)
    app.include_router(temporal_decomposition_router)
    app.include_router(temporal_life_area_router)
    app.include_router(temporal_product_tag_router)
    app.include_router(temporal_routine_router)
    app.include_router(temporal_responsibility_router)
    app.include_router(temporal_session_router)
    app.include_router(temporal_session_panel_router)
    app.include_router(temporal_actual_router)
    app.include_router(temporal_outcome_router)
    app.include_router(temporal_confirmation_router)
    app.include_router(temporal_reconciliation_router)
    app.include_router(temporal_reality_objective_router)
    app.include_router(temporal_resolution_queue_router)
    app.include_router(temporal_recurrence_router)
    app.include_router(temporal_advanced_recurrence_router)
    app.include_router(temporal_conditional_router)
    app.include_router(temporal_recurring_authoring_router)
    app.include_router(temporal_occurrence_router)
    app.include_router(temporal_open_recurrence_allowance_router)
    app.include_router(temporal_life_area_assignment_router)
    app.include_router(temporal_worlds_router)
    app.include_router(temporal_constraint_router)
    app.include_router(temporal_constrained_activity_router)
    app.include_router(temporal_schedule_reminder_router)
    app.include_router(temporal_movement_policy_router)
    app.include_router(temporal_placement_lock_router)
    app.include_router(temporal_planning_tray_router)
    app.include_router(temporal_draft_vault_router)
    app.include_router(temporal_plan_work_router)
    app.include_router(temporal_plan_dependency_router)
    app.include_router(temporal_plan_candidate_router)
    app.include_router(temporal_plan_admission_router)
    app.include_router(temporal_plan_conflict_router)

    @app.get("/health/live", include_in_schema=False)
    def health_live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready", include_in_schema=False, response_model=None)
    async def health_ready(request: Request) -> dict[str, str] | JSONResponse:
        database_runtime = cast(DatabaseRuntime, request.app.state.database_runtime)
        if await database_runtime.is_ready():
            return {"status": "ready"}
        return JSONResponse(status_code=503, content={"status": "not_ready"})

    return app
