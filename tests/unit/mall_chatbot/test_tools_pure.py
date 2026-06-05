"""Unit tests for the pure tool logic: source formatting + deterministic counting.

These paths never touch a vector store, so the count tool is built with
``vector_store=None`` to prove the in-process branches require no backend.
"""

import unittest

from src.mall_chatbot.modules.tools.shop_count import ShopCountTool
from src.mall_chatbot.modules.tools.shop_source_formatter import ShopSourceFormatterTool


class TestSourceFormatter(unittest.TestCase):
    def test_normalize_sources_extracts_fields(self) -> None:
        raw = [{"id": "1", "score": 0.5, "metadata": {"shop_name": "Nike", "text": "t"}}]
        out = ShopSourceFormatterTool.normalize_sources(raw)
        self.assertEqual(out[0]["id"], "1")
        self.assertEqual(out[0]["score"], 0.5)
        self.assertEqual(out[0]["metadata"]["shop_name"], "Nike")
        self.assertEqual(out[0]["text"], "t")

    def test_normalize_sources_handles_missing(self) -> None:
        self.assertEqual(
            ShopSourceFormatterTool.normalize_sources([{}]),
            [{"id": None, "score": None, "metadata": {}, "text": None}],
        )

    def test_format_context_renders_supported_fields(self) -> None:
        formatter = ShopSourceFormatterTool()
        context = formatter.format_context(
            [{"metadata": {"shop_name": "Nike", "mall_name": "ICONSIAM", "category": "Sports"}}]
        )
        self.assertIn("Source 1:", context)
        self.assertIn("shop_name=Nike", context)
        self.assertIn("mall_name=ICONSIAM", context)
        self.assertIn("category=Sports", context)


class TestShopCountToolPure(unittest.TestCase):
    def test_count_sources_dedupes_by_id(self) -> None:
        self.assertEqual(ShopCountTool.count_sources([{"id": "a"}, {"id": "a"}, {"id": "b"}]), 2)

    def test_count_sources_falls_back_to_mall_shop_key(self) -> None:
        sources = [
            {"metadata": {"mall_name": "M", "shop_name": "S"}},
            {"metadata": {"mall_name": "M", "shop_name": "S"}},
        ]
        self.assertEqual(ShopCountTool.count_sources(sources), 1)

    def test_execute_with_prepopulated_sources_needs_no_store(self) -> None:
        tool = ShopCountTool(vector_store=None)  # None proves the store is untouched
        result = tool.execute(sources=[{"id": "a"}, {"id": "b"}])
        self.assertEqual(result["count"], 2)
        self.assertEqual(len(result["sources"]), 2)

    def test_execute_empty_filters_returns_zero(self) -> None:
        tool = ShopCountTool(vector_store=None)
        self.assertEqual(tool.execute(filters={}), {"count": 0, "sources": []})


if __name__ == "__main__":
    unittest.main()
