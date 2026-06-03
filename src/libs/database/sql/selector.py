"""SQL database selector."""

from src.libs.base.selector import BaseToolSelector


class SQLSelector(BaseToolSelector):
    """Selector for SQL database providers.

    Available providers:
        - sqlite: SQLite database
    """

    _PROVIDERS = {
        "sqlite": "src.libs.database.sql.sqlite.main.SQLiteClient",
    }
