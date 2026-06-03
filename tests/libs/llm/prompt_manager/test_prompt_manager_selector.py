"""Tests for prompt manager selector and base."""

import sys
import types
import unittest

from src.libs.llm.prompt_manager.base import BasePromptManager
from src.libs.llm.prompt_manager.selector import PromptManagerSelector


class _DummyPM(BasePromptManager):
    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def get_prompt(self, name, version=None, label=None):
        return None

    def upload_prompt(self, name, prompt, config=None, labels=None):
        return None

    def is_available(self):
        return True


class TestPromptManagerSelector(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "src.libs.llm.prompt_manager.langfuse.main"
        module = types.ModuleType(self.module_name)
        module.LangfusePromptManager = _DummyPM
        sys.modules[self.module_name] = module

    def tearDown(self) -> None:
        sys.modules.pop(self.module_name, None)

    def test_create_langfuse_provider(self) -> None:
        pm = PromptManagerSelector.create("langfuse", public_key="pk", secret_key="sk")
        self.assertEqual(pm.kwargs["public_key"], "pk")

    def test_unknown_provider_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown provider 'missing'"):
            PromptManagerSelector.create("missing")

    def test_list_providers(self) -> None:
        self.assertEqual(PromptManagerSelector.list_providers(), ["langfuse"])


class TestBasePromptManager(unittest.TestCase):
    def test_cannot_instantiate_abc(self) -> None:
        with self.assertRaises(TypeError):
            BasePromptManager()
