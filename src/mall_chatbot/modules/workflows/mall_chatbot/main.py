"""Mall chatbot workflow."""

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, StateGraph

from src.mall_chatbot.modules.agents.base import BaseAgent
from src.mall_chatbot.modules.workflows.base import BaseWorkflow
from src.mall_chatbot.modules.workflows.mall_chatbot.state import MallChatbotState


class MallChatbotWorkflow(BaseWorkflow):
    """Mall chatbot workflow over a single grounded-answer node.

    ``build()`` returns an uncompiled graph the repository compiles with a
    checkpointer for conversation memory.
    """

    def __init__(self, answer_agent: BaseAgent):
        self.answer_agent = answer_agent

    def build(self) -> StateGraph:
        """Build the uncompiled mall chatbot graph."""
        graph = StateGraph(MallChatbotState)
        graph.add_node("answer", self._answer)
        graph.set_entry_point("answer")
        graph.add_edge("answer", END)
        return graph

    def _answer(self, state: MallChatbotState) -> dict[str, Any]:
        """Run the answer agent and record the turn's messages."""
        result = dict(self.answer_agent.execute(dict(state)))
        return {
            "query": result.get("query", state["query"]),
            "context": result.get("context", {}),
            "plan": result.get("plan", {}),
            "response": result.get("response", ""),
            "sources": result.get("sources", []),
            "steps": result.get("steps", []),
            "error": result.get("error"),
            "messages": [
                HumanMessage(content=state["query"]),
                AIMessage(content=result.get("response", "")),
            ],
        }
