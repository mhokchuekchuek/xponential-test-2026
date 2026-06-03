"""Langfuse prompt manager for centralized prompt management."""

import os
from typing import Any, Optional

from src.libs.llm.prompt_manager.base import BasePromptManager
from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class LangfusePromptManager(BasePromptManager):
    """Langfuse client for centralized prompt management."""

    def __init__(
        self,
        public_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        host: Optional[str] = None,
        enabled: bool = True,
        **kwargs,
    ):
        self.enabled = enabled
        self._available = False
        self.client = None

        if not enabled:
            logger.info("Langfuse prompt manager disabled by configuration")
            return

        try:
            from langfuse import Langfuse
        except ImportError as exc:
            raise ImportError(
                "langfuse is required for the langfuse prompt provider. "
                "Install it with: uv pip install langfuse"
            ) from exc

        self.public_key = public_key or os.getenv("LANGFUSE_PUBLIC_KEY")
        self.secret_key = secret_key or os.getenv("LANGFUSE_SECRET_KEY")
        self.host = host or os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

        if not self.public_key or not self.secret_key:
            logger.warning(
                "Langfuse API keys not provided. Prompt manager will be disabled."
            )
            return

        try:
            self.client = Langfuse(
                public_key=self.public_key,
                secret_key=self.secret_key,
                host=self.host,
            )
            self._available = True
            logger.info("Langfuse prompt manager initialized (host=%s)", self.host)
        except Exception as e:
            logger.error("Failed to initialize Langfuse prompt manager: %s", e)

    def is_available(self) -> bool:
        return self._available and self.client is not None

    def get_prompt(
        self,
        name: str,
        version: Optional[int] = None,
        label: Optional[str] = None,
    ) -> Any:
        if not self.is_available():
            raise RuntimeError("Langfuse prompt manager is not available.")

        try:
            if version is not None:
                prompt = self.client.get_prompt(name, version=version)
            elif label:
                prompt = self.client.get_prompt(name, label=label)
            else:
                prompt = self.client.get_prompt(name)

            logger.debug("Retrieved prompt '%s' from Langfuse", name)
            return prompt
        except Exception as e:
            logger.error("Failed to get prompt '%s': %s", name, e)
            raise

    def upload_prompt(
        self,
        name: str,
        prompt: str,
        config: Optional[dict] = None,
        labels: Optional[list] = None,
    ) -> Any:
        if not self.is_available():
            raise RuntimeError("Langfuse prompt manager is not available.")

        try:
            result = self.client.create_prompt(
                name=name,
                prompt=prompt,
                config=config or {},
                labels=labels or [],
            )
            logger.info("Uploaded prompt '%s' to Langfuse", name)
            return result
        except Exception as e:
            logger.error("Failed to upload prompt '%s': %s", name, e)
            raise
