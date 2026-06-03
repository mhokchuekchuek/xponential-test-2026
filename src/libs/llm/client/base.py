"""Base abstraction for LLM clients."""

from abc import ABC, abstractmethod


class BaseLLM(ABC):
    """Abstract base class for LLM clients."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        **kwargs,
    ) -> str:
        """Generate text completion."""
        pass

    @abstractmethod
    def embed(self, texts: list[str], **kwargs) -> list[list[float]]:
        """Generate embeddings."""
        pass
