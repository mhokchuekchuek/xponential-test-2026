"""Tests for the Qdrant client filter builder, incl. OR/overnight shape.

Runs against an in-process ``:memory:`` Qdrant so the default test run needs no
network or container.
"""

import unittest
import uuid

from src.libs.database.vector.selector import VectorStoreSelector


def memory_store():
    return VectorStoreSelector.create(
        "qdrant", location=":memory:", collection_name="filters", vector_size=4
    )


class TestQdrantFilters(unittest.TestCase):
    def setUp(self) -> None:
        self.store = memory_store()
        # Three shops: same-day (10:00-22:00), early (08:00-17:00), overnight (22:00-02:00).
        rows = [
            {"shop_name": "DayShop", "open_minutes": 600, "close_minutes": 1320, "cross_midnight": False},
            {"shop_name": "MorningShop", "open_minutes": 480, "close_minutes": 1020, "cross_midnight": False},
            {"shop_name": "NightMarket", "open_minutes": 1320, "close_minutes": 120, "cross_midnight": True},
        ]
        self.store.add(
            embeddings=[[0.1, 0.2, 0.3, 0.4] for _ in rows],
            metadata=rows,
            ids=[str(uuid.uuid4()) for _ in rows],
        )

    def _names(self, results):
        return {r["metadata"]["shop_name"] for r in results}

    def _open_at(self, query):
        return {
            "_or": [
                {"cross_midnight": False, "open_minutes": {"lte": query}, "close_minutes": {"gte": query}},
                {"cross_midnight": True, "_or": [{"open_minutes": {"lte": query}}, {"close_minutes": {"gte": query}}]},
            ]
        }

    def test_exact_filter(self) -> None:
        results = self.store.search([0.1, 0.2, 0.3, 0.4], k=10, filter={"cross_midnight": True})
        self.assertEqual(self._names(results), {"NightMarket"})

    def test_range_filter(self) -> None:
        results = self.store.search([0.1, 0.2, 0.3, 0.4], k=10, filter={"open_minutes": {"lte": 540}})
        self.assertEqual(self._names(results), {"MorningShop"})

    def test_open_at_midday_same_day_shops(self) -> None:
        # 12:00 (720): DayShop (600-1320) and MorningShop (480-1020); not NightMarket.
        results = self.store.search([0.1, 0.2, 0.3, 0.4], k=10, filter=self._open_at(720))
        self.assertEqual(self._names(results), {"DayShop", "MorningShop"})

    def test_open_at_1am_only_overnight(self) -> None:
        # 01:00 (60): only NightMarket via cross-midnight OR clause.
        results = self.store.search([0.1, 0.2, 0.3, 0.4], k=10, filter=self._open_at(60))
        self.assertEqual(self._names(results), {"NightMarket"})

    def test_open_at_2330_overnight_and_dayshop(self) -> None:
        # 23:30 (1410): DayShop closes 22:00 -> no; NightMarket open 22:00 -> yes.
        results = self.store.search([0.1, 0.2, 0.3, 0.4], k=10, filter=self._open_at(1410))
        self.assertEqual(self._names(results), {"NightMarket"})


if __name__ == "__main__":
    unittest.main()
