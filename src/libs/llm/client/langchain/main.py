"""LangChain ChatOpenAI client wrapper for LiteLLM proxy."""

from typing import Any, Optional

from src.libs.llm.client.base import BaseLLM
from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class LLMClient(BaseLLM):
    """LangChain ChatOpenAI wrapper for LiteLLM proxy."""

    def __init__(
        self,
        proxy_url: str = "http://litellm-proxy:4000",
        api_key: str = "sk-1234",
        default_model: str = "gpt-4",
        default_temperature: float = 0.7,
        default_max_tokens: int = 2000,
        embedding_model: Optional[str] = None,
        **kwargs,
    ):
        try:
            from langchain_openai import ChatOpenAI, OpenAIEmbeddings
        except ImportError as exc:
            raise ImportError(
                "langchain-openai is required for the langchain LLM provider. "
                "Install it with: uv pip install langchain-openai"
            ) from exc

        self.proxy_url = proxy_url
        self.api_key = api_key
        self.default_model = default_model
        self.default_temperature = default_temperature
        self.default_max_tokens = default_max_tokens
        self.embedding_model = embedding_model
        self.default_kwargs = kwargs

        self._chat = ChatOpenAI(
            model=default_model,
            openai_api_base=proxy_url,
            openai_api_key=api_key,
            temperature=default_temperature,
            max_tokens=default_max_tokens,
        )

        self._embeddings = None
        if embedding_model:
            self._embeddings = OpenAIEmbeddings(
                model=embedding_model,
                openai_api_base=proxy_url,
                openai_api_key=api_key,
            )

        logger.info(
            "ChatOpenAI client initialized (proxy=%s, model=%s, embedding=%s)",
            proxy_url,
            default_model,
            embedding_model,
        )

    def get_client(
        self,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        extra_body: Optional[dict[str, Any]] = None,
        **kwargs,
    ):
        """Get ChatOpenAI instance configured for LiteLLM proxy."""
        from langchain_openai import ChatOpenAI

        chat_kwargs = {
            "model": model or self.default_model,
            "openai_api_base": self.proxy_url,
            "openai_api_key": self.api_key,
            "temperature": temperature if temperature is not None else self.default_temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.default_max_tokens,
            **self.default_kwargs,
            **kwargs,
        }

        if extra_body is not None:
            chat_kwargs["extra_body"] = extra_body

        return ChatOpenAI(**chat_kwargs)

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> str:
        from langchain_core.messages import HumanMessage, SystemMessage

        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        response = self._chat.invoke(messages)
        content = response.content
        logger.info("Generated (length=%d)", len(content))
        return content

    def embed(self, texts: list[str], **kwargs) -> list[list[float]]:
        if not self._embeddings:
            raise ValueError("embedding_model not set. Provide it in __init__ to use embed()")

        embeddings = self._embeddings.embed_documents(texts)
        logger.info("Generated %d embeddings", len(embeddings))
        return embeddings
