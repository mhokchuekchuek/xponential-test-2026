"""Time validator — reports unparseable non-blank values, never drops rows."""

from __future__ import annotations

from typing import Any

from src.ingestor.modules.normalizers.time.main import normalize_time
from src.ingestor.modules.validators.base import (
    BaseValidator,
    ValidationResult,
    is_blank,
)


class TimeValidator(BaseValidator):
    def check(
        self,
        field_name: str,
        values: list[Any],
        required: bool = False,
        modules: dict[str, Any] | None = None,
    ) -> ValidationResult:
        issues: list[dict[str, Any]] = []
        warnings: list[dict[str, Any]] = []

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
            if normalize_time(value) is None:
                warnings.append(
                    {
                        "index": index,
                        "field": field_name,
                        "code": "unparseable_time",
                        "message": f"{field_name} value '{value}' is not parseable",
                    }
                )

        return ValidationResult(issues=issues, warnings=warnings)
