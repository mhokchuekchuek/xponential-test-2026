"""Mall chatbot use case service."""

from typing import Any

from src.mall_chatbot.repositories.chatbot.base import BaseChatbotRepository


class ChatbotService:
    """Application service for mall chatbot requests."""

    def __init__(self, repository: BaseChatbotRepository):
        self.repository = repository

    def chat(
        self,
        query: str,
        thread_id: str,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        """Run a chat query through the repository boundary."""
        return self.repository.invoke(
            query=query,
            thread_id=thread_id,
            user_id=user_id,
        )
