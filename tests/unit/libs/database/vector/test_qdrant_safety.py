"""Unit tests for Qdrant collection safety behavior."""

import sys
import types
import unittest

from src.libs.database.vector.qdrant.main import VectorStoreClient


class _Collection:
    def __init__(self, name: str):
        self.name = name


class _Collections:
    def __init__(self, names: list[str]):
        self.collections = [_Collection(name) for name in names]


class _Vectors:
    def __init__(self, size: int):
        self.size = size


class _Params:
    def __init__(self, size: int):
        self.vectors = _Vectors(size)


class _Config:
    def __init__(self, size: int):
        self.params = _Params(size)


class _CollectionInfo:
    def __init__(self, size: int):
        self.config = _Config(size)


class _FakeQdrantClient:
    def __init__(self, existing_size: int):
        self.existing_size = existing_size
        self.deleted: list[str] = []
        self.created: list[dict] = []

    def get_collections(self):
        return _Collections(["shops"])

    def get_collection(self, collection_name: str):
        return _CollectionInfo(self.existing_size)

    def delete_collection(self, collection_name: str) -> None:
        self.deleted.append(collection_name)

    def create_collection(self, collection_name: str, vectors_config) -> None:
        self.created.append({"collection_name": collection_name, "vectors_config": vectors_config})


class TestQdrantVectorSizeSafety(unittest.TestCase):
    def setUp(self) -> None:
        self.original_modules = {
            "qdrant_client": sys.modules.get("qdrant_client"),
            "qdrant_client.models": sys.modules.get("qdrant_client.models"),
        }
        qdrant_module = types.ModuleType("qdrant_client")
        models_module = types.ModuleType("qdrant_client.models")

        class Distance:
            COSINE = "Cosine"
            EUCLID = "Euclid"
            DOT = "Dot"

        class VectorParams:
            def __init__(self, size: int, distance: str):
                self.size = size
                self.distance = distance

        models_module.Distance = Distance
        models_module.VectorParams = VectorParams
        qdrant_module.models = models_module
        sys.modules["qdrant_client"] = qdrant_module
        sys.modules["qdrant_client.models"] = models_module

    def tearDown(self) -> None:
        for name, module in self.original_modules.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    def _client(self, existing_size: int, expected_size: int, recreate: bool) -> VectorStoreClient:
        client = VectorStoreClient.__new__(VectorStoreClient)
        client.client = _FakeQdrantClient(existing_size=existing_size)
        client.collection_name = "shops"
        client.vector_size = expected_size
        client.distance = "Cosine"
        client.recreate_on_vector_size_mismatch = recreate
        return client

    def test_vector_size_mismatch_raises_by_default(self) -> None:
        client = self._client(existing_size=4, expected_size=8, recreate=False)

        with self.assertRaisesRegex(ValueError, "wrong vector size"):
            client._ensure_collection()

        self.assertEqual(client.client.deleted, [])
        self.assertEqual(client.client.created, [])

    def test_vector_size_mismatch_recreates_only_when_enabled(self) -> None:
        client = self._client(existing_size=4, expected_size=8, recreate=True)

        client._ensure_collection()

        self.assertEqual(client.client.deleted, ["shops"])
        self.assertEqual(len(client.client.created), 1)
        self.assertEqual(client.client.created[0]["collection_name"], "shops")


if __name__ == "__main__":
    unittest.main()
