"""Floor validator — reports unsupported labels only when configured.

Floor mixes numeric (`1`, `2`, `3`) and labels (`G`, `M`). All are valid for the
MVP, so this validator only reports required blanks. A configured ``allowed``
list can be passed later to flag unsupported labels without dropping rows.
"""

from __future__ import annotations

from typing import Any

from src.ingestor.modules.validators.base import (
    BaseValidator,
    ValidationResult,
    is_blank,
)


class FloorValidator(BaseValidator):
    def check(
        self,
        field_name: str,
        values: list[Any],
        required: bool = False,
        modules: dict[str, Any] | None = None,
    ) -> ValidationResult:
        issues: list[dict[str, Any]] = []
        if required:
            for index, value in enumerate(values):
                if is_blank(value):
                    issues.append(
                        {
                            "index": index,
                            "field": field_name,
                            "code": "required_blank",
                            "message": f"{field_name} is required",
                        }
                    )
        return ValidationResult(issues=issues)
