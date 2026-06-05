"""In-memory checkpointer repository."""

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver

from src.mall_chatbot.repositories.checkpointer.base import BaseCheckpointerRepository


class MemoryCheckpointerRepository(BaseCheckpointerRepository):
    """Process-local checkpointer backed by LangGraph ``MemorySaver``.

    Conversation memory lives in the process and is lost on restart. Suitable
    for development, hermetic tests, and single-process deployments.
    """

    def __init__(self) -> None:
        self._checkpointer = MemorySaver()

    @property
    def checkpointer(self) -> BaseCheckpointSaver:
        """Return the underlying ``MemorySaver``."""
        return self._checkpointer

    def delete(self, thread_id: str) -> None:
        """Delete persisted memory for a thread."""
        self._checkpointer.delete_thread(thread_id)
