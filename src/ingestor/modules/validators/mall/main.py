"""Mall validator — non-destructive reference check + correction production.

Behavior (see requirements/data-ingestion/pipelines/validator.md):

- Load the configured mall reference once per run, if available.
- Group raw mall values by a comparison key (lowercase, alphanumeric only).
- If a group's key matches an existing reference value, that reference value is
  the canonical form.
- If no reference mapping exists, the first non-blank raw value observed for the
  group becomes the canonical form for this run, and the group is reported as an
  unknown/batch-canonicalized warning.
- Emit ``{raw_value: canonical_value}`` corrections only when raw != canonical.
- Blank required values are reported as issues; rows are never dropped.
"""

from __future__ import annotations

import re
from typing import Any

from src.ingestor.modules.validators.base import (
    BaseValidator,
    ValidationResult,
    is_blank,
)

REFERENCE_FIELD = "mall_name"


def comparison_key(value: Any) -> str:
    """Normalize a mall value to a comparison key (lowercase, alnum only)."""
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def _load_reference(modules: dict[str, Any] | None) -> dict[str, str]:
    """Return ``{comparison_key: canonical_value}`` from the reference module.

    Loaded once per run. An empty or unavailable reference is not fatal; the
    validator falls back to the first-seen batch value per group.
    """
    if not modules:
        return {}
    reference = modules.get("mall_reference")
    if reference is None or not hasattr(reference, "list_payload_values"):
        return {}
    try:
        values = reference.list_payload_values(REFERENCE_FIELD)
    except Exception:
        return {}
    return {comparison_key(value): value for value in values if not is_blank(value)}


class MallValidator(BaseValidator):
    def check(
        self,
        field_name: str,
        values: list[Any],
        required: bool = False,
        modules: dict[str, Any] | None = None,
    ) -> ValidationResult:
        reference = _load_reference(modules)

        issues: list[dict[str, Any]] = []
        warnings: list[dict[str, Any]] = []
        corrections: dict[str, str] = {}
        canonical_by_key: dict[str, str] = {}
        warned_keys: set[str] = set()

        for index, value in enumerate(values):
            if is_blank(value):
                if required:
                    issues.append(
                        {
                            "index": index,
                            "field": field_name,
                            "code": "required_blank",
                            "message": f"{field_name} is required",
                        }
                    )
                continue

            raw = str(value)
            key = comparison_key(raw)

            if key in reference:
                canonical = reference[key]
            elif key in canonical_by_key:
                canonical = canonical_by_key[key]
            else:
                # No reference mapping: first non-blank raw value seen for this
                # group becomes canonical for the run.
                canonical = raw.strip()
                canonical_by_key[key] = canonical
                if key not in warned_keys:
                    warnings.append(
                        {
                            "index": index,
                            "field": field_name,
                            "code": "unknown_mall",
                            "message": (
                                f"{field_name} '{raw}' not in reference; "
                                f"canonicalized to batch value '{canonical}'"
                            ),
                        }
                    )
                    warned_keys.add(key)

            if raw != canonical:
                corrections[raw] = canonical

        return ValidationResult(
            issues=issues,
            warnings=warnings,
            corrections=corrections,
        )
