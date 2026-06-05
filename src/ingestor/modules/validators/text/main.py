"""Text/category validator — reports blank required values, never drops rows."""

from __future__ import annotations

from typing import Any

from src.ingestor.modules.validators.base import (
    BaseValidator,
    ValidationResult,
    is_blank,
)


class TextValidator(BaseValidator):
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
