"""State definitions for the mall chatbot workflow."""

from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class MallChatbotState(TypedDict, total=False):
    """State passed through the mall chatbot workflow.

    ``messages`` is a LangGraph channel: the ``add_messages`` reducer appends
    each turn's messages so a checkpointer can persist conversation history
    across turns that share a ``thread_id``. ``context`` carries the prior
    turn's resolved scope (mall/category/floor/shop) so anaphoric follow-ups
    can inherit it.
    """

    messages: Annotated[list[BaseMessage], add_messages]
    query: str
    thread_id: str | None
    user_id: str | None
    context: dict[str, Any]
    plan: dict[str, Any]
    response: str
    sources: list[dict[str, Any]]
    steps: list[dict[str, Any]]
    error: str | None


def create_initial_state(
    query: str,
    thread_id: str | None = None,
    user_id: str | None = None,
) -> MallChatbotState:
    """Create initial workflow state from a user query."""
    return MallChatbotState(
        messages=[],
        query=query,
        thread_id=thread_id,
        user_id=user_id,
        context={},
        plan={},
        response="",
        sources=[],
        steps=[],
        error=None,
    )
