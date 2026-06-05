"""Tests for prompt manager selector and base."""

import sys
import tempfile
import types
import unittest
from pathlib import Path

from src.libs.llm.prompt_manager.base import BasePromptManager
from src.libs.llm.prompt_manager.local.main import LocalPromptManager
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

    def test_create_local_provider(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pm = PromptManagerSelector.create("local", prompt_dir=tmp_dir)
        self.assertIsInstance(pm, LocalPromptManager)

    def test_list_providers(self) -> None:
        self.assertEqual(PromptManagerSelector.list_providers(), ["local", "langfuse"])


class TestLocalPromptManager(unittest.TestCase):
    def test_reads_txt_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            prompt_path = Path(tmp_dir) / "answer.txt"
            prompt_path.write_text("hello {name}", encoding="utf-8")
            pm = LocalPromptManager(prompt_dir=tmp_dir)
            self.assertTrue(pm.is_available())
            self.assertEqual(pm.get_prompt("answer"), "hello {name}")

    def test_reads_prompt_extension(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            prompt_path = Path(tmp_dir) / "answer.prompt"
            prompt_path.write_text("prompt body", encoding="utf-8")
            pm = LocalPromptManager(prompt_dir=tmp_dir)
            self.assertEqual(pm.get_prompt("answer"), "prompt body")

    def test_missing_prompt_fails_explicitly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pm = LocalPromptManager(prompt_dir=tmp_dir)
            with self.assertRaisesRegex(FileNotFoundError, "Prompt 'missing' not found"):
                pm.get_prompt("missing")

    def test_version_and_label_are_not_supported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pm = LocalPromptManager(prompt_dir=tmp_dir)
            with self.assertRaisesRegex(ValueError, "does not support version or label"):
                pm.get_prompt("answer", label="production")

    def test_rejects_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pm = LocalPromptManager(prompt_dir=tmp_dir)
            with self.assertRaisesRegex(ValueError, "Invalid prompt name"):
                pm.get_prompt("../secret")

    def test_upload_is_not_supported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pm = LocalPromptManager(prompt_dir=tmp_dir)
            with self.assertRaisesRegex(NotImplementedError, "does not support prompt upload"):
                pm.upload_prompt("answer", "body")


class TestBasePromptManager(unittest.TestCase):
    def test_cannot_instantiate_abc(self) -> None:
        with self.assertRaises(TypeError):
            BasePromptManager()
