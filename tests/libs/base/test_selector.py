import logging
import sys
import types
import unittest

from src.libs.base.selector import BaseToolSelector


class TestBaseToolSelector(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "tests_dummy_provider"
        module = types.ModuleType(self.module_name)

        class DummyProvider:
            def __init__(self, **kwargs):
                self.kwargs = kwargs

        module.DummyProvider = DummyProvider
        sys.modules[self.module_name] = module

    def tearDown(self) -> None:
        sys.modules.pop(self.module_name, None)

    def test_create_known_provider(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {"dummy": f"{self.module_name}.DummyProvider"}

        provider = Selector.create("dummy", value=1)

        self.assertEqual(provider.kwargs, {"value": 1})

    def test_create_without_providers_fails(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {}

        with self.assertRaisesRegex(ValueError, "no providers defined"):
            Selector.create("dummy")

    def test_create_unknown_provider_fails(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {"dummy": f"{self.module_name}.DummyProvider"}

        with self.assertRaisesRegex(ValueError, "Unknown provider 'missing'"):
            Selector.create("missing")

    def test_missing_provider_class_fails(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {"dummy": f"{self.module_name}.MissingProvider"}

        with self.assertRaisesRegex(ValueError, "Class 'MissingProvider' not found"):
            Selector.create("dummy")

    def test_import_failure_fails(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {"dummy": "missing_module.Provider"}

        with self.assertRaisesRegex(ValueError, "Cannot import module"):
            Selector.create("dummy")

    def test_list_providers_flat(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {"dummy": f"{self.module_name}.DummyProvider"}

        self.assertEqual(Selector.list_providers(), ["dummy"])

    def test_get_provider_path(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {"dummy": f"{self.module_name}.DummyProvider"}

        self.assertEqual(
            Selector.get_provider_path("dummy"),
            f"{self.module_name}.DummyProvider",
        )

    def test_get_provider_path_missing_fails(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {"dummy": f"{self.module_name}.DummyProvider"}

        with self.assertRaises(KeyError):
            Selector.get_provider_path("missing")


class TestNestedProviders(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "tests_nested_provider"
        module = types.ModuleType(self.module_name)

        class NestedProvider:
            def __init__(self, **kwargs):
                self.kwargs = kwargs

        module.NestedProvider = NestedProvider
        sys.modules[self.module_name] = module

    def tearDown(self) -> None:
        sys.modules.pop(self.module_name, None)

    def test_create_nested_provider(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {
                "generics": {"nested": f"{self.module_name}.NestedProvider"},
                "customs": {},
            }

        provider = Selector.create("generics:nested", value=42)

        self.assertEqual(provider.kwargs, {"value": 42})

    def test_create_nested_unknown_category_fails(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {
                "generics": {"nested": f"{self.module_name}.NestedProvider"},
            }

        with self.assertRaisesRegex(ValueError, "Category 'missing' not found"):
            Selector.create("missing:nested")

    def test_create_nested_unknown_provider_fails(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {
                "generics": {"nested": f"{self.module_name}.NestedProvider"},
            }

        with self.assertRaisesRegex(ValueError, "Provider 'bad' not found in category 'generics'"):
            Selector.create("generics:bad")

    def test_list_providers_nested(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {
                "generics": {"nested": f"{self.module_name}.NestedProvider"},
                "customs": {},
            }

        self.assertEqual(Selector.list_providers(), ["generics:nested"])

    def test_get_provider_path_nested(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {
                "generics": {"nested": f"{self.module_name}.NestedProvider"},
            }

        self.assertEqual(
            Selector.get_provider_path("generics:nested"),
            f"{self.module_name}.NestedProvider",
        )


class TestLoggerPassthrough(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "tests_logger_provider"
        module = types.ModuleType(self.module_name)

        class LoggerProvider:
            def __init__(self, logger=None, **kwargs):
                self.logger = logger
                self.kwargs = kwargs

        module.LoggerProvider = LoggerProvider
        sys.modules[self.module_name] = module

    def tearDown(self) -> None:
        sys.modules.pop(self.module_name, None)

    def test_logger_kwarg_passed_to_provider(self) -> None:
        class Selector(BaseToolSelector):
            _PROVIDERS = {"lp": f"{self.module_name}.LoggerProvider"}

        custom_logger = logging.getLogger("custom")
        provider = Selector.create("lp", logger=custom_logger, x=1)

        self.assertIs(provider.logger, custom_logger)
        self.assertEqual(provider.kwargs, {"x": 1})

    def test_no_logger_kwarg_provider_ok(self) -> None:
        """Provider that does not accept logger still works."""
        module = types.ModuleType(self.module_name)
        module.__dict__.clear()

        class SimpleProvider:
            def __init__(self, **kwargs):
                self.kwargs = kwargs

        module.SimpleProvider = SimpleProvider
        sys.modules[self.module_name] = module

        class Selector(BaseToolSelector):
            _PROVIDERS = {"sp": f"{self.module_name}.SimpleProvider"}

        provider = Selector.create("sp", value=5)

        self.assertEqual(provider.kwargs, {"value": 5})
