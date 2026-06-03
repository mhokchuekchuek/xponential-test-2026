"""Base abstraction for SQL databases."""

from abc import ABC, abstractmethod
from typing import Any


class BaseSQLDatabase(ABC):
    """Abstract base class for SQL databases."""

    @abstractmethod
    def execute(self, query: str, params: tuple = ()) -> int:
        """Execute a write query (INSERT, UPDATE, DELETE)."""
        pass

    @abstractmethod
    def query(self, query: str, params: tuple = ()) -> list[dict[str, Any]]:
        """Execute a read query (SELECT)."""
        pass

    @abstractmethod
    def get_tables(self) -> list[str]:
        """Get list of all table names."""
        pass

    @abstractmethod
    def get_schema(self, table_name: str) -> list[dict[str, Any]]:
        """Get schema information for a table."""
        pass

    @abstractmethod
    def get_db_type(self) -> str:
        """Get the database type identifier."""
        pass
