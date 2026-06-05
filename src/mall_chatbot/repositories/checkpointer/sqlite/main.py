"""SQLite checkpointer repository."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.sqlite import SqliteSaver

from src.mall_chatbot.repositories.checkpointer.base import BaseCheckpointerRepository


class SqliteCheckpointerRepository(BaseCheckpointerRepository):
    """File-backed LangGraph checkpointer for durable conversation memory."""

    def __init__(self, path: str | Path = ".runtime/mall_chatbot_checkpoints.sqlite"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._checkpointer = SqliteSaver(self._conn)
        self._checkpointer.setup()

    @property
    def checkpointer(self) -> BaseCheckpointSaver:
        """Return the underlying ``SqliteSaver``."""
        return self._checkpointer

    def delete(self, thread_id: str) -> None:
        """Delete persisted memory for a thread."""
        self._checkpointer.delete_thread(thread_id)

    def close(self) -> None:
        """Close the backing SQLite connection."""
        self._conn.close()
