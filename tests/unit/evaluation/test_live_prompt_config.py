"""Unit tests for evaluation live prompt-manager wiring."""

import os
import unittest
from unittest.mock import patch

from evaluation.repositories import mall_chatbot


class _Selector:
    calls = []

    @classmethod
    def create(cls, provider, **kwargs):
        cls.calls.append((provider, kwargs))
        return object()


class TestEvaluationPromptConfig(unittest.TestCase):
    def setUp(self) -> None:
        _Selector.calls = []

    def test_local_prompt_manager_uses_eval_runtime_env(self) -> None:
        env = {
            "PROMPT_MANAGER_PROVIDER": "local",
            "MALL_CHATBOT_PROMPT_DIR": "/tmp/eval-prompts",
        }
        with patch.dict(os.environ, env, clear=False):
            prompt_manager = mall_chatbot._build_prompt_manager(_Selector)

        self.assertIsNotNone(prompt_manager)
        self.assertEqual(_Selector.calls, [("local", {"prompt_dir": "/tmp/eval-prompts"})])

    def test_prompt_manager_can_be_disabled_for_eval(self) -> None:
        with patch.dict(os.environ, {"PROMPT_MANAGER_PROVIDER": "disabled"}, clear=False):
            self.assertIsNone(mall_chatbot._build_prompt_manager(_Selector))
        self.assertEqual(_Selector.calls, [])


if __name__ == "__main__":
    unittest.main()
