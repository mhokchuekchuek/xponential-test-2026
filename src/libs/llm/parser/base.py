"""Base abstraction for document parsers."""

from abc import ABC, abstractmethod
from typing import Any


class BaseParser(ABC):
    """Abstract base class for document parsers."""

    @abstractmethod
    def parse(self, path: str, **kwargs) -> dict[str, Any]:
        """Parse document and extract content with metadata."""

    @abstractmethod
    def parse_pages(self, path: str, **kwargs) -> list[dict[str, Any]]:
        """Parse document and return content organized by pages."""
