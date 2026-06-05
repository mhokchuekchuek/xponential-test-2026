"""Unit tests for MallAnswerAgent.plan() — pure, deterministic query planning.

plan() does only regex + alias-table matching with no I/O, so the agent is built
with ``None`` dependencies here: none of these code paths touch the llm/tools.
"""

import unittest

from src.mall_chatbot.modules.agents.mall_answer.main import MallAnswerAgent


def _agent() -> MallAnswerAgent:
    return MallAnswerAgent(
        llm=None, search_tool=None, lookup_tool=None, count_tool=None, source_formatter=None
    )


class TestQueryPlan(unittest.TestCase):
    def setUp(self) -> None:
        self.agent = _agent()

    def test_hybrid_semantic_plus_metadata_filter(self) -> None:
        plan = self.agent.plan("sports shop in Icon Siam")
        self.assertEqual(plan.category, "Sports")
        self.assertEqual(plan.mall_name, "ICONSIAM")
        self.assertEqual(plan.filters, {"mall_name": "ICONSIAM", "category": "Sports"})
        self.assertEqual(plan.intent, "answer")
        self.assertFalse(plan.is_count)
        self.assertIsNone(plan.unavailable_reason)

    def test_count_query(self) -> None:
        plan = self.agent.plan("how many shops in Siam Paragon")
        self.assertTrue(plan.is_count)
        self.assertEqual(plan.intent, "count")
        self.assertEqual(plan.mall_name, "Siam Paragon")

    def test_shop_lookup_intent(self) -> None:
        plan = self.agent.plan("where is Rolex")
        self.assertEqual(plan.shop_name, "Rolex")
        self.assertEqual(plan.intent, "shop_lookup")
        # "rolex" is also a Jewelry category alias, so both exact filters are set.
        self.assertEqual(plan.filters, {"category": "Jewelry", "shop_name": "Rolex"})

    def test_time_after_filter(self) -> None:
        plan = self.agent.plan("which shops are open after 21:00")
        self.assertEqual(plan.time_minutes, 1260)
        self.assertEqual(plan.filters, {"close_minutes": {"gte": 1260}})
        self.assertEqual(plan.intent, "time_answer")

    def test_time_before_filter_am_pm(self) -> None:
        plan = self.agent.plan("shops open before 9am")
        self.assertEqual(plan.filters, {"open_minutes": {"lte": 540}})

    def test_time_at_window_filter(self) -> None:
        plan = self.agent.plan("what is open at 10:30")
        expected = {
            "_or": [
                {
                    "cross_midnight": False,
                    "open_minutes": {"lte": 630},
                    "close_minutes": {"gte": 630},
                },
                {
                    "cross_midnight": True,
                    "_or": [
                        {"open_minutes": {"lte": 630}},
                        {"close_minutes": {"gte": 630}},
                    ],
                },
            ]
        }
        self.assertEqual(plan.filters, expected)

    def test_time_at_1am_uses_cross_midnight_or_filter(self) -> None:
        plan = self.agent.plan("what is open at 1am")
        self.assertEqual(
            plan.filters,
            {
                "_or": [
                    {
                        "cross_midnight": False,
                        "open_minutes": {"lte": 60},
                        "close_minutes": {"gte": 60},
                    },
                    {
                        "cross_midnight": True,
                        "_or": [
                            {"open_minutes": {"lte": 60}},
                            {"close_minutes": {"gte": 60}},
                        ],
                    },
                ]
            },
        )

    def test_floor_extraction(self) -> None:
        self.assertEqual(self.agent.plan("shops on floor G").floor, "G")
        self.assertEqual(self.agent.plan("level 2 shops").floor, "2")

    def test_unsupported_category_is_no_answer(self) -> None:
        plan = self.agent.plan("any sushi restaurant here")
        self.assertEqual(plan.unavailable_reason, "unsupported_category")

    def test_thai_aliases_resolve(self) -> None:
        plan = self.agent.plan("ร้านกีฬาที่ไอคอนสยาม")
        self.assertEqual(plan.category, "Sports")
        self.assertEqual(plan.mall_name, "ICONSIAM")

    def test_thai_shop_alias_resolves(self) -> None:
        plan = self.agent.plan("สตาร์บัคส์เปิดกี่โมง")
        self.assertEqual(plan.shop_name, "Starbucks")
        self.assertEqual(plan.intent, "shop_lookup")

    def test_thai_time_after_3pm_evening_filter(self) -> None:
        plan = self.agent.plan("ร้านไหนยังเปิดหลัง 3 ทุ่ม")
        self.assertEqual(plan.time_minutes, 1260)
        self.assertEqual(plan.filters, {"close_minutes": {"gte": 1260}})

    def test_thai_open_at_1am_uses_cross_midnight_filter(self) -> None:
        plan = self.agent.plan("ร้านไหนเปิดตอนตีหนึ่ง")
        self.assertEqual(plan.time_minutes, 60)
        self.assertEqual(
            plan.filters,
            {
                "_or": [
                    {
                        "cross_midnight": False,
                        "open_minutes": {"lte": 60},
                        "close_minutes": {"gte": 60},
                    },
                    {
                        "cross_midnight": True,
                        "_or": [
                            {"open_minutes": {"lte": 60}},
                            {"close_minutes": {"gte": 60}},
                        ],
                    },
                ]
            },
        )

    def test_thai_unsupported_category_is_no_answer(self) -> None:
        plan = self.agent.plan("มีร้านซูชิในไอคอนสยามไหม")
        self.assertEqual(plan.unavailable_reason, "unsupported_category")

    def test_has_only_exact_filters(self) -> None:
        self.assertTrue(
            MallAnswerAgent._has_only_exact_filters({"mall_name": "X", "category": "Y"})
        )
        self.assertFalse(
            MallAnswerAgent._has_only_exact_filters({"open_minutes": {"gte": 600}})
        )
        self.assertFalse(MallAnswerAgent._has_only_exact_filters({"_or": []}))


class TestQueryPlanContextInheritance(unittest.TestCase):
    """plan(context=...) inherits prior scope only for anaphoric follow-ups."""

    def setUp(self) -> None:
        self.agent = _agent()

    def test_followup_inherits_prior_mall(self) -> None:
        plan = self.agent.plan(
            "which of those are open after 9pm?",
            context={"mall_name": "ICONSIAM"},
        )
        self.assertEqual(plan.mall_name, "ICONSIAM")
        self.assertEqual(plan.filters.get("mall_name"), "ICONSIAM")
        self.assertEqual(plan.filters.get("close_minutes"), {"gte": 1260})

    def test_followup_narrows_inherited_category(self) -> None:
        plan = self.agent.plan(
            "which of those are in Icon Siam?",
            context={"category": "Sports"},
        )
        self.assertEqual(plan.category, "Sports")
        self.assertEqual(plan.mall_name, "ICONSIAM")
        self.assertEqual(
            plan.filters, {"mall_name": "ICONSIAM", "category": "Sports"}
        )

    def test_explicit_slot_overrides_inherited_scope(self) -> None:
        plan = self.agent.plan(
            "which sports shops are in Siam Paragon?",
            context={"mall_name": "ICONSIAM"},
        )
        # An explicit mall in the query wins over inherited context.
        self.assertEqual(plan.mall_name, "Siam Paragon")

    def test_non_followup_ignores_context(self) -> None:
        plan = self.agent.plan(
            "which sports shops are available?",
            context={"mall_name": "ICONSIAM"},
        )
        # No anaphora -> do not inherit the prior mall scope.
        self.assertIsNone(plan.mall_name)

    def test_no_context_is_noop(self) -> None:
        plan = self.agent.plan("which of those are open after 9pm?")
        self.assertIsNone(plan.mall_name)


if __name__ == "__main__":
    unittest.main()
