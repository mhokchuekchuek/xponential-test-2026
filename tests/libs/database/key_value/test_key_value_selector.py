"""Tests for key-value selector and base abstraction."""

import sys
import types
import unittest

from src.libs.database.key_value.base import BaseKeyValueClient
from src.libs.database.key_value.selector import KeyValueSelector


class TestKeyValueSelector(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "src.libs.database.key_value.redis.main"
        module = types.ModuleType(self.module_name)

        class RedisClient(BaseKeyValueClient):
            def __init__(self, **kwargs):
                self.kwargs = kwargs

            def get(self, key):
                return None

            def set(self, key, value, ttl=None):
                pass

            def delete(self, key):
                pass

            def exists(self, key):
                return False

            def get_client(self):
                return None

        module.RedisClient = RedisClient
        sys.modules[self.module_name] = module

    def tearDown(self) -> None:
        sys.modules.pop(self.module_name, None)

    def test_create_redis_provider(self) -> None:
        client = KeyValueSelector.create("redis", host="localhost", port=6379)
        self.assertEqual(client.kwargs["host"], "localhost")

    def test_unknown_provider_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown provider 'missing'"):
            KeyValueSelector.create("missing")

    def test_list_providers(self) -> None:
        self.assertEqual(KeyValueSelector.list_providers(), ["redis"])


class TestBaseKeyValueClient(unittest.TestCase):
    def test_cannot_instantiate_abc(self) -> None:
        with self.assertRaises(TypeError):
            BaseKeyValueClient()
