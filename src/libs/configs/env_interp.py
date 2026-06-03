"""@env YAML-string interpolation resolver.

Recursively walks a loaded YAML dict/list and substitutes any string of the
form ``@env VAR|default`` with:

- ``os.environ[VAR]`` if VAR is set in the environment
- ``default`` if VAR is not set but a default is given
- the original literal string if VAR is not set and no default is given

Usage in YAML::

    storage:
      provider: s3
      aws_access_key_id: "@env MLP_STORAGE_S3_AWS_ACCESS_KEY_ID|"
      endpoint_url: "@env MLP_STORAGE_S3_ENDPOINT_URL|https://s3.amazonaws.com"

This resolver is invoked on the raw config dict *before* validation,
so every layer benefits uniformly without per-field plumbing.
"""

from __future__ import annotations

import os
import re
from typing import Any

_ENV_PATTERN: re.Pattern[str] = re.compile(r"^@env\s+(\w+)(?:\|(.*))?$")


def resolve(value: Any) -> Any:
    """Resolve a single value."""
    if not isinstance(value, str):
        return value
    m = _ENV_PATTERN.match(value.strip())
    if not m:
        return value
    env_var = m.group(1)
    default = m.group(2)
    env_val = os.environ.get(env_var)
    if env_val is not None:
        return env_val
    if default is not None:
        return default
    return value


def resolve_dict(d: dict[str, Any]) -> dict[str, Any]:
    """Recursively resolve every value in a dict."""
    resolved: dict[str, Any] = {}
    for key, val in d.items():
        if isinstance(val, dict):
            resolved[key] = resolve_dict(val)
        elif isinstance(val, list):
            resolved[key] = resolve_list(val)
        else:
            resolved[key] = resolve(val)
    return resolved


def resolve_list(lst: list[Any]) -> list[Any]:
    """Recursively resolve every element in a list."""
    resolved: list[Any] = []
    for item in lst:
        if isinstance(item, dict):
            resolved.append(resolve_dict(item))
        elif isinstance(item, list):
            resolved.append(resolve_list(item))
        else:
            resolved.append(resolve(item))
    return resolved


def resolve_config(obj: Any) -> Any:
    """Top-level dispatcher: resolve dict, list, or scalar."""
    if isinstance(obj, dict):
        return resolve_dict(obj)
    if isinstance(obj, list):
        return resolve_list(obj)
    return resolve(obj)


__all__ = [
    "resolve",
    "resolve_dict",
    "resolve_list",
    "resolve_config",
]
