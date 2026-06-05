"""Checkpointer repository selector."""

from src.libs.base.selector import BaseToolSelector


class CheckpointerSelector(BaseToolSelector):
    """Selector for conversation-memory checkpointer providers.

    Available providers:
        - memory: process-local LangGraph MemorySaver
        - sqlite: file-backed LangGraph SqliteSaver
    """

    _PROVIDERS = {
        "memory": (
            "src.mall_chatbot.repositories.checkpointer.memory.main."
            "MemoryCheckpointerRepository"
        ),
        "sqlite": (
            "src.mall_chatbot.repositories.checkpointer.sqlite.main."
            "SqliteCheckpointerRepository"
        ),
    }
