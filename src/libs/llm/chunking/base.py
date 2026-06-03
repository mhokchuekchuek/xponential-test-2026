"""Base abstraction for text chunking strategies."""

from abc import ABC, abstractmethod
from typing import Any


class BaseChunker(ABC):
    """Abstract base class for text chunking strategies."""

    @abstractmethod
    def split(
        self, text: str, metadata: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """Split text into chunks."""
