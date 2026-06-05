"""YAML configuration manager with @env resolution."""

from pathlib import Path
from typing import Any

import yaml

from src.libs.configs.base import BaseConfigManager
from src.libs.configs.env_interp import resolve_config


class ConfigManager(BaseConfigManager):
    """Load YAML files and resolve ``@env VAR|default`` values."""

    def __init__(
        self,
        config_dir: str | Path,
        files: list[str] | None = None,
    ) -> None:
        self.config_dir = Path(config_dir).resolve()
        self.files = files or ["pipeline.yaml", "module_config.yaml"]
        self._config = self._load()

    def _load_yaml(self, filename: str) -> dict[str, Any]:
        path = self.config_dir / filename
        if not path.exists():
            return {}
        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def _load(self) -> dict[str, Any]:
        config: dict[str, Any] = {}
        for filename in self.files:
            config.update(self._load_yaml(filename))
        return resolve_config(config)

    def get(self, key: str, default: Any = None) -> Any:
        return self._config.get(key, default)

    def as_dict(self) -> dict[str, Any]:
        return dict(self._config)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return self._config[name]
        except KeyError as exc:
            raise AttributeError(name) from exc
