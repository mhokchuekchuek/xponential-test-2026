"""CSV loader stage."""

from pathlib import Path

from src.ingestor.stages.base import BaseStage


class LoaderStage(BaseStage):
    @property
    def name(self) -> str:
        return "loader"

    def process(self, ctx: dict) -> bool:
        provider = self.args.get("provider", "csv")
        if provider != "csv":
            self.logger.error("Unsupported loader provider: %s", provider)
            return False

        path = Path(str(self.args.get("path", "")))
        if not path.exists() or not path.is_file():
            self.logger.error("Input path is not readable: %s", path)
            return False

        try:
            import pandas as pd
        except ImportError as exc:
            raise ImportError(
                "pandas is required for CSV ingestion. Install it with: uv pip install pandas"
            ) from exc

        try:
            ctx["df"] = pd.read_csv(path)
        except Exception:
            self.logger.exception("Failed to read CSV: %s", path)
            return False

        self.logger.info("Loaded %d rows from %s", len(ctx["df"]), path)
        return True
