"""Configuration manager selector."""

from src.libs.base.selector import BaseToolSelector


class ConfigSelector(BaseToolSelector):
    """Selector for configuration manager providers.

    Available providers:
        - dynaconf: Dynaconf-based configuration manager
    """

    _PROVIDERS = {
        "dynaconf": "src.libs.configs.dynaconf.main.ConfigManager",
    }
