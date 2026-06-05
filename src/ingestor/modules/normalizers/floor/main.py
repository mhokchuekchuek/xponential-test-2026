"""Floor normalizer — trim and preserve labels such as ``1``, ``2``, ``G``, ``M``."""

from __future__ import annotations

from typing import Any

from src.ingestor.modules.normalizers.base import BaseNormalizer, clean_text


class FloorNormalizer(BaseNormalizer):
    def normalize(
        self,
        value: Any,
        field_corrections: dict[str, str] | None = None,
    ) -> tuple[Any, dict[str, Any] | None]:
        return clean_text(value), None
