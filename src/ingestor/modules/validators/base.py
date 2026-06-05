"""Base class for typed validator modules.

A typed validator inspects one schema field's raw values and returns issues,
warnings, and correction mappings. Validators are non-destructive: they never
remove rows. The validator stage merges each module's result into
``ctx["validation_report"]``, ``ctx["validation_warnings"]``, and
``ctx["corrections"]``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


def is_blank(value: Any) -> bool:
    """Return True for None, NaN, or whitespace-only strings."""
    try:
        import pandas as pd
    except ImportError:
        pd = None

    if pd is not None and pd.isna(value):
        return True
    return value is None or (isinstance(value, str) and value.strip() == "")


class ValidationResult(dict):
    """Typed validator output: ``issues``, ``warnings``, ``corrections``.

    A plain dict subclass so results stay JSON-friendly and easy to merge.
    """

    def __init__(
        self,
        issues: list[dict[str, Any]] | None = None,
        warnings: list[dict[str, Any]] | None = None,
        corrections: dict[str, str] | None = None,
    ) -> None:
        super().__init__(
            issues=issues or [],
            warnings=warnings or [],
            corrections=corrections or {},
        )


class BaseValidator(ABC):
    """Abstract base class for typed field validators."""

    @abstractmethod
    def check(
        self,
        field_name: str,
        values: list[Any],
        required: bool = False,
        modules: dict[str, Any] | None = None,
    ) -> ValidationResult:
        """Inspect a field's raw ``values`` and return a ``ValidationResult``.

        ``values`` is an ordered list aligned to the source rows so issue
        indexes refer to row positions. Implementations must never drop rows.
        """
