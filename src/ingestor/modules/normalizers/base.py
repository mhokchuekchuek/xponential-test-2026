"""Base class for typed normalizer modules.

A typed normalizer maps one raw value to its normalized form, applying
validator-produced corrections when relevant. Normalizers are non-destructive at
the row level: they transform values but never remove rows. They return
``(normalized_value, trace)`` so the normalizer stage can record correction or
fallback outcomes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


def is_null(value: Any) -> bool:
    try:
        import pandas as pd
    except ImportError:
        pd = None

    return bool(pd is not None and pd.isna(value))


def clean_text(value: Any) -> str | None:
    """Strip a value to text, returning None for null/NaN."""
    if is_null(value):
        return None
    return str(value).strip()


class BaseNormalizer(ABC):
    """Abstract base class for typed field normalizers."""

    @abstractmethod
    def normalize(
        self,
        value: Any,
        field_corrections: dict[str, str] | None = None,
    ) -> tuple[Any, dict[str, Any] | None]:
        """Return ``(normalized_value, trace)`` for one raw ``value``.

        ``trace`` is optional per-value metadata (e.g. correction applied,
        fallback used, unparseable) or ``None`` when there is nothing to record.
        """
