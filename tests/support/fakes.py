"""Shared in-process fakes + seed data for hermetic mall_chatbot tests.

This is a SUPPORT module, not a test module: its filename is not ``test_*`` so
``unittest discover`` never collects it, but it is importable as
``tests.support.fakes`` by both the unit and the hermetic-integration suites.

It provides the two fakes needed to run the real agent stack with no network:
a deterministic ``FakeLLM`` (records ``generate`` calls so tests can assert the
LLM was or was NOT invoked) and a ``:memory:`` Qdrant store, plus the canonical
normalized 12-shop dataset the ingestion pipeline would have produced.
"""

from __future__ import annotations

import uuid
from typing import Any

from src.libs.database.vector.selector import VectorStoreSelector
from src.libs.llm.client.base import BaseLLM
from src.mall_chatbot.modules.agents.mall_answer.main import MallAnswerAgent
from src.mall_chatbot.modules.tools.shop_count import ShopCountTool
from src.mall_chatbot.modules.tools.shop_lookup import ShopLookupTool
from src.mall_chatbot.modules.tools.shop_search import ShopSearchTool
from src.mall_chatbot.modules.tools.shop_source_formatter import ShopSourceFormatterTool
from src.mall_chatbot.modules.workflows.mall_chatbot.main import MallChatbotWorkflow
from src.mall_chatbot.repositories.chatbot.main import MallChatbotRepository
from src.mall_chatbot.repositories.checkpointer.memory.main import (
    MemoryCheckpointerRepository,
)
from src.mall_chatbot.usecases.chatbot.main import ChatbotService

VECTOR_SIZE = 4


class FakeLLM(BaseLLM):
    """Deterministic in-process LLM; records ``generate`` calls for assertions.

    ``generate`` returns a fixed canned string (the agent only uses it for final
    answer synthesis, never for tool-calling), and ``embed`` returns deterministic
    4-dim vectors so the same text always maps to the same point.
    """

    def __init__(self, canned_response: str = "Here is what the shop data shows.") -> None:
        self.canned_response = canned_response
        self.calls: list[dict[str, Any]] = []
        self.last_prompt: str | None = None

    def generate(self, prompt: str, system_prompt: str | None = None, **kwargs) -> str:
        self.last_prompt = prompt
        self.calls.append({"prompt": prompt, "system_prompt": system_prompt, "kwargs": kwargs})
        return self.canned_response

    def embed(self, texts: list[str], **kwargs) -> list[list[float]]:
        vectors = []
        for text in texts:
            base = float((sum(ord(ch) for ch in text) % 100) / 100)
            vectors.append([base, base + 0.1, base + 0.2, base + 0.3])
        return vectors

    @property
    def generate_count(self) -> int:
        """How many times the LLM was asked to synthesize an answer."""
        return len(self.calls)


def make_memory_store(collection: str):
    """In-process Qdrant (``:memory:``) sized for the 4-dim FakeLLM embeddings."""
    return VectorStoreSelector.create(
        "qdrant",
        location=":memory:",
        collection_name=collection,
        vector_size=VECTOR_SIZE,
    )


def _doc(
    mall: str,
    shop: str,
    category: str,
    floor: str,
    description: str,
    open_time: str,
    close_time: str,
    open_minutes: int,
    close_minutes: int,
    cross_midnight: bool = False,
) -> dict[str, Any]:
    """One canonical, post-ingestion shop document (payload shape the writer emits)."""
    text = " | ".join([shop, category, mall, floor, description, open_time, close_time])
    return {
        "mall_name": mall,
        "shop_name": shop,
        "category": category,
        "floor": floor,
        "description": description,
        "open_time": open_time,
        "close_time": close_time,
        "open_minutes": open_minutes,
        "close_minutes": close_minutes,
        "cross_midnight": cross_midnight,
        "text": text,
    }


# Canonical normalized 12-shop dataset (3 malls x 4 shops) — the same data the
# ingestion pipeline produces from shops.csv. Mall names are already canonical.
SHOP_DOCS: list[dict[str, Any]] = [
    _doc("ICONSIAM", "Nike", "Sports", "1", "Athletic footwear and apparel.", "10:00", "22:00", 600, 1320),
    _doc("ICONSIAM", "Apple Store", "Electronics", "2", "Premium electronics and gadgets.", "10:00", "22:00", 600, 1320),
    _doc("ICONSIAM", "Starbucks", "Cafe", "G", "Coffee and pastries.", "08:00", "22:00", 480, 1320),
    _doc("ICONSIAM", "Uniqlo", "Fashion", "3", "Casual wear.", "10:00", "22:00", 600, 1320),
    _doc("Siam Center", "Zara", "Fashion", "1", "Latest fashion trends.", "10:00", "22:00", 600, 1320),
    _doc("Siam Center", "Sephora", "Beauty", "G", "Cosmetics and beauty products.", "10:00", "22:00", 600, 1320),
    _doc("Siam Center", "Adidas", "Sports", "2", "Sports apparel and shoes.", "09:30", "21:30", 570, 1290),
    _doc("Siam Center", "Lush", "Beauty", "1", "Handmade cosmetics.", "10:00", "22:00", 600, 1320),
    _doc("Siam Paragon", "Kinokuniya", "Books", "3", "Large selection of books and magazines.", "10:00", "22:00", 600, 1320),
    _doc("Siam Paragon", "Gourmet Market", "Supermarket", "G", "Premium groceries.", "09:00", "22:00", 540, 1320),
    _doc("Siam Paragon", "Rolex", "Jewelry", "M", "Luxury watches.", "11:00", "20:00", 660, 1200),
    _doc("Siam Paragon", "H&M", "Fashion", "1", "Affordable fashion.", "10:00", "22:00", 600, 1320),
]

# Overnight row (crosses midnight) for time-range tests; kept out of SHOP_DOCS so
# per-mall counts stay at 4. Mirrors the data-shape.md Night Market fixture.
OVERNIGHT_DOC = _doc(
    "Siam Paragon", "Night Market", "Food", "G", "Late-night food stalls.",
    "22:00", "02:00", 1320, 120, cross_midnight=True,
)


def seed_shops(store, embedder: BaseLLM, docs: list[dict[str, Any]] | None = None) -> None:
    """Embed and upsert ``docs`` (default ``SHOP_DOCS``) into a vector store.

    Ids are deterministic (uuid5 of ``mall|shop``) so reruns upsert in place.
    """
    docs = SHOP_DOCS if docs is None else docs
    texts = [doc["text"] for doc in docs]
    embeddings = embedder.embed(texts)
    ids = [
        str(uuid.uuid5(uuid.NAMESPACE_URL, f"{doc['mall_name']}|{doc['shop_name']}"))
        for doc in docs
    ]
    store.add(embeddings=embeddings, metadata=[dict(doc) for doc in docs], ids=ids)


def build_agent(llm: BaseLLM, store) -> MallAnswerAgent:
    """Wire the real MallAnswerAgent over the given (fake) llm + (memory) store."""
    return MallAnswerAgent(
        llm=llm,
        search_tool=ShopSearchTool(llm=llm, vector_store=store),
        lookup_tool=ShopLookupTool(vector_store=store),
        count_tool=ShopCountTool(vector_store=store),
        source_formatter=ShopSourceFormatterTool(),
    )


def build_chatbot_service(llm: BaseLLM, store) -> ChatbotService:
    """Assemble the full agent -> workflow -> repository -> service graph from fakes."""
    workflow = MallChatbotWorkflow(answer_agent=build_agent(llm, store))
    repository = MallChatbotRepository(
        workflow=workflow,
        checkpointer=MemoryCheckpointerRepository(),
    )
    return ChatbotService(repository=repository)
