"""Vector store selector."""

from src.libs.base.selector import BaseToolSelector


class VectorStoreSelector(BaseToolSelector):
    """Selector for vector store providers.

    Available providers:
        - qdrant: Qdrant vector database
    """

    _PROVIDERS = {
        "qdrant": "src.libs.database.vector.qdrant.main.VectorStoreClient",
    }
