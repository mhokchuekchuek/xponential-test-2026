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
        location: str | None = None,
        recreate_on_vector_size_mismatch: bool = False,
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
        self.location = location
        self.recreate_on_vector_size_mismatch = recreate_on_vector_size_mismatch

        # In-process mode (e.g. ":memory:") runs without a server, for tests.
        if location is not None:
            self.client = QdrantClient(location=location)
        else:
            self.client = QdrantClient(host=host, port=port)

        if create_collection:
            self._ensure_collection()

        logger.info(
            "Qdrant client initialized (location=%s, host=%s:%d, collection=%s, vector_size=%d)",
            location or "server",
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
                message = (
                    f"Collection '{self.collection_name}' has wrong vector size "
                    f"(existing={existing_size}, expected={self.vector_size}). "
                    "Reindex the collection or set recreate_on_vector_size_mismatch=True "
                    "for disposable/local data."
                )
                if not self.recreate_on_vector_size_mismatch:
                    raise ValueError(message)

                logger.warning("%s Recreating...", message)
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

    def create_payload_index(self, field_schema: dict[str, str]) -> None:
        """Create payload indexes for fields so filters are index-backed.

        ``field_schema`` maps payload field name → Qdrant schema type
        (e.g. ``keyword``, ``integer``, ``float``, ``datetime``, ``bool``).
        Indexes should be created before ingesting data. Safe to call repeatedly.
        """
        for field_name, schema_type in field_schema.items():
            try:
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name=field_name,
                    field_schema=schema_type,
                )
            except Exception as exc:  # already exists / mode without index support
                logger.debug(
                    "Skipped payload index for '%s' (%s): %s",
                    field_name,
                    schema_type,
                    exc,
                )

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
        logger.info(
            "Added %d points to collection '%s'", len(points), self.collection_name
        )

    @classmethod
    def _build_filter(cls, filter: dict[str, Any] | None):
        """Build a Qdrant Filter from a simple dict.

        Each ``{key: value}`` becomes a condition based on the value type:

        - scalar (str/int/bool) → exact ``MatchValue``
        - list → ``MatchAny`` (IN)
        - dict with ``gte``/``lte``/``gt``/``lt`` keys → ``Range``

        Two reserved keys express boolean clauses, each taking a list of nested
        filter dicts:

        - ``_or`` → ``should`` (match any nested filter), e.g. cross-midnight
          "open at X": ``{"_or": [{"open_minutes": {"lte": q}, ...}, {...}]}``
        - ``_and`` → ``must`` (match all nested filters)
        """
        if not filter:
            return None

        from qdrant_client.models import Filter

        must, should = cls._build_conditions(filter)
        if not must and not should:
            return None
        return Filter(must=must or None, should=should or None)

    @classmethod
    def _build_conditions(cls, filter: dict[str, Any]):
        """Return ``(must, should)`` condition lists for one filter dict."""
        from qdrant_client.models import (
            FieldCondition,
            MatchAny,
            MatchValue,
            Range,
        )

        must: list[Any] = []
        should: list[Any] = []

        for key, value in filter.items():
            if key == "_or":
                should.extend(cls._build_filter(sub) for sub in value)
            elif key == "_and":
                must.extend(cls._build_filter(sub) for sub in value)
            elif isinstance(value, dict) and value.keys() & {"gte", "lte", "gt", "lt"}:
                must.append(
                    FieldCondition(
                        key=key,
                        range=Range(
                            gt=value.get("gt"),
                            gte=value.get("gte"),
                            lt=value.get("lt"),
                            lte=value.get("lte"),
                        ),
                    )
                )
            elif isinstance(value, (list, tuple)):
                must.append(FieldCondition(key=key, match=MatchAny(any=list(value))))
            else:
                must.append(FieldCondition(key=key, match=MatchValue(value=value)))

        return must, should

    def list_payload_values(self, field_name: str, limit: int = 1000) -> set[str]:
        """Return the distinct payload values for ``field_name`` in the collection.

        Used as a reference source (e.g. existing canonical ``mall_name`` values).
        Loaded once per run by callers; returns an empty set when the collection
        is missing or empty so callers can fall back gracefully.
        """
        values: set[str] = set()
        try:
            records, _ = self.client.scroll(
                collection_name=self.collection_name,
                limit=limit,
                with_payload=True,
                with_vectors=False,
            )
        except Exception as exc:
            logger.debug(
                "list_payload_values('%s') failed: %s", field_name, exc
            )
            return values

        for record in records:
            payload = record.payload or {}
            value = payload.get(field_name)
            if value is not None and value != "":
                values.add(value)
        return values

    def search(
        self,
        query_embedding: list[float],
        k: int = 5,
        filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        qdrant_filter = self._build_filter(filter)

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
        qdrant_filter = self._build_filter(filter)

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
