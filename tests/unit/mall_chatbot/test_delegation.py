"""Unit tests for the thin delegation layers + request/response schemas.

Workflow -> repository -> service each just forward the call; these tests use
stub agents/repositories (no fakes, no I/O) to prove the wiring and arg-passing.
"""

import unittest

from pydantic import ValidationError

from src.mall_chatbot.api.schemas.chat import ChatRequest, ChatResponse
from src.mall_chatbot.modules.agents.base import BaseAgent
from src.mall_chatbot.modules.workflows.mall_chatbot.main import MallChatbotWorkflow
from src.mall_chatbot.modules.workflows.mall_chatbot.state import create_initial_state
from src.mall_chatbot.repositories.chatbot.base import BaseChatbotRepository
from src.mall_chatbot.repositories.chatbot.main import MallChatbotRepository
from src.mall_chatbot.repositories.checkpointer.memory.main import (
    MemoryCheckpointerRepository,
)
from src.mall_chatbot.usecases.chatbot.main import ChatbotService


class _StubAgent(BaseAgent):
    def __init__(self) -> None:
        self.seen: dict | None = None

    def execute(self, state):
        self.seen = dict(state)
        state["response"] = "stub-answer"
        state["sources"] = [{"id": "x"}]
        return state


class _StubRepo(BaseChatbotRepository):
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def invoke(self, query, thread_id, user_id=None):
        self.calls.append((query, thread_id, user_id))
        return {"response": "repo-answer", "thread_id": thread_id, "sources": [], "steps": []}


class TestInitialState(unittest.TestCase):
    def test_defaults(self) -> None:
        state = create_initial_state("q", thread_id="t1")
        self.assertEqual(state["query"], "q")
        self.assertEqual(state["thread_id"], "t1")
        self.assertEqual(state["plan"], {})
        self.assertEqual(state["sources"], [])
        self.assertIsNone(state["error"])


class TestWorkflowDelegation(unittest.TestCase):
    def test_graph_node_runs_agent_and_records_messages(self) -> None:
        agent = _StubAgent()
        graph = MallChatbotWorkflow(answer_agent=agent).build()
        app = graph.compile()
        out = app.invoke({"query": "hi", "thread_id": "t1", "messages": []})
        self.assertEqual(out["response"], "stub-answer")
        self.assertEqual(agent.seen["query"], "hi")
        # The turn's user + assistant messages are appended to the channel.
        self.assertEqual([type(m).__name__ for m in out["messages"]], [
            "HumanMessage",
            "AIMessage",
        ])


class TestServiceAndRepoDelegation(unittest.TestCase):
    def test_service_forwards_to_repository(self) -> None:
        repo = _StubRepo()
        out = ChatbotService(repository=repo).chat(query="q", thread_id="t", user_id="u")
        self.assertEqual(out["response"], "repo-answer")
        self.assertEqual(repo.calls, [("q", "t", "u")])

    def test_repository_runs_workflow_on_thread(self) -> None:
        repo = MallChatbotRepository(
            workflow=MallChatbotWorkflow(answer_agent=_StubAgent()),
            checkpointer=MemoryCheckpointerRepository(),
        )
        self.assertEqual(repo.invoke(query="q", thread_id="t1")["response"], "stub-answer")


class TestSchemas(unittest.TestCase):
    def test_empty_query_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            ChatRequest(query="", thread_id="t1")

    def test_missing_thread_id_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            ChatRequest(query="hi")

    def test_request_defaults(self) -> None:
        req = ChatRequest(query="hi", thread_id="t1")
        self.assertFalse(req.include_sources)
        self.assertFalse(req.include_steps)

    def test_response_optional_shapes_default_none(self) -> None:
        resp = ChatResponse(response="ok", thread_id="t1")
        self.assertIsNone(resp.sources)
        self.assertIsNone(resp.steps)


if __name__ == "__main__":
    unittest.main()
