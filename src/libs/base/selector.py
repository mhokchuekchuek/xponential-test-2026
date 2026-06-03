"""Base tool selector for dynamic provider selection.

Supports both flat and nested _PROVIDERS structures:

Flat (simple):
    _PROVIDERS = {"redis": "src.libs.database.key_value.redis.main.RedisClient"}
    Selector.create("redis", host="localhost")

Nested (categorised):
    _PROVIDERS = {
        "generics": {"gzip": "...", "zstd": "..."},
        "customs": {},
    }
    Selector.create("generics:gzip", level=3)
"""

from __future__ import annotations

import importlib
import logging
import re
from abc import ABC
from typing import Any, Dict, List, Optional, Type

from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class BaseToolSelector(ABC):
    """Abstract base class for component selectors.

    Subclasses define a _PROVIDERS dict mapping provider names to
    fully-qualified class paths.  create() dynamically instantiates
    the requested provider.
    """

    _PROVIDERS: Dict[str, str] = {}

    # ── nested-dict helpers ──────────────────────────────────────

    @classmethod
    def _is_nested_dict(cls, providers: Dict) -> bool:
        return isinstance(providers, dict) and any(
            isinstance(v, dict) for v in providers.values()
        )

    @classmethod
    def _flatten_providers(cls, providers: Dict[str, Any]) -> Dict[str, str]:
        flat: Dict[str, str] = {}
        for category, providers_dict in providers.items():
            if isinstance(providers_dict, dict):
                for provider, full_path in providers_dict.items():
                    flat[f"{category}:{provider}"] = full_path
        return flat

    @classmethod
    def _extract_nested_provider(
        cls, providers: Dict[str, Any], category: str, provider: str
    ) -> str:
        if category not in providers:
            raise KeyError(
                f"Category '{category}' not found for {cls.__name__}. "
                f"Available categories: {list(providers.keys())}"
            )
        if provider not in providers[category]:
            available = list(providers[category].keys())
            raise KeyError(
                f"Provider '{provider}' not found in category '{category}' "
                f"for {cls.__name__}. Available in '{category}': {available}"
            )
        return providers[category][provider]

    # ── create paths ──────────────────────────────────────────────

    @classmethod
    def _create_nested(
        cls,
        category: str,
        provider: str,
        logger_instance: Optional[logging.Logger] = None,
        **kwargs: Any,
    ) -> Any:
        if not cls._PROVIDERS:
            raise ValueError(f"{cls.__name__} has no providers defined")
        try:
            full_path = cls._extract_nested_provider(
                cls._PROVIDERS, category, provider
            )
        except KeyError as e:
            raise ValueError(str(e)) from e
        return cls._instantiate(full_path, logger_instance=logger_instance, **kwargs)

    @classmethod
    def _create_single(
        cls,
        provider: str,
        logger_instance: Optional[logging.Logger] = None,
        **kwargs: Any,
    ) -> Any:
        if not cls._PROVIDERS:
            raise ValueError(f"{cls.__name__} has no providers defined")
        if provider not in cls._PROVIDERS:
            available = list(cls._PROVIDERS.keys())
            raise ValueError(
                f"Unknown provider '{provider}' for {cls.__name__}. "
                f"Available: {available}"
            )
        full_path = cls._PROVIDERS[provider]
        return cls._instantiate(full_path, logger_instance=logger_instance, **kwargs)

    @classmethod
    def _instantiate(
        cls,
        full_path: str,
        logger_instance: Optional[logging.Logger] = None,
        **kwargs: Any,
    ) -> Any:
        try:
            module_path, class_name = full_path.rsplit(".", 1)
            module = importlib.import_module(module_path)

            if not hasattr(module, class_name):
                raise AttributeError(
                    f"Class '{class_name}' not found in module '{module_path}'"
                )

            tool_class: Type = getattr(module, class_name)

            log = logger_instance or get_logger(__name__)
            log.info(
                "%s: Creating %s", cls.__name__, class_name,
            )
            if logger_instance is not None:
                return tool_class(logger=logger_instance, **kwargs)
            return tool_class(**kwargs)

        except ImportError as exc:
            raise ValueError(f"Cannot import module: {exc}") from exc
        except Exception as exc:
            raise ValueError(f"Failed to create instance: {exc}") from exc

    # ── public API ────────────────────────────────────────────────

    @classmethod
    def create(
        cls,
        provider: str,
        logger: Optional[logging.Logger] = None,
        **kwargs: Any,
    ) -> Any:
        """Create an instance of the specified provider.

        Supports both formats:
        - ``"category:provider"`` → nested _PROVIDERS lookup
        - ``"provider"`` → flat _PROVIDERS lookup
        """
        if re.match(r"^.+:.+$", provider):
            category, provider_name = provider.split(":", 1)
            return cls._create_nested(
                category, provider_name, logger_instance=logger, **kwargs
            )
        return cls._create_single(provider, logger_instance=logger, **kwargs)

    @classmethod
    def list_providers(cls) -> List[str]:
        """Return flat list of all ``category:provider`` or flat keys."""
        if cls._is_nested_dict(cls._PROVIDERS):
            return list(cls._flatten_providers(cls._PROVIDERS).keys())
        return list(cls._PROVIDERS.keys())

    @classmethod
    def get_provider_path(cls, provider: str) -> str:
        """Return the full module path for a provider."""
        if cls._is_nested_dict(cls._PROVIDERS):
            flat = cls._flatten_providers(cls._PROVIDERS)
            if provider not in flat:
                raise KeyError(f"Provider '{provider}' not found")
            return flat[provider]
        if provider not in cls._PROVIDERS:
            raise KeyError(f"Provider '{provider}' not found")
        return cls._PROVIDERS[provider]
