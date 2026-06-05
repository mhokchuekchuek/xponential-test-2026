"""Hermetic integration tests for multi-turn conversation memory.

The real workflow -> repository graph is compiled with a LangGraph
``MemoryCheckpointerRepository`` and exercised across turns that share a
``thread_id``. Proves two things end-to-end against in-process fakes (no
container/network/key):

1. Conversation history persists per thread (the checkpointer accumulates
   ``messages``).
2. An anaphoric follow-up ("which of those ...") inherits the prior turn's
   resolved scope so it refines the previous selection instead of restarting.
"""

import unittest

from src.mall_chatbot.modules.workflows.mall_chatbot.main import MallChatbotWorkflow
from src.mall_chatbot.repositories.chatbot.main import MallChatbotRepository
from src.mall_chatbot.repositories.checkpointer.memory.main import (
    MemoryCheckpointerRepository,
)
from tests.support.fakes import FakeLLM, build_agent, make_memory_store, seed_shops


class TestMultiTurnMemory(unittest.TestCase):
    def setUp(self) -> None:
        self.llm = FakeLLM()
        self.store = make_memory_store("chatbot_multi_turn_test")
        seed_shops(self.store, self.llm)
        workflow = MallChatbotWorkflow(answer_agent=build_agent(self.llm, self.store))
        self.checkpointer = MemoryCheckpointerRepository()
        self.repo = MallChatbotRepository(
            workflow=workflow,
            checkpointer=self.checkpointer,
        )

    def _names(self, result: dict) -> set[str]:
        return {source["metadata"]["shop_name"] for source in result["sources"]}

    def test_followup_inherits_prior_scope(self) -> None:
        first = self.repo.invoke(query="Which shops are in Icon Siam?", thread_id="t1")
        self.assertEqual(
            self._names(first), {"Nike", "Apple Store", "Starbucks", "Uniqlo"}
        )

        # "those" must inherit the ICONSIAM scope from turn 1; all four close 22:00.
        second = self.repo.invoke(
            query="Which of those are open after 9pm?", thread_id="t1"
        )
        self.assertEqual(second["plan"]["filters"].get("mall_name"), "ICONSIAM")
        self.assertEqual(
            self._names(second), {"Nike", "Apple Store", "Starbucks", "Uniqlo"}
        )

    def test_followup_narrows_inherited_scope(self) -> None:
        self.repo.invoke(query="Which sports shops are available?", thread_id="t2")
        # "of those" = the sports shops; narrowing to ICONSIAM keeps Nike only.
        second = self.repo.invoke(
            query="Which of those are in Icon Siam?", thread_id="t2"
        )
        self.assertEqual(self._names(second), {"Nike"})

    def test_history_persists_across_turns_per_thread(self) -> None:
        self.repo.invoke(query="Which shops are in Icon Siam?", thread_id="t3")
        self.repo.invoke(query="Which of those are open after 9pm?", thread_id="t3")

        history = self.repo.get_history("t3")
        self.assertEqual([message["role"] for message in history], [
            "user",
            "assistant",
            "user",
            "assistant",
        ])
        self.assertEqual(history[0]["content"], "Which shops are in Icon Siam?")

    def test_threads_are_isolated(self) -> None:
        self.repo.invoke(query="Which shops are in Icon Siam?", thread_id="a")
        # A fresh thread has no inherited scope, so a bare pronoun query is not
        # treated as a follow-up and stays unscoped.
        other = self.repo.invoke(
            query="Which of those are open after 9pm?", thread_id="b"
        )
        self.assertIsNone(other["plan"]["filters"].get("mall_name"))
        self.assertEqual(self.repo.get_history("b")[0]["content"][:5], "Which")
        self.assertEqual(len(self.repo.get_history("a")), 2)

    def test_clear_conversation_resets_thread(self) -> None:
        self.repo.invoke(query="Which shops are in Icon Siam?", thread_id="t4")
        self.assertEqual(len(self.repo.get_history("t4")), 2)
        self.repo.clear_conversation("t4")
        self.assertEqual(self.repo.get_history("t4"), [])


if __name__ == "__main__":
    unittest.main()
