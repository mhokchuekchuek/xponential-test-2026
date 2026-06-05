"""Dependency builder for the mall chatbot runtime."""

from functools import lru_cache
import os
from pathlib import Path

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
from src.mall_chatbot.repositories.checkpointer.selector import CheckpointerSelector
from src.mall_chatbot.usecases.chatbot.main import ChatbotService


MALL_CHATBOT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROMPT_DIR = MALL_CHATBOT_ROOT / "prompts"


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value in {None, ""}:
        return default
    return value


def _env_int(name: str, default: int) -> int:
    value = _env(name)
    if value is None:
        return default
    return int(value)


def _env_bool(name: str, default: bool) -> bool:
    value = _env(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    raise ValueError(f"Invalid boolean value for {name}: {value}")


def _build_prompt_manager():
    provider = _env("PROMPT_MANAGER_PROVIDER", "local")
    if provider is None:
        return None
    provider = provider.strip().lower()
    if provider in {"", "none", "disabled"}:
        return None
    if provider == "local":
        return PromptManagerSelector.create(
            "local",
            prompt_dir=_env("MALL_CHATBOT_PROMPT_DIR", str(DEFAULT_PROMPT_DIR)),
        )
    return PromptManagerSelector.create(provider)


def _build_checkpointer():
    provider = _env("MALL_CHATBOT_CHECKPOINTER_PROVIDER", "sqlite")
    if provider == "sqlite":
        return CheckpointerSelector.create(
            provider,
            path=_env(
                "MALL_CHATBOT_CHECKPOINTER_SQLITE_PATH",
                ".runtime/mall_chatbot_checkpoints.sqlite",
            ),
        )
    return CheckpointerSelector.create(provider)


def build_chatbot_service() -> ChatbotService:
    """Build the mall chatbot service composition root."""
    llm = LLMClientSelector.create(
        "litellm",
        proxy_url=_env("LITELLM_PROXY_URL", "http://localhost:4000"),
        api_key=_env("LITELLM_API_KEY", "dummy"),
        completion_model=_env("LITELLM_COMPLETION_MODEL", "gpt-4o-mini"),
        embedding_model=_env("LITELLM_EMBEDDING_MODEL", "text-embedding-3-small"),
        temperature=0.2,
    )
    vector_store = VectorStoreSelector.create(
        "qdrant",
        host=_env("QDRANT_HOST", "localhost"),
        port=_env_int("QDRANT_PORT", 6333),
        collection_name=_env("QDRANT_COLLECTION", "shops"),
        vector_size=_env_int("QDRANT_VECTOR_SIZE", 1536),
        recreate_on_vector_size_mismatch=_env_bool(
            "QDRANT_RECREATE_ON_VECTOR_SIZE_MISMATCH",
            False,
        ),
        location=_env("QDRANT_LOCATION"),
    )
    prompt_manager = _build_prompt_manager()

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
        prompt_manager=prompt_manager,
    )
    workflow = MallChatbotWorkflow(answer_agent=answer_agent)
    repository = MallChatbotRepository(
        workflow=workflow,
        checkpointer=_build_checkpointer(),
    )
    return ChatbotService(repository=repository)


@lru_cache(maxsize=1)
def get_chatbot_service() -> ChatbotService:
    """Return the cached mall chatbot service for FastAPI dependency injection."""
    return build_chatbot_service()
