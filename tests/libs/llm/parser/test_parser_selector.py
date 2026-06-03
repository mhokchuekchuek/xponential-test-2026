"""Tests for parser selector and base."""

import sys
import types
import unittest

from src.libs.llm.parser.base import BaseParser
from src.libs.llm.parser.selector import ParserSelector


class _DummyParser(BaseParser):
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def parse(self, path, **kwargs):
        return {"text": "", "metadata": {}, "pages": []}

    def parse_pages(self, path, **kwargs):
        return []


class TestParserSelector(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "src.libs.llm.parser.pypdf2.main"
        module = types.ModuleType(self.module_name)
        module.PDFParser = _DummyParser
        sys.modules[self.module_name] = module

    def tearDown(self) -> None:
        sys.modules.pop(self.module_name, None)

    def test_create_pypdf2_provider(self) -> None:
        parser = ParserSelector.create("pypdf2")
        self.assertIsInstance(parser, _DummyParser)

    def test_unknown_provider_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown provider 'missing'"):
            ParserSelector.create("missing")

    def test_list_providers(self) -> None:
        self.assertEqual(ParserSelector.list_providers(), ["pypdf2"])


class TestBaseParser(unittest.TestCase):
    def test_cannot_instantiate_abc(self) -> None:
        with self.assertRaises(TypeError):
            BaseParser()
