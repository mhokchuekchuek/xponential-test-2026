"""Mall chatbot repository implementation."""

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage

from src.mall_chatbot.modules.workflows.mall_chatbot.main import MallChatbotWorkflow
from src.mall_chatbot.repositories.chatbot.base import BaseChatbotRepository
from src.mall_chatbot.repositories.checkpointer.base import BaseCheckpointerRepository


class MallChatbotRepository(BaseChatbotRepository):
    """Repository that runs the mall chatbot workflow with conversation memory.

    The graph is compiled once with the checkpointer, so turns sharing a
    ``thread_id`` accumulate conversation memory and inherit the prior turn's
    resolved scope.
    """

    def __init__(
        self,
        workflow: MallChatbotWorkflow,
        checkpointer: BaseCheckpointerRepository,
    ):
        self.workflow = workflow
        self.checkpointer = checkpointer
        self._app = workflow.build().compile(checkpointer=checkpointer.checkpointer)

    def invoke(
        self,
        query: str,
        thread_id: str,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        """Invoke the workflow on ``thread_id`` with conversation memory."""
        config = {"configurable": {"thread_id": thread_id}}
        result = self._app.invoke(
            {
                "query": query,
                "thread_id": thread_id,
                "user_id": user_id,
                "messages": [],
            },
            config=config,
        )
        return dict(result)

    def get_history(self, thread_id: str) -> list[dict[str, str]]:
        """Return the persisted conversation as role/content pairs."""
        history = []
        for message in self.checkpointer.get_messages(thread_id):
            if isinstance(message, HumanMessage):
                role = "user"
            elif isinstance(message, AIMessage):
                role = "assistant"
            else:
                role = "system"
            history.append({"role": role, "content": str(message.content)})
        return history

    def clear_conversation(self, thread_id: str) -> None:
        """Clear persisted conversation memory for a thread."""
        self.checkpointer.delete(thread_id)
