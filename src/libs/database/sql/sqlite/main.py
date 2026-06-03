"""SQLite database client."""

import sqlite3
from typing import Any

from src.libs.database.sql.base import BaseSQLDatabase
from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class SQLiteClient(BaseSQLDatabase):
    """SQLite database client."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._connection: sqlite3.Connection | None = None
        logger.info("SQLite client initialized (db_path=%s)", db_path)

    @property
    def connection(self) -> sqlite3.Connection:
        if self._connection is None:
            self._connection = sqlite3.connect(
                self.db_path,
                check_same_thread=False,
            )
            self._connection.row_factory = sqlite3.Row
            logger.debug("Connected to SQLite database: %s", self.db_path)
        return self._connection

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None
            logger.debug("Closed SQLite connection: %s", self.db_path)

    def execute(self, query: str, params: tuple = ()) -> int:
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params)
            self.connection.commit()
            rows_affected = cursor.rowcount
            logger.debug(
                "Executed query: %s... (params=%d, rows_affected=%d)",
                query[:100],
                len(params),
                rows_affected,
            )
            return rows_affected
        except sqlite3.Error:
            self.connection.rollback()
            raise

    def query(self, query: str, params: tuple = ()) -> list[dict[str, Any]]:
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            results = [dict(row) for row in rows]
            logger.debug(
                "Query executed: %s... (params=%d, rows=%d)",
                query[:100],
                len(params),
                len(results),
            )
            return results
        except sqlite3.Error:
            raise

    def get_tables(self) -> list[str]:
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        return [row[0] for row in cursor.fetchall()]

    def get_schema(self, table_name: str) -> list[dict[str, Any]]:
        cursor = self.connection.cursor()
        cursor.execute(f"PRAGMA table_info({table_name})")
        return [
            {
                "name": row[1],
                "type": row[2],
                "nullable": row[3] == 0,
                "primary_key": row[5] == 1,
            }
            for row in cursor.fetchall()
        ]

    def get_db_type(self) -> str:
        return "sqlite"

    def __enter__(self) -> "SQLiteClient":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
