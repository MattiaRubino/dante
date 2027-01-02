"""Read the authenticated catalog and the effective selection in one snapshot."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text

from dante.context.contracts import DanteContext
from dante.context.dependencies import require_dante_context
from dante.modules.temporal.world_links import Subject, WorldCatalog, WorldLinks

router = APIRouter(prefix="/api/v1/temporal", tags=["temporal"])


@router.get("/worlds")
async def temporal_worlds(
    request: Request,
    context: Annotated[DanteContext, Depends(require_dante_context)],
    subject_kind: Subject | None = None,
    subject_ref: UUID | None = None,
) -> WorldCatalog:
    async with request.app.state.database_runtime.session_factory() as session, session.begin():
        await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
        return await WorldLinks(
            session, context.principal.account_ref, context.self_person_ref
        ).catalog(subject_kind, subject_ref)
