"""Vector writer stage."""

from typing import Any

from src.ingestor.stages.base import BaseStage
from src.libs.database.vector.base import BaseVectorStore
from src.libs.llm.client.base import BaseLLM


class WriterStage(BaseStage):
    @property
    def name(self) -> str:
        return "writer"

    def _module(self, name: str) -> Any:
        module = self.modules.get(name)
        if module is None:
            self.logger.error("Writer missing module: %s", name)
        return module

    def process(self, ctx: dict) -> bool:
        if "documents" not in ctx:
            self.logger.error("Writer requires ctx['documents']")
            return False

        documents = ctx["documents"]
        if not documents:
            ctx["written"] = 0
            return True

        embedding = self._module("embedding")
        vector_store = self._module("vector_store")
        if embedding is None or vector_store is None:
            return False
        if not isinstance(embedding, BaseLLM):
            self.logger.error("Embedding module must implement BaseLLM")
            return False
        if not isinstance(vector_store, BaseVectorStore):
            self.logger.error("Vector store module must implement BaseVectorStore")
            return False

        payload_indexes = self.args.get("payload_indexes") or {}
        if payload_indexes and hasattr(vector_store, "create_payload_index"):
            vector_store.create_payload_index(payload_indexes)

        texts = [doc["embed_text"] for doc in documents]
        embeddings = embedding.embed(texts)
        ids = [doc["id"] for doc in documents]
        metadata = [doc["metadata"] for doc in documents]

        vector_store.add(embeddings=embeddings, metadata=metadata, ids=ids)
        ctx["written"] = len(documents)
        self.logger.info("Wrote %d documents", len(documents))
        return True
