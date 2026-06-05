"""Repository boundary for the mall chatbot."""

from abc import ABC, abstractmethod
from typing import Any


class BaseChatbotRepository(ABC):
    """Abstract repository for chatbot invocation."""

    @abstractmethod
    def invoke(
        self,
        query: str,
        thread_id: str,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        """Invoke the chatbot workflow on a conversation thread."""
        pass
