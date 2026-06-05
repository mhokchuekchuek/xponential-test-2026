"""Ingestion configuration wrapper."""

from pathlib import Path
from typing import Any

from src.libs.configs.selector import ConfigSelector


class ConfigManager:
    """Thin wrapper selecting the ingestion config files."""

    def __init__(self, config_dir: str | Path | None = None) -> None:
        if config_dir is None:
            config_dir = Path(__file__).resolve().parent
        self.config_dir = Path(config_dir).resolve()
        self._manager = ConfigSelector.create(
            "yaml",
            config_dir=self.config_dir,
            files=["pipeline.yaml", "module_config.yaml"],
        )

    def get(self, key: str, default: Any = None) -> Any:
        return self._manager.get(key, default)

    def as_dict(self) -> dict[str, Any]:
        return self._manager.as_dict()
