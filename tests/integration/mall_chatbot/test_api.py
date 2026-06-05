"""Integration tests for the mall chatbot API stack."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from src.libs.database.vector.selector import VectorStoreSelector
from src.libs.llm.client.selector import LLMClientSelector
from src.mall_chatbot.api.app import app
from src.mall_chatbot.dependencies.mall_chatbot import get_chatbot_service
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


ROOT = Path(__file__).resolve().parents[3]


def test_mall_chatbot_health_endpoint() -> None:
    """Exercise the FastAPI app through its ASGI test client."""
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.skipif(
    os.getenv("RUN_MALL_CHATBOT_LIVE_INTEGRATION") != "1",
    reason="Set RUN_MALL_CHATBOT_LIVE_INTEGRATION=1 to run live LLM/Qdrant integration.",
)
def test_chat_endpoint_uses_live_llm_and_qdrant_integration() -> None:
    """Exercise API -> service -> repository -> workflow -> agent -> tools -> libs."""
    load_dotenv(ROOT / ".env", override=False)
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("LITELLM_API_KEY")
    if not api_key or api_key in {"dummy", "REPLACE_WITH_ROTATED_OPENAI_API_KEY"}:
        pytest.skip("Live integration requires a real OPENAI_API_KEY or LITELLM_API_KEY.")

    proxy_url = os.getenv("MALL_CHATBOT_LIVE_LLM_BASE_URL")
    if proxy_url is None:
        litellm_url = os.getenv("LITELLM_PROXY_URL")
        proxy_url = (
            litellm_url
            if litellm_url and "://litellm:" not in litellm_url
            else "https://api.openai.com/v1"
        )

    llm = LLMClientSelector.create(
        "litellm",
        proxy_url=proxy_url,
        api_key=api_key,
        completion_model=os.getenv("LITELLM_COMPLETION_MODEL", "gpt-4o-mini"),
        embedding_model=os.getenv("LITELLM_EMBEDDING_MODEL", "text-embedding-3-small"),
        temperature=0.2,
        max_tokens=500,
    )

    texts = [
        "Nike | Sports | ICONSIAM | floor 1 | Athletic footwear and apparel. | 10:00 | 22:00",
        "Adidas | Sports | Siam Paragon | floor 2 | Sportswear and running shoes. | 10:00 | 21:00",
    ]
    embeddings = llm.embed(texts)
    vector_store = VectorStoreSelector.create(
        "qdrant",
        location=":memory:",
        collection_name=f"mall_chatbot_it_{uuid4().hex}",
        vector_size=len(embeddings[0]),
    )
    nike_id = str(uuid4())
    adidas_id = str(uuid4())
    vector_store.add(
        embeddings=embeddings,
        ids=[nike_id, adidas_id],
        metadata=[
            {
                "shop_name": "Nike",
                "mall_name": "ICONSIAM",
                "category": "Sports",
                "floor": "1",
                "description": "Athletic footwear and apparel.",
                "open_time": "10:00",
                "close_time": "22:00",
                "open_minutes": 600,
                "close_minutes": 1320,
                "text": texts[0],
            },
            {
                "shop_name": "Adidas",
                "mall_name": "Siam Paragon",
                "category": "Sports",
                "floor": "2",
                "description": "Sportswear and running shoes.",
                "open_time": "10:00",
                "close_time": "21:00",
                "open_minutes": 600,
                "close_minutes": 1260,
                "text": texts[1],
            },
        ],
    )

    search_tool = ShopSearchTool(llm=llm, vector_store=vector_store)
    lookup_tool = ShopLookupTool(vector_store=vector_store)
    count_tool = ShopCountTool(vector_store=vector_store)
    source_formatter = ShopSourceFormatterTool()
    answer_agent = MallAnswerAgent(
        llm=llm,
        search_tool=search_tool,
        lookup_tool=lookup_tool,
        count_tool=count_tool,
        source_formatter=source_formatter,
    )
    workflow = MallChatbotWorkflow(answer_agent=answer_agent)
    repository = MallChatbotRepository(
        workflow=workflow,
        checkpointer=MemoryCheckpointerRepository(),
    )
    service = ChatbotService(repository=repository)

    app.dependency_overrides[get_chatbot_service] = lambda: service
    try:
        with TestClient(app) as client:
            response = client.post(
                "/chat",
                json={
                    "query": "sports shop in Icon Siam",
                    "thread_id": "integration-thread",
                    "include_sources": True,
                    "include_steps": True,
                },
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["thread_id"] == "integration-thread"
    assert body["response"]
    assert body["sources"]
    assert [source["metadata"]["shop_name"] for source in body["sources"]] == ["Nike"]
    assert body["steps"][0]["name"] == "plan"
