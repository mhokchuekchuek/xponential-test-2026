"""Hermetic integration tests for the ingestion pipeline.

These run the real pipeline and real stages end-to-end, but against in-process
fakes: an in-memory Qdrant store (``:memory:``) and a deterministic fake
embedder. No Qdrant container or litellm/OpenAI service is touched, so they run
in the default suite. They assert the non-destructive data contract from
``requirements/data-ingestion/pipelines/``: every source row is preserved and
becomes exactly one document, validator produces corrections instead of dropping
rows, and time/overnight metadata is derived for range queries.

Live integration against real Qdrant + litellm/OpenAI lives in the sibling
``tests/integration/ingestor/test_pipeline_live.py`` and is opt-in
(``RUN_INGESTOR_LIVE_INTEGRATION=1``).
"""

import os
import sys
import tempfile
import types
import unittest
import uuid

import pandas as pd

from src.ingestor.main import run
from src.ingestor.pipeline.main import Pipeline
from src.ingestor.stages.base import BaseStage
from src.ingestor.stages.feature_builder.main import FeatureBuilderStage
from src.ingestor.stages.loader.main import LoaderStage
from src.ingestor.stages.normalizer.main import NormalizerStage
from src.ingestor.stages.selector import StageSelector
from src.ingestor.stages.validator.main import ValidatorStage
from src.ingestor.stages.writer.main import WriterStage
from src.libs.database.vector.selector import VectorStoreSelector
from src.libs.llm.client.base import BaseLLM


CANONICAL_MALLS = ["ICONSIAM", "Siam Center", "Siam Paragon"]

# The provided 12-row source plus the required overnight test fixture from
# data-shape.md (Night Market 22:00-02:00). The overnight row lives only in the
# test, not in data/shops.csv.
SOURCE_ROWS = [
    {"mall_name": "Icon Siam", "shop_name": "Nike", "category": "Sports", "floor": "1", "description": "Athletic footwear and apparel.", "open_time": "10:00 AM", "close_time": "10:00 PM"},
    {"mall_name": "icon-siam", "shop_name": "Apple Store", "category": "Electronics", "floor": "2", "description": "Premium electronics and gadgets.", "open_time": "10am", "close_time": "10pm"},
    {"mall_name": "ICONSIAM", "shop_name": "Starbucks", "category": "Cafe", "floor": "G", "description": "Coffee and pastries.", "open_time": "08:00", "close_time": "22:00"},
    {"mall_name": "Siam Center", "shop_name": "Zara", "category": "Fashion", "floor": "1", "description": "Latest fashion trends.", "open_time": "10:00", "close_time": "22:00"},
    {"mall_name": "Siam-Center", "shop_name": "Sephora", "category": "Beauty", "floor": "G", "description": "Cosmetics and beauty products.", "open_time": "10:00 AM", "close_time": "10:00 PM"},
    {"mall_name": "Siam Center", "shop_name": "Adidas", "category": "Sports", "floor": "2", "description": "Sports apparel and shoes.", "open_time": "9.30", "close_time": "21.30"},
    {"mall_name": "Siam Paragon", "shop_name": "Kinokuniya", "category": "Books", "floor": "3", "description": "Large selection of books and magazines.", "open_time": "10:00", "close_time": "22:00"},
    {"mall_name": "SiamParagon", "shop_name": "Gourmet Market", "category": "Supermarket", "floor": "G", "description": "Premium groceries.", "open_time": "0900", "close_time": "2200"},
    {"mall_name": "Siam Paragon", "shop_name": "Rolex", "category": "Jewelry", "floor": "M", "description": "Luxury watches.", "open_time": "11:00 AM", "close_time": "8:00 PM"},
    {"mall_name": "Icon Siam", "shop_name": "Uniqlo", "category": "Fashion", "floor": "3", "description": "Casual wear.", "open_time": "10am", "close_time": "10:00 PM"},
    {"mall_name": "Siam Center", "shop_name": "Lush", "category": "Beauty", "floor": "1", "description": "Handmade cosmetics.", "open_time": "10:00", "close_time": "10pm"},
    {"mall_name": "Siam Paragon", "shop_name": "H&M", "category": "Fashion", "floor": "1", "description": "Affordable fashion.", "open_time": "10.00", "close_time": "22.00"},
    {"mall_name": "Siam Paragon", "shop_name": "Night Market", "category": "Food", "floor": "G", "description": "Late-night food stalls.", "open_time": "10:00 PM", "close_time": "2:00 AM"},
]


class FakeEmbedder(BaseLLM):
    """Deterministic in-process embedder; same text -> same vector."""

    def generate(self, prompt: str, system_prompt: str | None = None, **kwargs) -> str:
        return prompt

    def embed(self, texts: list[str], **kwargs) -> list[list[float]]:
        embeddings = []
        for text in texts:
            base = float((sum(ord(ch) for ch in text) % 100) / 100)
            embeddings.append([base, base + 0.1, base + 0.2, base + 0.3])
        return embeddings


def make_memory_store(collection: str) -> object:
    return VectorStoreSelector.create(
        "qdrant",
        location=":memory:",
        collection_name=collection,
        vector_size=4,
    )


def seed_reference(store, malls: list[str]) -> None:
    """Seed canonical mall_name payload values into a reference collection."""
    store.add(
        embeddings=[[0.0, 0.0, 0.0, 0.0] for _ in malls],
        metadata=[{"mall_name": mall} for mall in malls],
        ids=[str(uuid.uuid4()) for _ in malls],
    )


class TestPipelineContract(unittest.TestCase):
    """In-process contract checks (Qdrant :memory: + fake embedder)."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.csv_path = os.path.join(self.tmp_dir.name, "shops.csv")
        pd.DataFrame(SOURCE_ROWS).to_csv(self.csv_path, index=False)

        # Separate collections: writer target (clean) and seeded mall reference.
        self.vector_store = make_memory_store("test_shops")
        self.reference = make_memory_store("test_reference")
        seed_reference(self.reference, CANONICAL_MALLS)

        self.modules = {
            "embedding": FakeEmbedder(),
            "vector_store": self.vector_store,
            "mall_reference": self.reference,
        }
        self.config = self._config(self.csv_path)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    @staticmethod
    def _config(path: str) -> dict:
        return {
            "pipeline": {
                "stages": [
                    {"name": "loader", "enabled": True, "args": {"provider": "csv", "path": path}},
                    {"name": "validator", "enabled": True, "args": {"schema_ref": "shop", "modules": ["mall_reference"]}},
                    {"name": "normalizer", "enabled": True, "args": {"schema_ref": "shop"}},
                    {"name": "feature_builder", "enabled": True, "args": {"document_ref": "shop_document"}},
                    {"name": "writer", "enabled": True, "args": {"modules": ["embedding", "vector_store"], "payload_index_ref": "shop_payload_indexes"}},
                ]
            },
            "modules": {},
            "schemas": {
                "shop": {
                    "fields": {
                        "mall_name": {"type": "mall", "required": True},
                        "shop_name": {"type": "text", "required": True},
                        "category": {"type": "text"},
                        "floor": {"type": "floor"},
                        "description": {"type": "text"},
                        "open_time": {"type": "time"},
                        "close_time": {"type": "time"},
                    }
                }
            },
            "documents": {
                "shop_document": {
                    "id_from": ["mall_name", "shop_name"],
                    "fallback_id_from": ["_source_row_number"],
                    "metadata": [
                        "mall_name", "shop_name", "category", "floor", "description",
                        "open_time", "close_time", "validation_status", "validation_warnings",
                    ],
                    "include_time_minutes": True,
                    "include_cross_midnight": True,
                    "embed_text": {
                        "fields": ["shop_name", "category", "mall_name", "floor", "description", "open_time", "close_time"],
                        "separator": " | ",
                    },
                }
            },
            "payload_indexes": {
                "shop_payload_indexes": {
                    "mall_name": "keyword", "shop_name": "keyword", "category": "keyword",
                    "floor": "keyword", "open_minutes": "integer", "close_minutes": "integer",
                    "cross_midnight": "bool",
                }
            },
        }

    def _count_points(self) -> int:
        return self.vector_store.client.count(
            collection_name=self.vector_store.collection_name, exact=True
        ).count

    def _doc(self, ctx, shop_name):
        return next(d for d in ctx["documents"] if d["metadata"].get("shop_name") == shop_name)

    # ── non-destructive contract ──────────────────────────────────

    def test_every_source_row_is_preserved_and_written(self) -> None:
        success, ctx = run(config=self.config, modules=self.modules)
        self.assertTrue(success)

        self.assertEqual(len(ctx["raw_df"]), len(SOURCE_ROWS))
        self.assertEqual(len(ctx["df"]), len(SOURCE_ROWS))
        self.assertEqual(len(ctx["documents"]), len(SOURCE_ROWS))
        self.assertEqual(ctx["written"], len(SOURCE_ROWS))
        self.assertEqual(self._count_points(), len(SOURCE_ROWS))
        # Validator must not drop rows: no rejected bucket.
        self.assertNotIn("rejected", ctx)

    def test_validator_produces_mall_corrections_via_reference(self) -> None:
        _, ctx = run(config=self.config, modules=self.modules)
        corrections = ctx["corrections"]["mall_name"]
        self.assertEqual(corrections["Icon Siam"], "ICONSIAM")
        self.assertEqual(corrections["icon-siam"], "ICONSIAM")
        self.assertEqual(corrections["Siam-Center"], "Siam Center")
        self.assertEqual(corrections["SiamParagon"], "Siam Paragon")
        # Already-canonical values need no correction entry.
        self.assertNotIn("ICONSIAM", corrections)

    def test_normalizer_applies_canonical_mall_names(self) -> None:
        _, ctx = run(config=self.config, modules=self.modules)
        self.assertEqual(self._doc(ctx, "Apple Store")["metadata"]["mall_name"], "ICONSIAM")
        self.assertEqual(self._doc(ctx, "Sephora")["metadata"]["mall_name"], "Siam Center")
        self.assertEqual(self._doc(ctx, "Gourmet Market")["metadata"]["mall_name"], "Siam Paragon")

    def test_document_metadata_and_time_minutes(self) -> None:
        _, ctx = run(config=self.config, modules=self.modules)
        nike = self._doc(ctx, "Nike")
        self.assertEqual(nike["metadata"]["mall_name"], "ICONSIAM")
        self.assertEqual(nike["metadata"]["open_time"], "10:00")
        self.assertEqual(nike["metadata"]["close_time"], "22:00")
        self.assertEqual(nike["metadata"]["open_minutes"], 600)
        self.assertEqual(nike["metadata"]["close_minutes"], 1320)
        self.assertFalse(nike["metadata"]["cross_midnight"])
        self.assertIn("Nike | Sports | ICONSIAM", nike["embed_text"])

    def test_overnight_fixture_derives_cross_midnight(self) -> None:
        _, ctx = run(config=self.config, modules=self.modules)
        night = self._doc(ctx, "Night Market")
        self.assertEqual(night["metadata"]["open_time"], "22:00")
        self.assertEqual(night["metadata"]["close_time"], "02:00")
        self.assertEqual(night["metadata"]["open_minutes"], 1320)
        self.assertEqual(night["metadata"]["close_minutes"], 120)
        self.assertTrue(night["metadata"]["cross_midnight"])

    def test_idempotent_rerun_keeps_same_ids_and_count(self) -> None:
        _, first = run(config=self.config, modules=self.modules)
        first_ids = sorted(doc["id"] for doc in first["documents"])
        _, second = run(config=self.config, modules=self.modules)
        second_ids = sorted(doc["id"] for doc in second["documents"])
        self.assertEqual(second_ids, first_ids)
        self.assertEqual(self._count_points(), len(SOURCE_ROWS))

    def test_document_id_is_uuid5_of_canonical_natural_key(self) -> None:
        # Idempotency is not luck: the id is a deterministic uuid5 of the
        # *canonical* (post-correction) "mall_name|shop_name" key, so a
        # variant raw mall ("Icon Siam") collapses onto the canonical id.
        _, ctx = run(config=self.config, modules=self.modules)
        expected = str(uuid.uuid5(uuid.NAMESPACE_URL, "ICONSIAM|Nike"))
        self.assertEqual(self._doc(ctx, "Nike")["id"], expected)

    def test_raw_df_preserves_pre_normalization_values(self) -> None:
        # Traceability contract: normalizer must keep the raw, pre-correction
        # values in ctx["raw_df"] while ctx["df"] holds the canonical forms.
        _, ctx = run(config=self.config, modules=self.modules)
        raw_malls = set(ctx["raw_df"]["mall_name"])
        self.assertTrue({"Icon Siam", "icon-siam", "Siam-Center"} <= raw_malls)
        # The normalized frame has collapsed those variants to canonical.
        self.assertEqual(set(ctx["df"]["mall_name"]), set(CANONICAL_MALLS))

    # ── retrieval-shaped queries on the written payload ───────────

    def test_hybrid_and_exact_filters(self) -> None:
        run(config=self.config, modules=self.modules)
        results = self.vector_store.search(
            query_embedding=[0.1, 0.2, 0.3, 0.4], k=5,
            filter={"mall_name": "ICONSIAM", "category": "Sports"},
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["metadata"]["shop_name"], "Nike")

    def test_same_day_time_range_filter(self) -> None:
        run(config=self.config, modules=self.modules)
        # Shops open by 09:00 (open_minutes <= 540): Starbucks (480), Gourmet Market (540).
        results = self.vector_store.search(
            query_embedding=[0.1, 0.2, 0.3, 0.4], k=20,
            filter={"open_minutes": {"lte": 540}},
        )
        names = {r["metadata"]["shop_name"] for r in results}
        self.assertEqual(names, {"Starbucks", "Gourmet Market"})

    def test_open_at_query_matches_overnight_with_or_filter(self) -> None:
        run(config=self.config, modules=self.modules)
        # "Open at 01:00" (60 min): same-day open<=60<=close OR cross-midnight
        # (open<=60 OR close>=60). Only Night Market qualifies at 01:00.
        query = 60
        or_filter = {
            "_or": [
                {"cross_midnight": False, "open_minutes": {"lte": query}, "close_minutes": {"gte": query}},
                {"cross_midnight": True, "_or": [{"open_minutes": {"lte": query}}, {"close_minutes": {"gte": query}}]},
            ]
        }
        results = self.vector_store.search(
            query_embedding=[0.1, 0.2, 0.3, 0.4], k=20, filter=or_filter
        )
        names = {r["metadata"]["shop_name"] for r in results}
        self.assertEqual(names, {"Night Market"})


class TestNonDestructivePartialFailure(unittest.TestCase):
    """A blank required field is reported but the row is still written."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.csv_path = os.path.join(self.tmp_dir.name, "shops.csv")
        rows = [
            {"mall_name": "Icon Siam", "shop_name": "Nike", "category": "Sports", "floor": "1", "description": "Shoes.", "open_time": "10:00 AM", "close_time": "10:00 PM"},
            {"mall_name": "Siam Center", "shop_name": "", "category": "Sports", "floor": "2", "description": "Blank shop name.", "open_time": "9.30", "close_time": "21.30"},
        ]
        pd.DataFrame(rows).to_csv(self.csv_path, index=False)
        self.vector_store = make_memory_store("test_shops_partial")
        self.reference = make_memory_store("test_reference_partial")
        seed_reference(self.reference, CANONICAL_MALLS)
        self.modules = {
            "embedding": FakeEmbedder(),
            "vector_store": self.vector_store,
            "mall_reference": self.reference,
        }
        self.config = TestPipelineContract._config(self.csv_path)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_blank_required_field_is_reported_not_dropped(self) -> None:
        success, ctx = run(config=self.config, modules=self.modules)
        self.assertTrue(success)
        # Both rows preserved and written.
        self.assertEqual(len(ctx["df"]), 2)
        self.assertEqual(ctx["written"], 2)
        # The blank shop_name is reported as a validation issue.
        shop_issues = ctx["validation_report"]["shop_name"]["issues"]
        self.assertEqual(len(shop_issues), 1)
        self.assertEqual(shop_issues[0]["code"], "required_blank")


class TestStageContracts(unittest.TestCase):
    NESTED_SCHEMA = {"fields": {"mall_name": {"type": "mall", "required": True}, "shop_name": {"type": "text", "required": True}}}

    def test_missing_ctx_inputs_short_circuit(self) -> None:
        self.assertFalse(ValidatorStage(args={"schema": self.NESTED_SCHEMA}).process({}))
        self.assertFalse(NormalizerStage(args={"schema": self.NESTED_SCHEMA}).process({}))
        self.assertFalse(FeatureBuilderStage(args={}).process({}))
        self.assertFalse(WriterStage(args={"modules": ["embedding"]}).process({}))

    def test_normalizer_requires_corrections(self) -> None:
        stage = NormalizerStage(args={"schema": self.NESTED_SCHEMA})
        # df present but no corrections -> short-circuit.
        self.assertFalse(stage.process({"df": pd.DataFrame({"mall_name": ["X"], "shop_name": ["Y"]})}))

    def test_loader_unreadable_path_short_circuits(self) -> None:
        stage = LoaderStage(args={"provider": "csv", "path": "/tmp/missing.csv"})
        self.assertFalse(stage.process({}))

    def test_validator_missing_schema_column_fails_fast(self) -> None:
        stage = ValidatorStage(args={"schema": self.NESTED_SCHEMA})
        ctx = {"df": pd.DataFrame({"mall_name": ["ICONSIAM"]})}
        self.assertFalse(stage.process(ctx))

    def test_validator_preserves_rows(self) -> None:
        stage = ValidatorStage(args={"schema": self.NESTED_SCHEMA})
        ctx = {"df": pd.DataFrame({"mall_name": ["ICONSIAM", ""], "shop_name": ["Nike", "Zara"]})}
        self.assertTrue(stage.process(ctx))
        self.assertEqual(len(ctx["df"]), 2)
        self.assertIn("validation_report", ctx)
        self.assertIn("corrections", ctx)


class TestDataQualityTraceability(unittest.TestCase):
    """A row with bad data still flows through and is written *with trace*.

    This is the contract guarantee the happy-path tests skip: an unknown mall
    (with an empty reference, exercising the batch-canonical fallback) plus an
    unparseable open_time. Nothing is dropped; the issue travels into the
    written payload as ``validation_status`` / ``validation_warnings``.
    """

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.csv_path = os.path.join(self.tmp_dir.name, "shops.csv")
        rows = [
            {"mall_name": "Night Bazaar", "shop_name": "Foo", "category": "Food", "floor": "1", "description": "Bad time.", "open_time": "banana", "close_time": "22:00"},
            {"mall_name": "night-bazaar", "shop_name": "Bar", "category": "Food", "floor": "2", "description": "Variant mall.", "open_time": "10am", "close_time": "10pm"},
        ]
        pd.DataFrame(rows).to_csv(self.csv_path, index=False)
        self.vector_store = make_memory_store("test_shops_dq")
        # Empty reference (NOT seeded): forces the batch-canonical fallback.
        self.reference = make_memory_store("test_reference_dq")
        self.modules = {
            "embedding": FakeEmbedder(),
            "vector_store": self.vector_store,
            "mall_reference": self.reference,
        }
        self.config = TestPipelineContract._config(self.csv_path)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def _doc(self, ctx, shop_name):
        return next(d for d in ctx["documents"] if d["metadata"].get("shop_name") == shop_name)

    def test_empty_reference_falls_back_to_batch_canonical(self) -> None:
        _, ctx = run(config=self.config, modules=self.modules)
        # First non-blank value seen for the group is canonical for the run.
        self.assertEqual(ctx["corrections"]["mall_name"]["night-bazaar"], "Night Bazaar")
        self.assertEqual(set(ctx["df"]["mall_name"]), {"Night Bazaar"})

    def test_bad_data_row_is_written_with_trace_metadata(self) -> None:
        success, ctx = run(config=self.config, modules=self.modules)
        self.assertTrue(success)
        # Non-destructive: both rows survive to the vector store.
        self.assertEqual(ctx["written"], 2)

        foo = self._doc(ctx, "Foo")["metadata"]
        self.assertEqual(foo["validation_status"], "warning")
        self.assertIn("unparseable_time", foo["validation_warnings"])
        self.assertIn("unknown_mall", foo["validation_warnings"])
        # Unparseable time is dropped from payload, not guessed.
        self.assertNotIn("open_time", foo)
        self.assertNotIn("open_minutes", foo)
        # The parseable half of the row is still derived.
        self.assertEqual(foo["close_minutes"], 1320)

        # A clean row carries an "ok" status and full time metadata.
        bar = self._doc(ctx, "Bar")["metadata"]
        self.assertEqual(bar["validation_status"], "ok")
        self.assertEqual(bar["open_minutes"], 600)


class TestPipelineShortCircuit(unittest.TestCase):
    """A stage returning False halts the pipeline; downstream stages don't run."""

    def setUp(self) -> None:
        self.module_name = "tests.integration.ingestor.short_circuit_stages"
        module = types.ModuleType(self.module_name)

        class OkStage(BaseStage):
            @property
            def name(self):
                return "ok"

            def process(self, ctx):
                ctx.setdefault("ran", []).append("ok")
                return True

        class FailStage(BaseStage):
            @property
            def name(self):
                return "fail"

            def process(self, ctx):
                ctx.setdefault("ran", []).append("fail")
                return False

        class AfterStage(BaseStage):
            @property
            def name(self):
                return "after"

            def process(self, ctx):
                ctx.setdefault("ran", []).append("after")
                return True

        module.OkStage = OkStage
        module.FailStage = FailStage
        module.AfterStage = AfterStage
        sys.modules[self.module_name] = module
        self.original_providers = dict(StageSelector._PROVIDERS)
        StageSelector._PROVIDERS = {
            "ok": f"{self.module_name}.OkStage",
            "fail": f"{self.module_name}.FailStage",
            "after": f"{self.module_name}.AfterStage",
        }

    def tearDown(self) -> None:
        StageSelector._PROVIDERS = self.original_providers
        sys.modules.pop(self.module_name, None)

    def test_failing_stage_stops_pipeline_and_skips_rest(self) -> None:
        pipeline = Pipeline(
            [
                {"name": "ok", "enabled": True, "args": {}},
                {"name": "fail", "enabled": True, "args": {}},
                {"name": "after", "enabled": True, "args": {}},
            ]
        )
        ctx = {}
        self.assertFalse(pipeline.run(ctx))
        # "after" must never execute once "fail" returns False.
        self.assertEqual(ctx["ran"], ["ok", "fail"])


class TestPipelineOrder(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "tests.integration.ingestor.dummy_stages"
        module = types.ModuleType(self.module_name)

        class AStage(BaseStage):
            @property
            def name(self):
                return "a"

            def process(self, ctx):
                ctx.setdefault("order", []).append("a")
                return True

        class BStage(BaseStage):
            @property
            def name(self):
                return "b"

            def process(self, ctx):
                ctx.setdefault("order", []).append("b")
                return True

        class CStage(BaseStage):
            @property
            def name(self):
                return "c"

            def process(self, ctx):
                ctx.setdefault("order", []).append("c")
                return True

        module.AStage = AStage
        module.BStage = BStage
        module.CStage = CStage
        sys.modules[self.module_name] = module
        self.original_providers = dict(StageSelector._PROVIDERS)
        StageSelector._PROVIDERS = {
            "a": f"{self.module_name}.AStage",
            "b": f"{self.module_name}.BStage",
            "c": f"{self.module_name}.CStage",
        }

    def tearDown(self) -> None:
        StageSelector._PROVIDERS = self.original_providers
        sys.modules.pop(self.module_name, None)

    def test_pipeline_honors_order_and_enabled(self) -> None:
        pipeline = Pipeline(
            [
                {"name": "a", "enabled": True, "args": {}},
                {"name": "b", "enabled": False, "args": {}},
                {"name": "c", "enabled": True, "args": {}},
            ]
        )
        ctx = {}
        self.assertTrue(pipeline.run(ctx))
        self.assertEqual(ctx["order"], ["a", "c"])


if __name__ == "__main__":
    unittest.main()
