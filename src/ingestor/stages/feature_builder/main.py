"""Build vector documents from normalized records.

Consumes the configured ``documents.<ref>`` shape: ``id_from``,
``fallback_id_from``, ``metadata``, ``embed_text.fields``, ``include_time_minutes``,
and ``include_cross_midnight``. Builds exactly one document per source row with a
deterministic id, embedding text, normalized metadata, derived time minutes,
``cross_midnight``, and validation traceability. No embedding or vector writes.
"""

from __future__ import annotations

import uuid
from typing import Any

from src.ingestor.modules.normalizers.time.main import time_to_minutes
from src.ingestor.stages.base import BaseStage


def is_blank(value: Any) -> bool:
    try:
        import pandas as pd
    except ImportError:
        pd = None

    if pd is not None and pd.isna(value):
        return True
    return value is None or (isinstance(value, str) and value.strip() == "")


def clean_payload_value(value: Any) -> Any:
    if is_blank(value):
        return None
    return value


class FeatureBuilderStage(BaseStage):
    @property
    def name(self) -> str:
        return "feature_builder"

    def _id_fields(self) -> list[str]:
        return self.args.get("id_from") or []

    def _fallback_id_fields(self) -> list[str]:
        return self.args.get("fallback_id_from") or []

    def _metadata_fields(self) -> list[str]:
        return self.args.get("metadata") or []

    def _embed_fields(self) -> list[str]:
        embed = self.args.get("embed_text") or {}
        return embed.get("fields") or embed.get("mixed_cols") or []

    def _df_columns_required(self) -> list[str]:
        """Columns that must exist on the DataFrame (excludes derived/synthetic)."""
        synthetic = {"_source_row_number", "validation_status", "validation_warnings"}
        columns: list[str] = []
        columns.extend(self._id_fields())
        columns.extend(self._embed_fields())
        columns.extend(
            field for field in self._metadata_fields() if field not in synthetic
        )
        return sorted({c for c in columns if c not in synthetic})

    def _build_id(self, row, position: int) -> str:
        id_fields = self._id_fields()
        usable = [
            str(row[field]).strip()
            for field in id_fields
            if field in row and not is_blank(row[field])
        ]
        if len(usable) == len(id_fields) and usable:
            natural_key = "|".join(usable)
        else:
            fallback_fields = self._fallback_id_fields()
            parts = []
            for field in fallback_fields:
                if field == "_source_row_number":
                    parts.append(str(position))
                elif field in row and not is_blank(row[field]):
                    parts.append(str(row[field]).strip())
            if not parts:
                parts = [str(position)]
            natural_key = "row|" + "|".join(parts)
        return str(uuid.uuid5(uuid.NAMESPACE_URL, natural_key))

    def _build_embed_text(self, row) -> str:
        embed_config = self.args.get("embed_text") or {}
        separator = embed_config.get("separator", " | ")
        values = [
            str(row[column]).strip()
            for column in self._embed_fields()
            if column in row and not is_blank(row[column])
        ]
        return separator.join(values)

    def _build_metadata(
        self,
        row,
        position: int,
        embed_text: str,
        row_warnings: list[dict[str, Any]],
    ) -> dict[str, Any]:
        metadata: dict[str, Any] = {}
        synthetic = {"validation_status", "validation_warnings"}
        for column in self._metadata_fields():
            if column in synthetic:
                continue
            if column not in row:
                continue
            value = clean_payload_value(row[column])
            if value is not None:
                metadata[column] = value

        open_minutes = None
        close_minutes = None
        if self.args.get("include_time_minutes"):
            open_minutes = time_to_minutes(row.get("open_time"))
            close_minutes = time_to_minutes(row.get("close_time"))
            if open_minutes is not None:
                metadata["open_minutes"] = open_minutes
            if close_minutes is not None:
                metadata["close_minutes"] = close_minutes

        if self.args.get("include_cross_midnight"):
            if open_minutes is not None and close_minutes is not None:
                metadata["cross_midnight"] = close_minutes < open_minutes

        # Validation traceability.
        if "validation_status" in self._metadata_fields():
            metadata["validation_status"] = "warning" if row_warnings else "ok"
        if "validation_warnings" in self._metadata_fields() and row_warnings:
            metadata["validation_warnings"] = [
                w.get("code", "warning") for w in row_warnings
            ]

        metadata["text"] = embed_text
        return metadata

    def process(self, ctx: dict) -> bool:
        if "df" not in ctx:
            self.logger.error("Feature builder requires ctx['df']")
            return False

        df = ctx["df"]
        missing_columns = [
            column for column in self._df_columns_required() if column not in df.columns
        ]
        if missing_columns:
            self.logger.error("Feature builder missing columns: %s", missing_columns)
            return False

        # Group upstream warnings by row index for per-document traceability.
        warnings_by_row: dict[int, list[dict[str, Any]]] = {}
        for warning in (ctx.get("validation_warnings") or []) + (
            ctx.get("normalization_warnings") or []
        ):
            index = warning.get("index")
            if index is not None:
                warnings_by_row.setdefault(int(index), []).append(warning)

        documents = []
        for position, (_, row) in enumerate(df.iterrows()):
            embed_text = self._build_embed_text(row)
            row_warnings = warnings_by_row.get(position, [])
            documents.append(
                {
                    "id": self._build_id(row, position),
                    "embed_text": embed_text,
                    "metadata": self._build_metadata(
                        row, position, embed_text, row_warnings
                    ),
                }
            )

        ctx["documents"] = documents
        self.logger.info("Built %d documents", len(documents))
        return True
