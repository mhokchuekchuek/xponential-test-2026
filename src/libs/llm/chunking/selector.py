"""Text chunker selector."""

from src.libs.base.selector import BaseToolSelector


class TextChunkerSelector(BaseToolSelector):
    """Selector for text chunker providers.

    Available providers:
        - recursive: Recursive character text splitter
    """

    _PROVIDERS = {
        "recursive": "src.libs.llm.chunking.recursive.main.TextChunker",
    }
