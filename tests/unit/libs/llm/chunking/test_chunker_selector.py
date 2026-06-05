"""Tests for text chunker selector and base."""

import sys
import types
import unittest

from src.libs.llm.chunking.base import BaseChunker
from src.libs.llm.chunking.selector import TextChunkerSelector


class _DummyChunker(BaseChunker):
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def split(self, text, metadata=None):
        return [{"text": text, "metadata": metadata or {}}]


class TestTextChunkerSelector(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "src.libs.llm.chunking.recursive.main"
        module = types.ModuleType(self.module_name)
        module.TextChunker = _DummyChunker
        sys.modules[self.module_name] = module

    def tearDown(self) -> None:
        sys.modules.pop(self.module_name, None)

    def test_create_recursive_provider(self) -> None:
        chunker = TextChunkerSelector.create("recursive", chunk_size=256)
        self.assertEqual(chunker.kwargs["chunk_size"], 256)

    def test_unknown_provider_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown provider 'missing'"):
            TextChunkerSelector.create("missing")

    def test_list_providers(self) -> None:
        self.assertEqual(TextChunkerSelector.list_providers(), ["recursive"])


class TestBaseChunker(unittest.TestCase):
    def test_cannot_instantiate_abc(self) -> None:
        with self.assertRaises(TypeError):
            BaseChunker()
