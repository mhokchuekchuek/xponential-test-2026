"""Hermetic integration tests for the /chat FastAPI route.

The real app + route + ChatbotService graph runs through a TestClient, with the
composition-root dependency overridden to a service wired from in-process fakes
(``:memory:`` Qdrant + FakeLLM). No container/network/key is touched.
"""

import unittest

from fastapi.testclient import TestClient

from src.mall_chatbot.api.app import app
from src.mall_chatbot.dependencies.mall_chatbot import get_chatbot_service
from tests.support.fakes import FakeLLM, build_chatbot_service, make_memory_store, seed_shops


class TestChatApiHermetic(unittest.TestCase):
    def setUp(self) -> None:
        self.llm = FakeLLM()
        self.store = make_memory_store("chatbot_api_test")
        seed_shops(self.store, self.llm)
        self.service = build_chatbot_service(self.llm, self.store)
        app.dependency_overrides[get_chatbot_service] = lambda: self.service
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        get_chatbot_service.cache_clear()

    def test_health_endpoint(self) -> None:
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_root_endpoint_describes_api_and_ui(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["service"], "Mall Chatbot API")
        self.assertEqual(body["chat_endpoint"], "/chat")
        self.assertIn("ui", body)

    def test_chat_returns_grounded_answer_and_echoes_thread(self) -> None:
        response = self.client.post(
            "/chat", json={"query": "sports shop in Icon Siam", "thread_id": "t1"}
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["response"])
        self.assertEqual(body["thread_id"], "t1")
        # Sources are withheld unless requested.
        self.assertIsNone(body["sources"])

    def test_include_sources_and_steps_toggles(self) -> None:
        response = self.client.post(
            "/chat",
            json={
                "query": "sports shop in Icon Siam",
                "thread_id": "t1",
                "include_sources": True,
                "include_steps": True,
            },
        )
        body = response.json()
        self.assertIsNotNone(body["sources"])
        names = {s["metadata"]["shop_name"] for s in body["sources"]}
        self.assertEqual(names, {"Nike"})
        self.assertTrue(any(step["name"] == "plan" for step in body["steps"]))

    def test_empty_query_is_rejected(self) -> None:
        response = self.client.post("/chat", json={"query": "", "thread_id": "t1"})
        self.assertEqual(response.status_code, 422)

    def test_missing_thread_id_is_rejected(self) -> None:
        response = self.client.post("/chat", json={"query": "hi"})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
