"""Base abstraction for prompt manager tools."""

from abc import ABC, abstractmethod
from typing import Any, Optional


class BasePromptManager(ABC):
    """Abstract base class for prompt manager implementations."""

    @abstractmethod
    def get_prompt(
        self,
        name: str,
        version: Optional[int] = None,
        label: Optional[str] = None,
    ) -> Any:
        """Get a prompt by name."""

    @abstractmethod
    def upload_prompt(
        self,
        name: str,
        prompt: str,
        config: Optional[dict] = None,
        labels: Optional[list] = None,
    ) -> Any:
        """Upload a prompt to the backend."""

    @abstractmethod
    def is_available(self) -> bool:
        """Check if prompt manager backend is available."""
