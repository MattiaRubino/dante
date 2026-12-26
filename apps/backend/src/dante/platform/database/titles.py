"""PostgreSQL 18 spelling of platform.titles.title_key, independent of server locale."""

from sqlalchemy import SQLColumnExpression, Text, cast, func
from sqlalchemy.sql import ColumnElement


def title_expression(value: SQLColumnExpression[str] | str | None) -> ColumnElement[str]:
    normalized = func.normalize(cast(value, Text)).collate("pg_unicode_fast")
    return func.normalize(func.casefold(normalized), type_=Text)
