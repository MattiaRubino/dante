"""Synthetic owner for request-local producer contract tests."""

from datetime import UTC, datetime
from uuid import UUID

from dante.modules.memory.contributions import (
    ClassifiedField,
    Family,
    Field,
    Purpose,
    Scope,
    ToolGrant,
    ToolPolicy,
    Treatment,
)


def admitted(scope: Scope, fields: frozenset[Field], purpose: Purpose) -> ToolGrant:
    protected = purpose is Purpose.HEALTH_PROPOSAL
    treatment = Treatment.HEALTH if protected else Treatment.LOCAL
    family = Family.CONDITION if protected else Family.PRACTICE
    return ToolGrant(
        scope,
        fields,
        purpose,
        ToolPolicy(
            scope,
            scope.person,
            purpose,
            UUID(int=1),
            scope.work,
            frozenset(ClassifiedField(f, family, treatment) for f in fields),
            treatment,
            datetime(2099, 1, 1, tzinfo=UTC),
        ),
    )
