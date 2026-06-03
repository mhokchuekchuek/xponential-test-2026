"""Qdrant vector database client."""

import uuid
from typing import Any

from src.libs.database.vector.base import BaseVectorStore
from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class VectorStoreClient(BaseVectorStore):
    """Qdrant vector database client."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6333,
        collection_name: str = "documents",
        vector_size: int = 1536,
        distance: str = "Cosine",
        create_collection: bool = True,
    ):
        try:
            from qdrant_client import QdrantClient
            from qdrant_client.models import Distance, VectorParams
        except ImportError as exc:
            raise ImportError(
                "qdrant-client is required for the qdrant vector provider. "
                "Install it with: uv pip install qdrant-client"
            ) from exc

        self.host = host
        self.port = port
        self.collection_name = collection_name
        self.vector_size = vector_size
        self.distance = distance

        self.client = QdrantClient(host=host, port=port)

        if create_collection:
            self._ensure_collection()

        logger.info(
            "Qdrant client initialized (host=%s:%d, collection=%s, vector_size=%d)",
            host,
            port,
            collection_name,
            vector_size,
        )

    def _ensure_collection(self) -> None:
        from qdrant_client.models import Distance, VectorParams

        collections = self.client.get_collections().collections
        collection_names = [c.name for c in collections]

        distance_map = {
            "Cosine": Distance.COSINE,
            "Euclid": Distance.EUCLID,
            "Dot": Distance.DOT,
        }
        distance_metric = distance_map.get(self.distance, Distance.COSINE)

        if self.collection_name in collection_names:
            collection_info = self.client.get_collection(self.collection_name)
            existing_size = collection_info.config.params.vectors.size

            if existing_size != self.vector_size:
                logger.warning(
                    "Collection '%s' has wrong vector size (existing=%d, expected=%d). Recreating...",
                    self.collection_name,
                    existing_size,
                    self.vector_size,
                )
                self.client.delete_collection(collection_name=self.collection_name)
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.vector_size,
                        distance=distance_metric,
                    ),
                )
        else:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_size,
                    distance=distance_metric,
                ),
            )
            logger.info("Created collection '%s'", self.collection_name)

    def add(
        self,
        embeddings: list[list[float]],
        metadata: list[dict[str, Any]] | None = None,
        ids: list[str] | None = None,
    ) -> None:
        from qdrant_client.models import PointStruct

        if metadata is None:
            metadata = [{} for _ in range(len(embeddings))]

        if len(embeddings) != len(metadata):
            raise ValueError(
                f"Embeddings ({len(embeddings)}) and metadata ({len(metadata)}) "
                "lengths must match"
            )

        if ids is None:
            ids = [str(uuid.uuid4()) for _ in range(len(embeddings))]

        points = [
            PointStruct(id=point_id, vector=embedding, payload=meta)
            for point_id, embedding, meta in zip(ids, embeddings, metadata)
        ]

        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
        )
        logger.info("Added %d points to collection '%s'", len(points), self.collection_name)

    def search(
        self,
        query_embedding: list[float],
        k: int = 5,
        filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        qdrant_filter = None
        if filter:
            conditions = [
                FieldCondition(key=key, match=MatchValue(value=value))
                for key, value in filter.items()
            ]
            qdrant_filter = Filter(must=conditions)

        search_result = self.client.search(
            collection_name=self.collection_name,
            query_vector=query_embedding,
            limit=k,
            query_filter=qdrant_filter,
        )

        results = []
        for hit in search_result:
            result = {
                "id": str(hit.id),
                "score": hit.score,
                "metadata": hit.payload,
            }
            if "text" in hit.payload:
                result["text"] = hit.payload["text"]
            results.append(result)

        logger.info("Search returned %d results (k=%d)", len(results), k)
        return results

    def delete(
        self,
        ids: list[str] | None = None,
        filter: dict[str, Any] | None = None,
    ) -> None:
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        if ids is not None and filter is not None:
            raise ValueError("Cannot provide both 'ids' and 'filter'. Choose one.")
        if ids is None and filter is None:
            raise ValueError("Must provide either 'ids' or 'filter'.")

        if ids is not None:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=ids,
            )
            logger.info("Deleted %d points by IDs", len(ids))
        else:
            conditions = [
                FieldCondition(key=key, match=MatchValue(value=value))
                for key, value in filter.items()
            ]
            qdrant_filter = Filter(must=conditions)
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=qdrant_filter,
            )
            logger.info("Deleted points matching filter")

    def get(
        self,
        filter: dict[str, Any],
        with_vectors: bool = False,
        limit: int = 1,
    ) -> list[dict[str, Any]]:
        from qdrant_client.models import FieldCondition, Filter, MatchValue

        conditions = [
            FieldCondition(key=key, match=MatchValue(value=value))
            for key, value in filter.items()
        ]
        qdrant_filter = Filter(must=conditions)

        records, _ = self.client.scroll(
            collection_name=self.collection_name,
            scroll_filter=qdrant_filter,
            limit=limit,
            with_vectors=with_vectors,
        )

        return [
            {
                "id": str(record.id),
                "metadata": record.payload,
                "vector": record.vector if with_vectors else None,
            }
            for record in records
        ]
