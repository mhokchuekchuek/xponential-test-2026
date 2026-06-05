"""Shop source formatting tool."""

from typing import Any


class ShopSourceFormatterTool:
    """Format retrieved shop sources for grounded answering."""

    DISPLAY_FIELDS = (
        "shop_name",
        "mall_name",
        "category",
        "floor",
        "description",
        "open_time",
        "close_time",
    )

    @staticmethod
    def normalize_sources(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Normalize raw vector records into API-friendly source dictionaries."""
        normalized = []
        for source in sources:
            metadata = dict(source.get("metadata") or {})
            text = source.get("text") or metadata.get("text")
            normalized.append(
                {
                    "id": source.get("id"),
                    "score": source.get("score"),
                    "metadata": metadata,
                    "text": text,
                }
            )
        return normalized

    def format_context(self, sources: list[dict[str, Any]]) -> str:
        """Build a compact context block from retrieved records."""
        lines = []
        for index, source in enumerate(self.normalize_sources(sources), start=1):
            metadata = source["metadata"]
            fields = [
                f"{field}={metadata[field]}"
                for field in self.DISPLAY_FIELDS
                if metadata.get(field) not in {None, ""}
            ]
            text = source.get("text")
            if text and "text" not in metadata:
                fields.append(f"text={text}")
            lines.append(f"Source {index}: " + "; ".join(fields))
        return "\n".join(lines)
