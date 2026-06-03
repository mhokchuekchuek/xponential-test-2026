"""Prompt manager selector."""

from src.libs.base.selector import BaseToolSelector


class PromptManagerSelector(BaseToolSelector):
    """Selector for prompt manager providers.

    Available providers:
        - langfuse: Langfuse prompt management
    """

    _PROVIDERS = {
        "langfuse": "src.libs.llm.prompt_manager.langfuse.main.LangfusePromptManager",
    }
