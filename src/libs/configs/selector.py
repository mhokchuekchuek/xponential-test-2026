"""Configuration manager selector."""

from src.libs.base.selector import BaseToolSelector


class ConfigSelector(BaseToolSelector):
    """Selector for configuration manager providers.

    Available providers:
        - dynaconf: Dynaconf-based configuration manager
        - yaml: YAML files with @env interpolation
    """

    _PROVIDERS = {
        "dynaconf": "src.libs.configs.dynaconf.main.ConfigManager",
        "yaml": "src.libs.configs.yaml.main.ConfigManager",
    }
