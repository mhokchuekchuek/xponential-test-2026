"""Tests for LLM client selector and base abstraction."""

import sys
import types
import unittest

from src.libs.llm.client.base import BaseLLM
from src.libs.llm.client.selector import LLMClientSelector


class _DummyLLM(BaseLLM):
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def generate(self, prompt, system_prompt=None, **kwargs):
        return "generated"

    def embed(self, texts, **kwargs):
        return [[0.1]]


class TestLLMClientSelector(unittest.TestCase):
    def setUp(self) -> None:
        self.litellm_module_name = "src.libs.llm.client.litellm.main"
        self.langchain_module_name = "src.libs.llm.client.langchain.main"

        litellm_module = types.ModuleType(self.litellm_module_name)
        litellm_module.LLMClient = _DummyLLM
        sys.modules[self.litellm_module_name] = litellm_module

        langchain_module = types.ModuleType(self.langchain_module_name)
        langchain_module.LLMClient = _DummyLLM
        sys.modules[self.langchain_module_name] = langchain_module

    def tearDown(self) -> None:
        sys.modules.pop(self.litellm_module_name, None)
        sys.modules.pop(self.langchain_module_name, None)

    def test_create_litellm_provider(self) -> None:
        client = LLMClientSelector.create("litellm", proxy_url="http://proxy:4000")
        self.assertEqual(client.kwargs["proxy_url"], "http://proxy:4000")

    def test_create_langchain_provider(self) -> None:
        client = LLMClientSelector.create("langchain", proxy_url="http://proxy:4000")
        self.assertEqual(client.kwargs["proxy_url"], "http://proxy:4000")

    def test_unknown_provider_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown provider 'missing'"):
            LLMClientSelector.create("missing")

    def test_list_providers(self) -> None:
        self.assertEqual(LLMClientSelector.list_providers(), ["litellm", "langchain"])


class TestBaseLLM(unittest.TestCase):
    def test_cannot_instantiate_abc(self) -> None:
        with self.assertRaises(TypeError):
            BaseLLM()
