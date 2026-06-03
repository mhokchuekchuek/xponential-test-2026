"""Base abstraction for vector databases."""

from abc import ABC, abstractmethod
from typing import Any


class BaseVectorStore(ABC):
    """Abstract base class for vector databases."""

    @abstractmethod
    def add(self, **kwargs) -> None:
        """Add embeddings to the store."""
        pass

    @abstractmethod
    def search(self, **kwargs) -> list[dict[str, Any]]:
        """Search for similar embeddings."""
        pass

    @abstractmethod
    def delete(self, **kwargs) -> None:
        """Delete embeddings."""
        pass

    @abstractmethod
    def get(
        self,
        filter: dict[str, Any],
        with_vectors: bool = False,
        limit: int = 1,
    ) -> list[dict[str, Any]]:
        """Retrieve points by filter."""
        pass
