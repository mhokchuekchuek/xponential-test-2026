"""Exact shop lookup tool."""

from typing import Any

from src.libs.database.vector.base import BaseVectorStore


class ShopLookupTool:
    """Lookup shop records by exact payload metadata."""

    def __init__(self, vector_store: BaseVectorStore):
        self.vector_store = vector_store

    def execute(
        self,
        filters: dict[str, Any],
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Retrieve records for metadata filters."""
        normalized_filters = {
            key: value
            for key, value in filters.items()
            if value is not None
        }
        if not normalized_filters:
            return []

        return self.vector_store.get(
            filter=normalized_filters,
            limit=limit,
            with_vectors=False,
        )
