"""LiteLLM proxy client using OpenAI SDK."""

from typing import Optional

from src.libs.llm.client.base import BaseLLM
from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class LLMClient(BaseLLM):
    """LiteLLM proxy client using OpenAI SDK."""

    def __init__(
        self,
        proxy_url: str = "http://litellm-proxy:4000",
        completion_model: Optional[str] = None,
        embedding_model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        api_key: str = "dummy",
    ):
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ImportError(
                "openai is required for the litellm LLM provider. "
                "Install it with: uv pip install openai"
            ) from exc

        self.completion_model = completion_model
        self.embedding_model = embedding_model
        self.temperature = temperature
        self.max_tokens = max_tokens

        self.client = OpenAI(base_url=proxy_url, api_key=api_key)

        logger.info(
            "LiteLLM proxy client initialized (proxy=%s, completion=%s, embedding=%s)",
            proxy_url,
            completion_model,
            embedding_model,
        )

    def generate(
        self,
        prompt: Optional[str] = None,
        system_prompt: Optional[str] = None,
        prompt_variables: Optional[dict] = None,
        **kwargs,
    ) -> str:
        if not self.completion_model:
            raise ValueError("completion_model not set. Provide it in __init__")

        if prompt_variables is not None:
            response = self.client.chat.completions.create(
                model=self.completion_model,
                messages=[{"role": "user", "content": "ignored"}],
                extra_body={"prompt_variables": prompt_variables},
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
            )
        else:
            if prompt is None:
                raise ValueError("Either 'prompt' or 'prompt_variables' must be provided")

            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = self.client.chat.completions.create(
                model=self.completion_model,
                messages=messages,
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
            )

        content = response.choices[0].message.content
        logger.info("Generated (length=%d)", len(content))
        return content

    def embed(self, texts: list[str], **kwargs) -> list[list[float]]:
        if not self.embedding_model:
            raise ValueError("embedding_model not set. Provide it in __init__")

        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=texts,
            **kwargs,
        )

        embeddings = [item.embedding for item in response.data]
        logger.info("Generated %d embeddings", len(embeddings))
        return embeddings
