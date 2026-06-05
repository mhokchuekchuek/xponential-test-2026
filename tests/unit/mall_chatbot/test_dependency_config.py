"""Unit tests for mall chatbot dependency configuration."""

import os
import unittest
from unittest.mock import patch

from src.mall_chatbot.dependencies import mall_chatbot as deps
from src.mall_chatbot.repositories.checkpointer.memory.main import (
    MemoryCheckpointerRepository,
)


class TestMallChatbotDependencyConfig(unittest.TestCase):
    def test_build_service_passes_env_config_to_selectors(self) -> None:
        calls = {}
        fake_llm = object()
        fake_vector_store = object()
        fake_prompt_manager = object()
        fake_checkpointer = MemoryCheckpointerRepository()

        def create_llm(provider, **kwargs):
            calls["llm"] = (provider, kwargs)
            return fake_llm

        def create_vector(provider, **kwargs):
            calls["vector"] = (provider, kwargs)
            return fake_vector_store

        def create_prompt(provider, **kwargs):
            calls["prompt"] = (provider, kwargs)
            return fake_prompt_manager

        def create_checkpointer(provider, **kwargs):
            calls["checkpointer"] = (provider, kwargs)
            return fake_checkpointer

        env = {
            "LITELLM_PROXY_URL": "http://proxy:4000",
            "LITELLM_API_KEY": "test-key",
            "LITELLM_COMPLETION_MODEL": "completion-test",
            "LITELLM_EMBEDDING_MODEL": "embedding-test",
            "QDRANT_HOST": "qdrant-test",
            "QDRANT_PORT": "7777",
            "QDRANT_COLLECTION": "shops-test",
            "QDRANT_VECTOR_SIZE": "3072",
            "QDRANT_RECREATE_ON_VECTOR_SIZE_MISMATCH": "true",
            "QDRANT_LOCATION": ":memory:",
            "PROMPT_MANAGER_PROVIDER": "local",
            "MALL_CHATBOT_PROMPT_DIR": "/tmp/prompts",
            "MALL_CHATBOT_CHECKPOINTER_PROVIDER": "sqlite",
            "MALL_CHATBOT_CHECKPOINTER_SQLITE_PATH": "/tmp/checkpoints.sqlite",
        }

        with patch.dict(os.environ, env, clear=False), patch.object(
            deps.LLMClientSelector, "create", side_effect=create_llm
        ), patch.object(
            deps.VectorStoreSelector, "create", side_effect=create_vector
        ), patch.object(
            deps.PromptManagerSelector, "create", side_effect=create_prompt
        ), patch.object(
            deps.CheckpointerSelector, "create", side_effect=create_checkpointer
        ):
            service = deps.build_chatbot_service()

        self.assertIs(service.repository.workflow.answer_agent.prompt_manager, fake_prompt_manager)
        self.assertEqual(calls["llm"][0], "litellm")
        self.assertEqual(calls["llm"][1]["completion_model"], "completion-test")
        self.assertEqual(calls["llm"][1]["embedding_model"], "embedding-test")
        self.assertEqual(calls["vector"][0], "qdrant")
        self.assertEqual(calls["vector"][1]["host"], "qdrant-test")
        self.assertEqual(calls["vector"][1]["port"], 7777)
        self.assertEqual(calls["vector"][1]["collection_name"], "shops-test")
        self.assertEqual(calls["vector"][1]["vector_size"], 3072)
        self.assertTrue(calls["vector"][1]["recreate_on_vector_size_mismatch"])
        self.assertEqual(calls["prompt"], ("local", {"prompt_dir": "/tmp/prompts"}))
        self.assertEqual(
            calls["checkpointer"],
            ("sqlite", {"path": "/tmp/checkpoints.sqlite"}),
        )

    def test_default_checkpointer_is_sqlite(self) -> None:
        with patch.dict(os.environ, {}, clear=True), patch.object(
            deps.CheckpointerSelector, "create", return_value=object()
        ) as create_checkpointer:
            deps._build_checkpointer()

        create_checkpointer.assert_called_once_with(
            "sqlite",
            path=".runtime/mall_chatbot_checkpoints.sqlite",
        )

    def test_env_bool_rejects_invalid_values(self) -> None:
        with patch.dict(os.environ, {"BAD_BOOL": "sometimes"}, clear=False):
            with self.assertRaisesRegex(ValueError, "Invalid boolean value"):
                deps._env_bool("BAD_BOOL", False)


if __name__ == "__main__":
    unittest.main()
