"""Schema validator stage — non-destructive reference check + corrections.

Orchestration only. The stage fails fast when a required schema column is
missing, then loops configured schema fields, delegates each field to a typed
validator module, and merges results into ``ctx["validation_report"]``,
``ctx["validation_warnings"]``, and ``ctx["corrections"]``. It never drops rows:
``ctx["df"]`` is passed through unchanged.
"""

from __future__ import annotations

from typing import Any

from src.ingestor.modules.validators.selector import ValidatorSelector
from src.ingestor.stages.base import BaseStage


class ValidatorStage(BaseStage):
    @property
    def name(self) -> str:
        return "validator"

    @staticmethod
    def _fields(schema: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """Return ``{column: {type, required, ...}}`` from a nested schema."""
        fields = schema.get("fields") if isinstance(schema, dict) else None
        return fields or {}

    def process(self, ctx: dict) -> bool:
        if "df" not in ctx:
            self.logger.error("Validator requires ctx['df']")
            return False

        schema: dict[str, Any] = self.args.get("schema") or {}
        fields = self._fields(schema)
        if not fields:
            self.logger.error("Validator requires a schema with fields")
            return False

        df = ctx["df"]
        missing_columns = [column for column in fields if column not in df.columns]
        if missing_columns:
            self.logger.error("CSV missing required columns: %s", missing_columns)
            return False

        report: dict[str, Any] = ctx.get("validation_report") or {}
        warnings: list[dict[str, Any]] = list(ctx.get("validation_warnings") or [])
        corrections: dict[str, dict[str, str]] = dict(ctx.get("corrections") or {})

        for column, field_cfg in fields.items():
            type_name = field_cfg.get("type", "text")
            required = bool(field_cfg.get("required", False))
            validator = ValidatorSelector.create(
                type_name if type_name in ValidatorSelector._PROVIDERS else "text"
            )
            values = df[column].tolist()
            result = validator.check(
                field_name=column,
                values=values,
                required=required,
                modules=self.modules,
            )

            report[column] = {
                "type": type_name,
                "required": required,
                "issues": result["issues"],
            }
            warnings.extend(result["warnings"])
            if result["corrections"]:
                corrections.setdefault(column, {}).update(result["corrections"])

        ctx["validation_report"] = report
        ctx["validation_warnings"] = warnings
        ctx["corrections"] = corrections

        issue_count = sum(len(field["issues"]) for field in report.values())
        self.logger.info(
            "Validated %d rows (issues=%d, warnings=%d, corrected_fields=%d); no rows dropped",
            len(df),
            issue_count,
            len(warnings),
            len(corrections),
        )
        return True
