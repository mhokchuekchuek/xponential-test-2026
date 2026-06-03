"""Base abstraction for configuration management."""

from abc import ABC, abstractmethod
from typing import Any


class BaseConfigManager(ABC):
    """Abstract base class for configuration managers."""

    @abstractmethod
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value by key."""
        pass

    @abstractmethod
    def as_dict(self) -> dict[str, Any]:
        """Get all configuration as a dictionary."""
        pass

    @abstractmethod
    def __getattr__(self, name: str) -> Any:
        """Get configuration value as attribute."""
        pass
