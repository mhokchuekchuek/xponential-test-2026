"""Time normalizer — parse supported formats into 24-hour ``HH:MM``.

Supported raw formats come from data-shape.md: ``10:00 AM``, ``10am``, ``08:00``,
``9.30``, ``0900``, ``22.00``, ``10:00 PM``, ``21.30``, ``2200``, ``8:00 PM``,
``10pm``, ``10.00``. Unparseable optional values become ``None`` (the stage logs
a warning); ambiguous values are never guessed.
"""

from __future__ import annotations

import re
from typing import Any

from src.ingestor.modules.normalizers.base import BaseNormalizer, clean_text


def _format_time(hour: int, minute: int) -> str | None:
    if 0 <= hour <= 23 and 0 <= minute <= 59:
        return f"{hour:02d}:{minute:02d}"
    return None


def normalize_time(value: Any) -> str | None:
    """Return 24-hour ``HH:MM`` for a parseable value, else ``None``."""
    cleaned = clean_text(value)
    if not cleaned:
        return None

    text = re.sub(r"\s+", "", cleaned.lower())

    am_pm_match = re.match(r"^(\d{1,2})(?::?(\d{2}))?(am|pm)$", text)
    if am_pm_match:
        hour = int(am_pm_match.group(1))
        minute = int(am_pm_match.group(2) or 0)
        marker = am_pm_match.group(3)
        if marker == "pm" and hour != 12:
            hour += 12
        if marker == "am" and hour == 12:
            hour = 0
        return _format_time(hour, minute)

    compact_match = re.match(r"^(\d{3,4})$", text)
    if compact_match:
        digits = compact_match.group(1).zfill(4)
        return _format_time(int(digits[:2]), int(digits[2:]))

    separator_match = re.match(r"^(\d{1,2})[:.](\d{2})$", text)
    if separator_match:
        return _format_time(
            int(separator_match.group(1)),
            int(separator_match.group(2)),
        )

    return None


def time_to_minutes(value: Any) -> int | None:
    """Return minutes-from-midnight for a parseable time, else ``None``."""
    normalized = normalize_time(value)
    if normalized is None:
        return None
    hour, minute = normalized.split(":", 1)
    return int(hour) * 60 + int(minute)


class TimeNormalizer(BaseNormalizer):
    def normalize(
        self,
        value: Any,
        field_corrections: dict[str, str] | None = None,
    ) -> tuple[Any, dict[str, Any] | None]:
        cleaned = clean_text(value)
        normalized = normalize_time(value)
        if normalized is None and cleaned:
            return None, {"raw": cleaned, "status": "unparseable"}
        return normalized, None
