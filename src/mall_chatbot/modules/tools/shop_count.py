"""Deterministic shop counting tool."""

from typing import Any

from src.libs.database.vector.base import BaseVectorStore


class ShopCountTool:
    """Count shop records without asking an LLM to infer counts."""

    def __init__(self, vector_store: BaseVectorStore, default_limit: int = 100):
        self.vector_store = vector_store
        self.default_limit = default_limit

    @staticmethod
    def count_sources(sources: list[dict[str, Any]]) -> int:
        """Count unique shop sources from retrieved records."""
        seen: set[str] = set()
        for source in sources:
            metadata = source.get("metadata") or {}
            source_key = (
                source.get("id")
                or f"{metadata.get('mall_name', '')}|{metadata.get('shop_name', '')}"
            )
            if source_key:
                seen.add(str(source_key))
        return len(seen)

    def execute(
        self,
        filters: dict[str, Any] | None = None,
        sources: list[dict[str, Any]] | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """Return a deterministic count and the records counted."""
        if sources is not None:
            return {"count": self.count_sources(sources), "sources": sources}

        normalized_filters = {
            key: value
            for key, value in (filters or {}).items()
            if value is not None
        }
        if not normalized_filters:
            return {"count": 0, "sources": []}

        records = self.vector_store.get(
            filter=normalized_filters,
            limit=limit or self.default_limit,
            with_vectors=False,
        )
        return {"count": self.count_sources(records), "sources": records}
