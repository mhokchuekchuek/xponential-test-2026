"""Tests for @env YAML interpolation resolver."""

import os
import unittest

from src.libs.configs.env_interp import resolve, resolve_config


class TestResolveScalar(unittest.TestCase):
    def test_non_string_passthrough(self) -> None:
        self.assertEqual(resolve(42), 42)
        self.assertIs(resolve(None), None)

    def test_plain_string_passthrough(self) -> None:
        self.assertEqual(resolve("hello"), "hello")

    def test_env_var_set(self) -> None:
        os.environ["_TEST_ENV_INTERP_X"] = "resolved"
        try:
            self.assertEqual(resolve("@env _TEST_ENV_INTERP_X"), "resolved")
        finally:
            del os.environ["_TEST_ENV_INTERP_X"]

    def test_env_var_unset_with_default(self) -> None:
        self.assertEqual(resolve("@env _TEST_MISSING_VAR|fallback"), "fallback")

    def test_env_var_unset_empty_default(self) -> None:
        self.assertEqual(resolve("@env _TEST_MISSING_VAR|"), "")

    def test_env_var_unset_no_default(self) -> None:
        self.assertEqual(resolve("@env _TEST_MISSING_VAR"), "@env _TEST_MISSING_VAR")


class TestResolveConfig(unittest.TestCase):
    def test_nested_dict(self) -> None:
        os.environ["_TEST_ENV_INTERP_NESTED"] = "from_env"
        try:
            cfg = {
                "storage": {
                    "provider": "s3",
                    "key": "@env _TEST_ENV_INTERP_NESTED|default",
                }
            }
            result = resolve_config(cfg)
            self.assertEqual(result["storage"]["provider"], "s3")
            self.assertEqual(result["storage"]["key"], "from_env")
        finally:
            del os.environ["_TEST_ENV_INTERP_NESTED"]

    def test_list_with_env(self) -> None:
        os.environ["_TEST_ENV_INTERP_LIST"] = "env_val"
        try:
            cfg = {"items": ["plain", "@env _TEST_ENV_INTERP_LIST|fallback"]}
            result = resolve_config(cfg)
            self.assertEqual(result["items"][0], "plain")
            self.assertEqual(result["items"][1], "env_val")
        finally:
            del os.environ["_TEST_ENV_INTERP_LIST"]
