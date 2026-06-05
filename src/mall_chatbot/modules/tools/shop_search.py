"""Semantic shop search tool."""

from typing import Any

from src.libs.database.vector.base import BaseVectorStore
from src.libs.llm.client.base import BaseLLM


class ShopSearchTool:
    """Search shop records with an embedding and optional metadata filters."""

    def __init__(
        self,
        llm: BaseLLM,
        vector_store: BaseVectorStore,
        default_k: int = 5,
    ):
        self.llm = llm
        self.vector_store = vector_store
        self.default_k = default_k

    def execute(
        self,
        query: str,
        filters: dict[str, Any] | None = None,
        k: int | None = None,
    ) -> list[dict[str, Any]]:
        """Embed the query and search the vector store."""
        embeddings = self.llm.embed([query])
        if not embeddings:
            return []

        return self.vector_store.search(
            query_embedding=embeddings[0],
            k=k or self.default_k,
            filter=filters or None,
        )
