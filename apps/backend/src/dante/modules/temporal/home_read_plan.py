"""Execution policy for the measured, read-only Home projections."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def prepare_home_read(session: AsyncSession) -> None:
    # Set-returning functions inflate estimated rows even for an empty calendar.
    # In the window, panel, review and editor plans compilation dominates useful
    # work. Keep the setting inside the caller's transaction on the pooled session.
    await session.execute(text("SET LOCAL jit = off"))
