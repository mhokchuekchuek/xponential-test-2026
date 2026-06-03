"""LLM client selector."""

from src.libs.base.selector import BaseToolSelector


class LLMClientSelector(BaseToolSelector):
    """Selector for LLM client providers.

    Available providers:
        - litellm: LiteLLM proxy client (HTTP-based)
        - langchain: LangChain ChatOpenAI wrapper for LiteLLM proxy
    """

    _PROVIDERS = {
        "litellm": "src.libs.llm.client.litellm.main.LLMClient",
        "langchain": "src.libs.llm.client.langchain.main.LLMClient",
    }
