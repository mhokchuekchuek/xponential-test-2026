"""Prompt manager selector."""

from src.libs.base.selector import BaseToolSelector


class PromptManagerSelector(BaseToolSelector):
    """Selector for prompt manager providers.

    Available providers:
        - local: local filesystem prompt templates
        - langfuse: Langfuse prompt management
    """

    _PROVIDERS = {
        "local": "src.libs.llm.prompt_manager.local.main.LocalPromptManager",
        "langfuse": "src.libs.llm.prompt_manager.langfuse.main.LangfusePromptManager",
    }
