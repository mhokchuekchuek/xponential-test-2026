"""Live integration test for the ingestion pipeline.

This is a REAL integration test: it runs the full ``src.ingestor`` pipeline
against live external services exactly as deployed by ``docker-compose.yml`` —
a real Qdrant server (not ``:memory:``) and a real litellm proxy producing real
1536-dimensional OpenAI embeddings.

It is opt-in and excluded from the default ``unittest`` run. Enable it with:

    docker compose up -d qdrant litellm
    RUN_INGESTOR_LIVE_INTEGRATION=1 \\
      QDRANT_HOST=localhost QDRANT_PORT=6333 \\
      LITELLM_PROXY_URL=http://localhost:4000 \\
      .venv/bin/python -m pytest tests/integration/test_ingestor_pipeline_integration.py -v

Following the repo's existing live-integration convention
(``tests/integration/mall_chatbot/test_api.py``): a ``pytest.mark.skipif`` env-flag
guard plus ``load_dotenv`` and graceful skips when services are unreachable, so
the default suite never depends on containers, network, or API keys.
"""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import load_dotenv

from config.manage import ConfigManager
from src.ingestor.main import build_modules, run
from src.libs.database.vector.selector import VectorStoreSelector
from src.libs.llm.client.selector import LLMClientSelector

ROOT = Path(__file__).resolve().parents[3]

# Provided 12-row source + required overnight fixture from data-shape.md.
SOURCE_ROWS = [
    {
        "mall_name": "Icon Siam",
        "shop_name": "Nike",
        "category": "Sports",
        "floor": "1",
        "description": "Athletic footwear and apparel.",
        "open_time": "10:00 AM",
        "close_time": "10:00 PM",
    },
    {
        "mall_name": "icon-siam",
        "shop_name": "Apple Store",
        "category": "Electronics",
        "floor": "2",
        "description": "Premium electronics and gadgets.",
        "open_time": "10am",
        "close_time": "10pm",
    },
    {
        "mall_name": "ICONSIAM",
        "shop_name": "Starbucks",
        "category": "Cafe",
        "floor": "G",
        "description": "Coffee and pastries.",
        "open_time": "08:00",
        "close_time": "22:00",
    },
    {
        "mall_name": "Siam Center",
        "shop_name": "Zara",
        "category": "Fashion",
        "floor": "1",
        "description": "Latest fashion trends.",
        "open_time": "10:00",
        "close_time": "22:00",
    },
    {
        "mall_name": "Siam-Center",
        "shop_name": "Sephora",
        "category": "Beauty",
        "floor": "G",
        "description": "Cosmetics and beauty products.",
        "open_time": "10:00 AM",
        "close_time": "10:00 PM",
    },
    {
        "mall_name": "Siam Center",
        "shop_name": "Adidas",
        "category": "Sports",
        "floor": "2",
        "description": "Sports apparel and shoes.",
        "open_time": "9.30",
        "close_time": "21.30",
    },
    {
        "mall_name": "Siam Paragon",
        "shop_name": "Kinokuniya",
        "category": "Books",
        "floor": "3",
        "description": "Large selection of books and magazines.",
        "open_time": "10:00",
        "close_time": "22:00",
    },
    {
        "mall_name": "SiamParagon",
        "shop_name": "Gourmet Market",
        "category": "Supermarket",
        "floor": "G",
        "description": "Premium groceries.",
        "open_time": "0900",
        "close_time": "2200",
    },
    {
        "mall_name": "Siam Paragon",
        "shop_name": "Rolex",
        "category": "Jewelry",
        "floor": "M",
        "description": "Luxury watches.",
        "open_time": "11:00 AM",
        "close_time": "8:00 PM",
    },
    {
        "mall_name": "Icon Siam",
        "shop_name": "Uniqlo",
        "category": "Fashion",
        "floor": "3",
        "description": "Casual wear.",
        "open_time": "10am",
        "close_time": "10:00 PM",
    },
    {
        "mall_name": "Siam Center",
        "shop_name": "Lush",
        "category": "Beauty",
        "floor": "1",
        "description": "Handmade cosmetics.",
        "open_time": "10:00",
        "close_time": "10pm",
    },
    {
        "mall_name": "Siam Paragon",
        "shop_name": "H&M",
        "category": "Fashion",
        "floor": "1",
        "description": "Affordable fashion.",
        "open_time": "10.00",
        "close_time": "22.00",
    },
    {
        "mall_name": "Siam Paragon",
        "shop_name": "Night Market",
        "category": "Food",
        "floor": "G",
        "description": "Late-night food stalls.",
        "open_time": "10:00 PM",
        "close_time": "2:00 AM",
    },
]
CANONICAL_MALLS = ["ICONSIAM", "Siam Center", "Siam Paragon"]
EXPECTED_EMBED_DIM = 1536


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_INGESTOR_LIVE_INTEGRATION") != "1",
    reason="Set RUN_INGESTOR_LIVE_INTEGRATION=1 (with docker compose up qdrant litellm) to run live ingestion integration.",
)


def _live_embedding_url() -> str:
    """Resolve a reachable embedding base URL.

    Mirrors the repo convention: a litellm proxy URL pointing at the docker
    hostname (``http://litellm:4000``) is not reachable from the host, so fall
    back to the host-mapped proxy port.
    """
    proxy = os.getenv("LITELLM_PROXY_URL", "http://localhost:4000")
    if "://litellm:" in proxy:
        return "http://localhost:4000"
    return proxy


def _require_service(host: str, port: int, name: str) -> None:
    import socket

    try:
        with socket.create_connection((host, port), timeout=3):
            return
    except OSError:
        pytest.skip(
            f"{name} not reachable at {host}:{port}; run `docker compose up -d qdrant litellm`."
        )


@pytest.fixture()
def live_env(tmp_path):
    """Build live modules wired to real Qdrant + litellm, with cleanup."""
    load_dotenv(ROOT / ".env", override=False)
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("LITELLM_API_KEY")
    if not api_key or api_key in {"dummy", "REPLACE_WITH_ROTATED_OPENAI_API_KEY"}:
        pytest.skip("Live integration requires a real OPENAI_API_KEY/LITELLM_API_KEY.")

    qdrant_host = os.getenv("QDRANT_HOST", "localhost")
    qdrant_port = int(os.getenv("QDRANT_PORT", "6333"))
    if qdrant_host in {"qdrant"}:  # docker-internal hostname, unreachable from host
        qdrant_host = "localhost"
    _require_service(qdrant_host, qdrant_port, "Qdrant")

    embed_url = _live_embedding_url()
    host, _, port = embed_url.split("://", 1)[1].partition(":")
    _require_service(host, int(port or "4000"), "litellm proxy")

    import pandas as pd

    csv_path = tmp_path / "shops.csv"
    pd.DataFrame(SOURCE_ROWS).to_csv(csv_path, index=False)

    # Real embedder through the litellm proxy (real 1536-dim OpenAI vectors).
    embedder = LLMClientSelector.create(
        "litellm",
        proxy_url=embed_url,
        api_key=api_key,
        embedding_model=os.getenv("LITELLM_EMBEDDING_MODEL", "text-embedding-3-small"),
    )

    # Real Qdrant server (location=None -> host/port), unique collections per run.
    suffix = uuid4().hex[:8]
    write_collection = f"it_shops_{suffix}"
    ref_collection = f"it_ref_{suffix}"

    vector_store = VectorStoreSelector.create(
        "qdrant",
        host=qdrant_host,
        port=qdrant_port,
        collection_name=write_collection,
        vector_size=EXPECTED_EMBED_DIM,
        create_collection=True,
    )
    reference = VectorStoreSelector.create(
        "qdrant",
        host=qdrant_host,
        port=qdrant_port,
        collection_name=ref_collection,
        vector_size=EXPECTED_EMBED_DIM,
        create_collection=True,
    )
    # Seed canonical mall_name reference values with real embeddings.
    ref_vectors = embedder.embed(CANONICAL_MALLS)
    assert len(ref_vectors[0]) == EXPECTED_EMBED_DIM
    reference.add(
        embeddings=ref_vectors,
        metadata=[{"mall_name": m} for m in CANONICAL_MALLS],
        ids=[str(uuid4()) for _ in CANONICAL_MALLS],
    )

    config = ConfigManager().as_dict()
    config["pipeline"]["stages"][0]["args"]["path"] = str(csv_path)
    modules = {
        "embedding": embedder,
        "vector_store": vector_store,
        "mall_reference": reference,
    }

    try:
        yield config, modules, vector_store
    finally:
        for store in (vector_store, reference):
            try:
                store.client.delete_collection(collection_name=store.collection_name)
            except Exception:
                pass


def _count(store) -> int:
    return store.client.count(collection_name=store.collection_name, exact=True).count


def test_live_pipeline_writes_every_row_to_real_qdrant(live_env) -> None:
    config, modules, vector_store = live_env

    success, ctx = run(config=config, modules=modules)

    assert success
    # Non-destructive: 13 source rows -> 13 docs -> 13 real points.
    assert len(ctx["df"]) == len(SOURCE_ROWS)
    assert len(ctx["documents"]) == len(SOURCE_ROWS)
    assert ctx["written"] == len(SOURCE_ROWS)
    assert _count(vector_store) == len(SOURCE_ROWS)

    # Real embeddings are 1536-dim.
    assert len(modules["embedding"].embed(["probe"])[0]) == EXPECTED_EMBED_DIM

    # Mall corrections were produced from the seeded real reference.
    corrections = ctx["corrections"]["mall_name"]
    assert corrections["icon-siam"] == "ICONSIAM"
    assert corrections["Siam-Center"] == "Siam Center"
    assert corrections["SiamParagon"] == "Siam Paragon"


def test_live_pipeline_is_idempotent_on_real_qdrant(live_env) -> None:
    config, modules, vector_store = live_env

    run(config=config, modules=modules)
    first = _count(vector_store)
    success, ctx = run(config=config, modules=modules)

    assert success
    # Deterministic ids upsert in place: count stays the same on real Qdrant.
    assert first == len(SOURCE_ROWS)
    assert _count(vector_store) == len(SOURCE_ROWS)


def test_live_real_qdrant_search_and_overnight_or_filter(live_env) -> None:
    config, modules, vector_store = live_env
    embedder = modules["embedding"]
    run(config=config, modules=modules)

    # Hybrid semantic + exact filter on the real engine.
    query_vec = embedder.embed(["sports shop in Icon Siam"])[0]
    hits = vector_store.search(
        query_embedding=query_vec,
        k=5,
        filter={"mall_name": "ICONSIAM", "category": "Sports"},
    )
    assert [h["metadata"]["shop_name"] for h in hits] == ["Nike"]

    # Cross-midnight "open at 01:00" via OR/should filter on real Qdrant.
    query = 60
    or_filter = {
        "_or": [
            {
                "cross_midnight": False,
                "open_minutes": {"lte": query},
                "close_minutes": {"gte": query},
            },
            {
                "cross_midnight": True,
                "_or": [
                    {"open_minutes": {"lte": query}},
                    {"close_minutes": {"gte": query}},
                ],
            },
        ]
    }
    overnight = vector_store.search(query_embedding=query_vec, k=20, filter=or_filter)
    assert {h["metadata"]["shop_name"] for h in overnight} == {"Night Market"}
