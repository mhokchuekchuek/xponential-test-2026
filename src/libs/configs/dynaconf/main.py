"""Dynaconf-based configuration manager implementation."""

from pathlib import Path
from typing import Any

from src.libs.configs.base import BaseConfigManager
from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class ConfigManager(BaseConfigManager):
    """Configuration manager using Dynaconf.

    Loads configuration from YAML files, .env files, and environment variables.
    """

    def __init__(
        self,
        project_root: str | Path | None = None,
        configs_dir: str | Path = "configs",
        env_file: str | Path = ".env",
        exclude_patterns: list[str] | None = None,
        envvar_prefix: str | bool = False,
        environments: bool = False,
        nested_separator: str = "__",
        merge_enabled: bool = True,
    ) -> None:
        try:
            from dynaconf import Dynaconf
        except ImportError as exc:
            raise ImportError(
                "dynaconf is required for the dynaconf config provider. "
                "Install it with: uv pip install dynaconf"
            ) from exc

        self.project_root = self._resolve_project_root(project_root)
        self.configs_dir = self._resolve_configs_dir(configs_dir)
        self._exclude_patterns = exclude_patterns or ["proxy_config"]

        settings_files = self._get_settings_files()
        env_path = self._resolve_path(env_file)

        self._dynaconf = Dynaconf(
            settings_files=settings_files,
            envvar_prefix=envvar_prefix,
            environments=environments,
            load_dotenv=True,
            dotenv_path=str(env_path) if env_path.exists() else None,
            nested_separator=nested_separator,
            merge_enabled=merge_enabled,
        )

        logger.info(
            "ConfigManager initialized (root=%s, configs=%s, files=%d)",
            self.project_root,
            self.configs_dir,
            len(settings_files),
        )

    def _resolve_project_root(self, project_root: str | Path | None) -> Path:
        if project_root is not None:
            return Path(project_root).resolve()

        markers = [
            ".git",
            "pyproject.toml",
            "setup.py",
            "setup.cfg",
            "requirements.txt",
        ]
        current = Path.cwd()

        for parent in [current, *current.parents]:
            for marker in markers:
                if (parent / marker).exists():
                    return parent

        logger.warning("Could not auto-detect project root, using cwd")
        return current

    def _resolve_configs_dir(self, configs_dir: str | Path) -> Path:
        configs_path = Path(configs_dir)
        if configs_path.is_absolute():
            return configs_path
        return self.project_root / configs_path

    def _resolve_path(self, path: str | Path) -> Path:
        path = Path(path)
        if path.is_absolute():
            return path
        return self.project_root / path

    def _get_settings_files(self) -> list[str]:
        if not self.configs_dir.exists():
            logger.warning("Configs directory not found: %s", self.configs_dir)
            return []

        config_files = sorted(self.configs_dir.glob("**/*.yaml"))
        settings_files = []

        for f in config_files:
            excluded = any(pattern in f.name for pattern in self._exclude_patterns)
            if not excluded:
                settings_files.append(str(f))

        return settings_files

    def get(self, key: str, default: Any = None) -> Any:
        return self._dynaconf.get(key, default)

    def as_dict(self) -> dict[str, Any]:
        return self._dynaconf.as_dict()

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(
                f"'{type(self).__name__}' has no attribute '{name}'"
            )
        return getattr(self._dynaconf, name)
