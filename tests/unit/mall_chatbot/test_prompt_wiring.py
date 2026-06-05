"""Unit tests for mall chatbot prompt rendering and injection."""

import tempfile
import unittest
from pathlib import Path

from src.libs.llm.prompt_manager.local.main import LocalPromptManager
from src.mall_chatbot.modules.agents.mall_answer.main import MallAnswerAgent
from src.mall_chatbot.modules.tools.shop_source_formatter import ShopSourceFormatterTool
from tests.support.fakes import FakeLLM


def _agent(llm: FakeLLM, prompt_manager=None) -> MallAnswerAgent:
    return MallAnswerAgent(
        llm=llm,
        search_tool=None,
        lookup_tool=None,
        count_tool=None,
        source_formatter=ShopSourceFormatterTool(),
        prompt_manager=prompt_manager,
    )


class TestMallAnswerPromptWiring(unittest.TestCase):
    def test_local_prompts_flow_to_llm_generate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            prompt_dir = Path(tmp_dir)
            (prompt_dir / "mall_answer_system.txt").write_text(
                "Custom system prompt.",
                encoding="utf-8",
            )
            (prompt_dir / "mall_answer_user.txt").write_text(
                "Q={query}\nCTX={context}",
                encoding="utf-8",
            )
            llm = FakeLLM()
            agent = _agent(
                llm=llm,
                prompt_manager=LocalPromptManager(prompt_dir=prompt_dir),
            )

            response = agent._generate_answer(
                query="Where is Nike?",
                sources=[{"metadata": {"shop_name": "Nike", "mall_name": "ICONSIAM"}}],
            )

        self.assertEqual(response, llm.canned_response)
        self.assertEqual(llm.calls[0]["system_prompt"], "Custom system prompt.")
        self.assertIn("Q=Where is Nike?", llm.last_prompt)
        self.assertIn("CTX=Source 1:", llm.last_prompt)
        self.assertIn("shop_name=Nike", llm.last_prompt)

    def test_falls_back_to_class_prompts_without_prompt_manager(self) -> None:
        llm = FakeLLM()
        agent = _agent(llm=llm)

        agent._generate_answer(
            query="Where is Nike?",
            sources=[{"metadata": {"shop_name": "Nike"}}],
        )

        self.assertEqual(llm.calls[0]["system_prompt"], MallAnswerAgent.SYSTEM_PROMPT)
        self.assertIn("Question:\nWhere is Nike?", llm.last_prompt)
        self.assertIn("Source records:", llm.last_prompt)

    def test_unknown_template_variable_fails_explicitly(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown prompt variable: missing"):
            MallAnswerAgent._render_prompt_template(
                template="{query} {missing}",
                query="q",
                context="ctx",
            )


if __name__ == "__main__":
    unittest.main()
