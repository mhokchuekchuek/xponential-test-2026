"""Tests for vector store selector and base abstraction."""

import sys
import types
import unittest

from src.libs.database.vector.base import BaseVectorStore
from src.libs.database.vector.selector import VectorStoreSelector


class TestVectorStoreSelector(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "src.libs.database.vector.qdrant.main"
        module = types.ModuleType(self.module_name)

        class VectorStoreClient(BaseVectorStore):
            def __init__(self, **kwargs):
                self.kwargs = kwargs

            def add(self, **kwargs):
                pass

            def search(self, **kwargs):
                return []

            def delete(self, **kwargs):
                pass

            def get(self, filter, with_vectors=False, limit=1):
                return []

        module.VectorStoreClient = VectorStoreClient
        sys.modules[self.module_name] = module

    def tearDown(self) -> None:
        sys.modules.pop(self.module_name, None)

    def test_create_qdrant_provider(self) -> None:
        client = VectorStoreSelector.create("qdrant", host="localhost", port=6333)
        self.assertEqual(client.kwargs["host"], "localhost")

    def test_unknown_provider_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown provider 'missing'"):
            VectorStoreSelector.create("missing")

    def test_list_providers(self) -> None:
        self.assertEqual(VectorStoreSelector.list_providers(), ["qdrant"])


class TestBaseVectorStore(unittest.TestCase):
    def test_cannot_instantiate_abc(self) -> None:
        with self.assertRaises(TypeError):
            BaseVectorStore()
