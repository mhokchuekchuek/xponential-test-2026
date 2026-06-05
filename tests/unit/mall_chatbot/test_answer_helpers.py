"""Unit tests for MallAnswerAgent pure helpers: score filtering + count phrasing."""

import unittest

from src.mall_chatbot.modules.agents.mall_answer.main import MallAnswerAgent, MallQueryPlan


def _agent() -> MallAnswerAgent:
    return MallAnswerAgent(
        llm=None, search_tool=None, lookup_tool=None, count_tool=None, source_formatter=None
    )


class TestFilterByScore(unittest.TestCase):
    def setUp(self) -> None:
        self.agent = _agent()

    def test_all_none_scores_pass_through(self) -> None:
        # Exact-lookup results have no score; they must not be dropped.
        sources = [{"score": None}, {"score": None}]
        self.assertEqual(self.agent._filter_by_score(sources), sources)

    def test_low_scores_dropped_when_scores_present(self) -> None:
        sources = [{"score": 0.9}, {"score": 0.1}]
        self.assertEqual(self.agent._filter_by_score(sources), [{"score": 0.9}])

    def test_empty(self) -> None:
        self.assertEqual(self.agent._filter_by_score([]), [])


class TestFormatCountResponse(unittest.TestCase):
    def setUp(self) -> None:
        self.agent = _agent()

    @staticmethod
    def _plan(**kwargs) -> MallQueryPlan:
        return MallQueryPlan(intent="count", semantic_query="q", filters={}, **kwargs)

    def test_zero_is_unavailable(self) -> None:
        self.assertEqual(
            self.agent._format_count_response(0, self._plan()),
            self.agent.UNAVAILABLE_RESPONSE,
        )

    def test_singular_with_mall_label(self) -> None:
        msg = self.agent._format_count_response(1, self._plan(mall_name="ICONSIAM"))
        self.assertIn("There are 1 matching ICONSIAM shop", msg)

    def test_plural_with_all_labels(self) -> None:
        msg = self.agent._format_count_response(
            3, self._plan(mall_name="Siam Paragon", category="Fashion", floor="1")
        )
        self.assertIn("There are 3 matching Siam Paragon, Fashion, floor 1 shops", msg)


if __name__ == "__main__":
    unittest.main()
