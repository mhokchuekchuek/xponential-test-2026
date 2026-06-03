"""Text chunker using LangChain RecursiveCharacterTextSplitter."""

from typing import Any

from src.libs.llm.chunking.base import BaseChunker
from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class TextChunker(BaseChunker):
    """Text chunker using LangChain's RecursiveCharacterTextSplitter."""

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        separators: list[str] | None = None,
        **kwargs,
    ):
        try:
            from langchain_text_splitters import RecursiveCharacterTextSplitter
        except ImportError as exc:
            raise ImportError(
                "langchain-text-splitters is required for the recursive chunker. "
                "Install it with: uv pip install langchain-text-splitters"
            ) from exc

        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        splitter_kwargs = {
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
        }
        if separators is not None:
            splitter_kwargs["separators"] = separators
        splitter_kwargs.update(kwargs)

        self.splitter = RecursiveCharacterTextSplitter(**splitter_kwargs)

        logger.info(
            "Initialized TextChunker (size=%d, overlap=%d)",
            chunk_size,
            chunk_overlap,
        )

    def split(
        self, text: str, metadata: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        metadata = metadata or {}
        chunks = self.splitter.split_text(text)

        result = []
        for idx, chunk_text in enumerate(chunks):
            chunk_metadata = metadata.copy()
            chunk_metadata["chunk_index"] = idx
            chunk_metadata["chunk_size"] = len(chunk_text)
            result.append({"text": chunk_text.strip(), "metadata": chunk_metadata})

        logger.debug("Split text into %d chunks", len(result))
        return result
