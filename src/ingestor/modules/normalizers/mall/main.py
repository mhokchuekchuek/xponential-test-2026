"""Mall normalizer — apply validator corrections, else cleaned-raw fallback.

The normalizer does not re-derive canonical mall names. It applies the
``{raw: canonical}`` corrections produced by the validator. When a raw value has
no correction, it keeps a cleaned raw fallback (whitespace collapsed) and records
a fallback trace. It must not guess canonical forms (e.g. title-casing), because
canonicalization is the validator's responsibility.
"""

from __future__ import annotations

import re
from typing import Any

from src.ingestor.modules.normalizers.base import BaseNormalizer, clean_text


def _clean_raw(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


class MallNormalizer(BaseNormalizer):
    def normalize(
        self,
        value: Any,
        field_corrections: dict[str, str] | None = None,
    ) -> tuple[Any, dict[str, Any] | None]:
        cleaned = clean_text(value)
        if cleaned is None:
            return None, None

        corrections = field_corrections or {}
        if value in corrections:
            return corrections[value], {"raw": value, "status": "corrected"}
        if cleaned in corrections:
            return corrections[cleaned], {"raw": cleaned, "status": "corrected"}

        return _clean_raw(cleaned), {"raw": cleaned, "status": "fallback"}
