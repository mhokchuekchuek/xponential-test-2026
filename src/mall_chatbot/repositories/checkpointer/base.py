"""Repository boundary for conversation-memory checkpointers."""

from abc import ABC, abstractmethod
from typing import Any

from langchain_core.messages import BaseMessage
from langgraph.checkpoint.base import BaseCheckpointSaver


class BaseCheckpointerRepository(ABC):
    """Abstract checkpointer repository for short-term conversation memory.

    A checkpointer persists workflow state per ``thread_id`` so that turns
    sharing a thread can read prior messages. The concrete saver is exposed
    through :attr:`checkpointer` for injection at graph-compile time.
    """

    @property
    @abstractmethod
    def checkpointer(self) -> BaseCheckpointSaver:
        """Return the underlying saver for workflow compilation."""
        ...

    def get_messages(self, thread_id: str) -> list[BaseMessage]:
        """Return persisted conversation messages for a thread."""
        tuple_ = self.checkpointer.get_tuple({"configurable": {"thread_id": thread_id}})
        if not tuple_ or not tuple_.checkpoint:
            return []
        channel_values = tuple_.checkpoint.get("channel_values", {})
        return list(channel_values.get("messages", []))

    def get_context(self, thread_id: str) -> dict[str, Any]:
        """Return the prior turn's resolved scope for a thread."""
        tuple_ = self.checkpointer.get_tuple({"configurable": {"thread_id": thread_id}})
        if not tuple_ or not tuple_.checkpoint:
            return {}
        channel_values = tuple_.checkpoint.get("channel_values", {})
        return dict(channel_values.get("context", {}) or {})

    @abstractmethod
    def delete(self, thread_id: str) -> None:
        """Delete persisted memory for a thread."""
        ...
