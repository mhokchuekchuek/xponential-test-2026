"""Hermetic integration tests for the mall chatbot agent.

The real MallAnswerAgent stack (plan -> tools -> retrieval -> grounded answer)
runs end-to-end against in-process fakes: a ``:memory:`` Qdrant seeded with the
canonical 12-shop dataset and a deterministic FakeLLM. No container, network, or
API key is touched, so this runs in the default suite. It proves the agent-layer
success criteria from requirements/agent-layer/business-requirement.md:
grounded hybrid retrieval, explicit no-answer, deterministic (non-LLM) counting,
shop-attribute lookup, and numeric time-range filtering.
"""

import unittest

from src.mall_chatbot.modules.workflows.mall_chatbot.state import create_initial_state
from tests.support.fakes import (
    FakeLLM,
    OVERNIGHT_DOC,
    SHOP_DOCS,
    build_agent,
    make_memory_store,
    seed_shops,
)


class TestAgentHermetic(unittest.TestCase):
    def setUp(self) -> None:
        self.llm = FakeLLM()
        self.store = make_memory_store("chatbot_agent_test")
        seed_shops(self.store, self.llm)
        self.agent = build_agent(self.llm, self.store)

    def _run(self, query: str) -> dict:
        return self.agent.execute(create_initial_state(query))

    def test_hybrid_query_answers_with_nike_only(self) -> None:
        state = self._run("sports shop in Icon Siam")
        names = {s["metadata"]["shop_name"] for s in state["sources"]}
        self.assertEqual(names, {"Nike"})
        # The grounded answer is synthesized by exactly one LLM call.
        self.assertEqual(self.llm.generate_count, 1)
        self.assertEqual(state["response"], self.llm.canned_response)

    def test_no_answer_is_explicit_and_skips_llm(self) -> None:
        state = self._run("any sushi restaurant in ICONSIAM")
        self.assertEqual(state["response"], self.agent.UNAVAILABLE_RESPONSE)
        self.assertEqual(state["sources"], [])
        # No hallucination path: the LLM is never asked to answer.
        self.assertEqual(self.llm.generate_count, 0)

    def test_count_is_deterministic_without_llm(self) -> None:
        state = self._run("how many shops in Siam Paragon")
        self.assertIn("There are 4", state["response"])
        self.assertIn("Siam Paragon", state["response"])
        # Counts come from the store, not from the model inventing a number.
        self.assertEqual(self.llm.generate_count, 0)

    def test_shop_attribute_lookup_returns_correct_floor(self) -> None:
        state = self._run("where is Rolex")
        rolex = [s for s in state["sources"] if s["metadata"]["shop_name"] == "Rolex"]
        self.assertTrue(rolex)
        self.assertEqual(rolex[0]["metadata"]["floor"], "M")

    def test_time_range_query_uses_numeric_metadata(self) -> None:
        state = self._run("which shops are open after 21:00")
        self.assertEqual(len(state["sources"]), 11)
        self.assertTrue(state["sources"])
        for source in state["sources"]:
            self.assertGreaterEqual(source["metadata"]["close_minutes"], 1260)
            self.assertIn(source["metadata"]["shop_name"], state["response"])
        self.assertEqual(self.llm.generate_count, 0)

    def test_open_at_query_uses_cross_midnight_filter(self) -> None:
        store = make_memory_store("chatbot_agent_overnight_test")
        seed_shops(store, self.llm, docs=SHOP_DOCS + [OVERNIGHT_DOC])
        agent = build_agent(self.llm, store)

        state = agent.execute(create_initial_state("what is open at 1am"))

        names = {s["metadata"]["shop_name"] for s in state["sources"]}
        self.assertEqual(names, {"Night Market"})

    def test_thai_hybrid_query_returns_thai_deterministic_list(self) -> None:
        state = self._run("ร้านกีฬาที่ไอคอนสยามมีอะไรบ้าง")
        names = {s["metadata"]["shop_name"] for s in state["sources"]}
        self.assertEqual(names, {"Nike"})
        self.assertIn("Nike", state["response"])
        self.assertIn("ICONSIAM", state["response"])
        self.assertIn("ชั้น", state["response"])

    def test_thai_count_is_deterministic_without_llm(self) -> None:
        state = self._run("Siam Paragon มีกี่ร้าน")
        self.assertIn("4", state["response"])
        self.assertIn("ร้าน", state["response"])
        self.assertEqual(self.llm.generate_count, 0)

    def test_thai_no_answer_is_explicit_and_skips_llm(self) -> None:
        state = self._run("มีร้านซูชิในไอคอนสยามไหม")
        self.assertEqual(state["response"], "ไม่พบข้อมูลนี้ในข้อมูลร้านค้าที่มี")
        self.assertEqual(state["sources"], [])
        self.assertEqual(self.llm.generate_count, 0)


if __name__ == "__main__":
    unittest.main()
