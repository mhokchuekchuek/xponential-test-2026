"""Value normalizer stage — apply validator corrections + typed normalization.

Orchestration only. Requires ``ctx["df"]`` and ``ctx["corrections"]`` from the
validator. Keeps a pre-normalization copy in ``ctx["raw_df"]`` for traceability,
loops configured schema fields, delegates each field to a typed normalizer
module, writes normalized values back to ``ctx["df"]``, and preserves row count.
"""

from __future__ import annotations

from typing import Any

from src.ingestor.modules.normalizers.selector import NormalizerSelector
from src.ingestor.stages.base import BaseStage


class NormalizerStage(BaseStage):
    @property
    def name(self) -> str:
        return "normalizer"

    @staticmethod
    def _fields(schema: dict[str, Any]) -> dict[str, dict[str, Any]]:
        fields = schema.get("fields") if isinstance(schema, dict) else None
        return fields or {}

    def process(self, ctx: dict) -> bool:
        if "df" not in ctx:
            self.logger.error("Normalizer requires ctx['df']")
            return False
        if "corrections" not in ctx:
            self.logger.error("Normalizer requires ctx['corrections'] from validator")
            return False

        schema: dict[str, Any] = self.args.get("schema") or {}
        fields = self._fields(schema)
        if not fields:
            self.logger.error("Normalizer requires a schema with fields")
            return False

        df = ctx["df"].copy()
        ctx["raw_df"] = ctx["df"].copy()
        corrections: dict[str, dict[str, str]] = ctx.get("corrections") or {}

        report: dict[str, Any] = {}
        warnings: list[dict[str, Any]] = list(ctx.get("normalization_warnings") or [])

        for column, field_cfg in fields.items():
            if column not in df.columns:
                self.logger.error("Normalizer missing column: %s", column)
                return False

            type_name = field_cfg.get("type", "text")
            normalizer = NormalizerSelector.create(
                type_name if type_name in NormalizerSelector._PROVIDERS else "text"
            )
            field_corrections = corrections.get(column) or {}

            normalized_values = []
            applied = 0
            for index, value in enumerate(df[column].tolist()):
                normalized, trace = normalizer.normalize(value, field_corrections)
                normalized_values.append(normalized)
                if trace is None:
                    continue
                status = trace.get("status")
                if status == "corrected":
                    applied += 1
                elif status == "unparseable":
                    warnings.append(
                        {
                            "index": index,
                            "field": column,
                            "code": "unparseable_value",
                            "raw": trace.get("raw"),
                        }
                    )

            df[column] = normalized_values
            report[column] = {"type": type_name, "corrections_applied": applied}

        ctx["df"] = df
        ctx["normalization_report"] = report
        ctx["normalization_warnings"] = warnings
        self.logger.info(
            "Normalized %d rows (warnings=%d); row count preserved",
            len(df),
            len(warnings),
        )
        return True
