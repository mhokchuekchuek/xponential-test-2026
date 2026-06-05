"""Hermetic SQLite checkpointer integration tests."""

from pathlib import Path

from src.mall_chatbot.modules.agents.base import BaseAgent
from src.mall_chatbot.modules.workflows.mall_chatbot.main import MallChatbotWorkflow
from src.mall_chatbot.repositories.chatbot.main import MallChatbotRepository
from src.mall_chatbot.repositories.checkpointer.sqlite.main import (
    SqliteCheckpointerRepository,
)


class _ContextAgent(BaseAgent):
    """Small agent that exposes inherited context without external dependencies."""

    def execute(self, state):
        context = dict(state.get("context") or {})
        count = int(context.get("count", 0)) + 1
        state["context"] = {"count": count}
        state["response"] = f"count={count}"
        state["sources"] = []
        state["steps"] = []
        return state


def _repo(path: Path) -> MallChatbotRepository:
    return MallChatbotRepository(
        workflow=MallChatbotWorkflow(answer_agent=_ContextAgent()),
        checkpointer=SqliteCheckpointerRepository(path=path),
    )


def test_sqlite_checkpointer_persists_context_across_repository_instances(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "checkpoints.sqlite"

    first_repo = _repo(db_path)
    first = first_repo.invoke(query="first", thread_id="thread-1")
    first_repo.checkpointer.close()

    second_repo = _repo(db_path)
    second = second_repo.invoke(query="second", thread_id="thread-1")
    history = second_repo.get_history("thread-1")
    second_repo.checkpointer.close()

    assert first["response"] == "count=1"
    assert second["response"] == "count=2"
    assert [message["role"] for message in history] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]


def test_sqlite_checkpointer_can_clear_thread(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "checkpoints.sqlite")
    repo.invoke(query="first", thread_id="thread-clear")

    assert repo.get_history("thread-clear")

    repo.clear_conversation("thread-clear")

    assert repo.get_history("thread-clear") == []
    repo.checkpointer.close()
