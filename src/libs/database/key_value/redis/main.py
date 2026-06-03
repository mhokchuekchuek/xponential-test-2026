"""Redis client implementation."""

from typing import Any, Optional

from src.libs.database.key_value.base import BaseKeyValueClient
from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class RedisClient(BaseKeyValueClient):
    """Redis client wrapper."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        db: int = 0,
        password: Optional[str] = None,
        ssl: bool = False,
        decode_responses: bool = False,
    ):
        try:
            from redis import Redis
        except ImportError as exc:
            raise ImportError(
                "redis is required for the redis key-value provider. "
                "Install it with: uv pip install redis"
            ) from exc

        self._client = Redis(
            host=host,
            port=port,
            db=db,
            password=password,
            ssl=ssl,
            decode_responses=decode_responses,
        )
        logger.info("Redis client initialized (host=%s, port=%d, db=%d)", host, port, db)

    def get(self, key: str) -> Optional[Any]:
        return self._client.get(key)

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        if ttl:
            self._client.setex(key, ttl, value)
        else:
            self._client.set(key, value)

    def delete(self, key: str) -> None:
        self._client.delete(key)

    def exists(self, key: str) -> bool:
        return bool(self._client.exists(key))

    def get_client(self):
        """Get underlying Redis client instance."""
        return self._client
