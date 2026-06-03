"""Key-value database selector."""

from src.libs.base.selector import BaseToolSelector


class KeyValueSelector(BaseToolSelector):
    """Selector for key-value database providers.

    Available providers:
        - redis: Redis client
    """

    _PROVIDERS = {
        "redis": "src.libs.database.key_value.redis.main.RedisClient",
    }
