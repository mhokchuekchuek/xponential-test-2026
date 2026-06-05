"""Mall chatbot evaluation repository adapters."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from uuid import uuid4

from evaluation.fixtures import validate_fixture_shops_against_source
from evaluation.loader import EvaluationCase, EvaluationTurn


ROOT = Path(__file__).resolve().parents[2]


class MallChatbotEvaluationRepository(Protocol):
    """Repository interface for invoking the mall chatbot under evaluation."""

    def invoke(self, case: EvaluationCase) -> list[dict[str, Any]]:
        """Invoke every turn of a case and return per-turn status/body details.

        All turns of one case share the case ``thread_id`` so the chatbot
        accumulates conversation memory across them.
        """
        ...


class MallChatbotApiRepository:
    """Invoke an already-running mall chatbot HTTP API."""

    def __init__(self, base_url: str, timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def invoke(self, case: EvaluationCase) -> list[dict[str, Any]]:
        """POST every turn to ``{base_url}/chat`` on the shared thread."""
        thread_id = _thread_id(case)
        return [
            self._invoke_turn(_request_payload(turn, thread_id, case.user_id))
            for turn in case.turns
        ]

    def _invoke_turn(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = Request(
            url=f"{self.base_url}/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw_body = response.read().decode("utf-8")
                return _invocation_result(
                    status_code=response.status,
                    raw_body=raw_body,
                    request_payload=payload,
                )
        except HTTPError as exc:
            raw_body = exc.read().decode("utf-8")
            return _invocation_result(
                status_code=exc.code,
                raw_body=raw_body,
                request_payload=payload,
            )
        except URLError as exc:
            return {
                "status_code": 0,
                "body": {"error": str(exc.reason)},
                "raw_body": "",
                "request": payload,
            }


class MallChatbotInProcessLiveRepository:
    """Invoke the FastAPI app in-process with real LLM and in-memory Qdrant."""

    def __init__(self, fixtures: dict[str, Any]):
        self.service = _build_live_service(fixtures)

    def invoke(self, case: EvaluationCase) -> list[dict[str, Any]]:
        """POST every turn through one TestClient on the shared thread."""
        from fastapi.testclient import TestClient

        from src.mall_chatbot.api.app import app
        from src.mall_chatbot.dependencies.mall_chatbot import get_chatbot_service

        thread_id = _thread_id(case)
        previous_overrides = dict(app.dependency_overrides)
        app.dependency_overrides[get_chatbot_service] = lambda: self.service
        results: list[dict[str, Any]] = []
        try:
            with TestClient(app) as client:
                for turn in case.turns:
                    payload = _request_payload(turn, thread_id, case.user_id)
                    response = client.post("/chat", json=payload)
                    results.append(
                        _invocation_result(
                            status_code=response.status_code,
                            raw_body=response.text,
                            request_payload=payload,
                        )
                    )
        finally:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(previous_overrides)

        return results


def _thread_id(case: EvaluationCase) -> str:
    return case.thread_id or f"eval-{case.id}"


def _request_payload(
    turn: EvaluationTurn,
    thread_id: str,
    user_id: str | None,
) -> dict[str, Any]:
    payload = {
        "query": turn.query,
        "thread_id": thread_id,
        "include_sources": True,
        "include_steps": True,
    }
    if user_id:
        payload["user_id"] = user_id
    return payload


def _invocation_result(
    status_code: int,
    raw_body: str,
    request_payload: dict[str, Any],
) -> dict[str, Any]:
    try:
        body: Any = json.loads(raw_body) if raw_body else {}
    except json.JSONDecodeError:
        body = {"raw": raw_body}

    return {
        "status_code": status_code,
        "body": body,
        "raw_body": raw_body,
        "request": request_payload,
    }


def _build_live_service(fixtures: dict[str, Any]):
    _load_dotenv()

    from src.libs.database.vector.selector import VectorStoreSelector
    from src.libs.llm.client.selector import LLMClientSelector
    from src.libs.llm.prompt_manager.selector import PromptManagerSelector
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

    shops = _fixture_shops(fixtures)
    if not shops:
        raise ValueError("In-process live evaluation requires fixture shops.")

    proxy_url = _live_proxy_url()
    llm = LLMClientSelector.create(
        "litellm",
        proxy_url=proxy_url,
        api_key=_live_api_key(proxy_url),
        completion_model=os.getenv("LITELLM_COMPLETION_MODEL", "gpt-4o-mini"),
        embedding_model=os.getenv("LITELLM_EMBEDDING_MODEL", "text-embedding-3-small"),
        temperature=0.2,
        max_tokens=500,
    )
    texts = [_shop_text(shop) for shop in shops]
    embeddings = llm.embed(texts)
    if not embeddings:
        raise ValueError("Fixture shop embedding returned no vectors.")
    if len(embeddings) != len(shops):
        raise ValueError("Fixture shop embedding count does not match fixture shops.")

    vector_store = VectorStoreSelector.create(
        "qdrant",
        location=":memory:",
        collection_name=f"mall_chatbot_eval_{uuid4().hex}",
        vector_size=len(embeddings[0]),
    )
    vector_store.add(
        embeddings=embeddings,
        ids=[str(uuid4()) for _ in embeddings],
        metadata=[_shop_metadata(shop, text) for shop, text in zip(shops, texts)],
    )

    search_tool = ShopSearchTool(llm=llm, vector_store=vector_store)
    lookup_tool = ShopLookupTool(vector_store=vector_store)
    count_tool = ShopCountTool(vector_store=vector_store)
    source_formatter = ShopSourceFormatterTool()
    prompt_manager = _build_prompt_manager(PromptManagerSelector)
    answer_agent = MallAnswerAgent(
        llm=llm,
        search_tool=search_tool,
        lookup_tool=lookup_tool,
        count_tool=count_tool,
        source_formatter=source_formatter,
        prompt_manager=prompt_manager,
    )
    workflow = MallChatbotWorkflow(answer_agent=answer_agent)
    repository = MallChatbotRepository(
        workflow=workflow,
        checkpointer=MemoryCheckpointerRepository(),
    )
    return ChatbotService(repository=repository)


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return

    load_dotenv(ROOT / ".env", override=False)


def _build_prompt_manager(selector):
    provider = os.getenv("PROMPT_MANAGER_PROVIDER", "local").strip().lower()
    if provider in {"", "none", "disabled"}:
        return None
    if provider == "local":
        prompt_dir = os.getenv(
            "MALL_CHATBOT_PROMPT_DIR",
            str(ROOT / "src" / "mall_chatbot" / "prompts"),
        )
        return selector.create("local", prompt_dir=prompt_dir)
    return selector.create(provider)


def _live_proxy_url() -> str:
    override = os.getenv("MALL_CHATBOT_LIVE_LLM_BASE_URL")
    if override:
        return override

    litellm_url = os.getenv("LITELLM_PROXY_URL")
    if litellm_url and not _points_to_docker_litellm(litellm_url):
        return litellm_url

    return "https://api.openai.com/v1"


def _live_api_key(proxy_url: str) -> str:
    openai_key = os.getenv("OPENAI_API_KEY")
    litellm_key = os.getenv("LITELLM_API_KEY")

    if "api.openai.com" in proxy_url and not _is_placeholder(openai_key):
        return str(openai_key)
    if not _is_placeholder(litellm_key):
        return str(litellm_key)
    if not _is_placeholder(openai_key):
        return str(openai_key)

    raise ValueError(
        "Live evaluation requires OPENAI_API_KEY or LITELLM_API_KEY in the environment."
    )


def _points_to_docker_litellm(url: str) -> bool:
    hostname = urlparse(url).hostname or ""
    return hostname in {"litellm", "litellm-proxy"}


def _is_placeholder(value: str | None) -> bool:
    return value in {None, "", "dummy", "REPLACE_WITH_ROTATED_OPENAI_API_KEY"}


def _fixture_shops(fixtures: dict[str, Any]) -> list[dict[str, Any]]:
    return validate_fixture_shops_against_source(
        fixtures,
        source_csv_path=_fixture_source_csv_path(fixtures),
    )


def _fixture_source_csv_path(fixtures: dict[str, Any]) -> Path:
    raw_path = fixtures.get("source_csv") or fixtures.get("source_csv_path")
    if raw_path is None and isinstance(fixtures.get("mall_chatbot"), dict):
        raw_path = (
            fixtures["mall_chatbot"].get("source_csv")
            or fixtures["mall_chatbot"].get("source_csv_path")
        )
    path = Path(str(raw_path)) if raw_path else ROOT / "data" / "shops.csv"
    return path if path.is_absolute() else ROOT / path


def _shop_text(shop: dict[str, Any]) -> str:
    if shop.get("text"):
        return str(shop["text"])

    fields = [
        shop.get("shop_name"),
        shop.get("category"),
        shop.get("mall_name"),
        shop.get("floor"),
        shop.get("description"),
        shop.get("open_time"),
        shop.get("close_time"),
    ]
    return " | ".join(str(field) for field in fields if field is not None and field != "")


def _shop_metadata(shop: dict[str, Any], text: str) -> dict[str, Any]:
    metadata = dict(shop)
    metadata["text"] = text
    return metadata
