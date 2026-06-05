"""Tests for config selector and base abstraction."""

import os
import sys
import tempfile
import types
import unittest

from src.libs.configs.base import BaseConfigManager
from src.libs.configs.selector import ConfigSelector


class TestConfigSelector(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "src.libs.configs.dynaconf.main"
        module = types.ModuleType(self.module_name)

        class ConfigManager(BaseConfigManager):
            def __init__(self, **kwargs):
                self.kwargs = kwargs

            def get(self, key, default=None):
                return default

            def as_dict(self):
                return {}

            def __getattr__(self, name):
                raise AttributeError(name)

        module.ConfigManager = ConfigManager
        sys.modules[self.module_name] = module

    def tearDown(self) -> None:
        sys.modules.pop(self.module_name, None)

    def test_create_dynaconf_provider(self) -> None:
        manager = ConfigSelector.create("dynaconf", project_root="/tmp")
        self.assertEqual(manager.kwargs["project_root"], "/tmp")

    def test_create_yaml_provider_with_env_resolution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = os.path.join(tmp_dir, "settings.yaml")
            with open(path, "w", encoding="utf-8") as f:
                f.write("value: '@env CONFIG_TEST_VALUE|fallback'\n")

            manager = ConfigSelector.create(
                "yaml",
                config_dir=tmp_dir,
                files=["settings.yaml"],
            )

        self.assertEqual(manager.get("value"), "fallback")

    def test_unknown_provider_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown provider 'missing'"):
            ConfigSelector.create("missing")

    def test_list_providers(self) -> None:
        self.assertEqual(ConfigSelector.list_providers(), ["dynaconf", "yaml"])


class TestBaseConfigManager(unittest.TestCase):
    def test_cannot_instantiate_abc(self) -> None:
        with self.assertRaises(TypeError):
            BaseConfigManager()
