"""Base agent interfaces for mall chatbot modules."""

from abc import ABC, abstractmethod

from src.mall_chatbot.modules.workflows.mall_chatbot.state import MallChatbotState


class BaseAgent(ABC):
    """Abstract agent interface."""

    @abstractmethod
    def execute(self, state: MallChatbotState) -> MallChatbotState:
        """Execute the agent against workflow state."""
        pass
