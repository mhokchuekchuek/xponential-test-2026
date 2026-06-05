"""Base class for ingestion pipeline stages.

Kept as a pure ABC with no vendor imports so stages stay swappable and unit-testable
without pulling in pandas, Qdrant, or the LLM client at import time.
"""

from abc import ABC, abstractmethod
from typing import Any

from src.libs.logger.logger import get_logger


class BaseStage(ABC):
    """Abstract base class for all pipeline stages.

    A stage reads its inputs from the shared ``ctx`` dict, writes its outputs
    back to ``ctx``, and checks its own required inputs at the start of
    ``process``. Returning ``True`` continues the pipeline; ``False``
    short-circuits it.
    """

    def __init__(
        self,
        modules: dict[str, Any] | None = None,
        args: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        self.modules = modules or {}
        self.args = args or {}
        self.logger = kwargs.get("logger") or get_logger(self.__class__.__module__)

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of the stage."""

    @abstractmethod
    def process(self, ctx: dict) -> bool:
        """Process the context dict: read inputs, write outputs.

        Returns True to continue, False to short-circuit.
        """
