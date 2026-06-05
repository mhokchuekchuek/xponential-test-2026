"""Pipeline orchestrator."""

from __future__ import annotations

from typing import Any

from src.ingestor.stages.selector import StageSelector
from src.libs.logger.logger import get_logger

logger = get_logger(__name__)


class Pipeline:
    """Run enabled ingestion stages in configured order."""

    def __init__(
        self,
        stage_configs: list[dict[str, Any]],
        modules: dict[str, Any] | None = None,
        schemas: dict[str, Any] | None = None,
        documents: dict[str, Any] | None = None,
        payload_indexes: dict[str, Any] | None = None,
    ) -> None:
        self.stage_configs = stage_configs
        self.modules = modules or {}
        self.schemas = schemas or {}
        self.documents = documents or {}
        self.payload_indexes = payload_indexes or {}

    def _stage_args(self, stage_config: dict[str, Any]) -> dict[str, Any]:
        args = dict(stage_config.get("args") or {})

        schema_ref = args.get("schema_ref")
        if schema_ref:
            if schema_ref not in self.schemas:
                raise ValueError(f"Unknown schema_ref '{schema_ref}'")
            args["schema"] = self.schemas[schema_ref]

        document_ref = args.get("document_ref")
        if document_ref:
            if document_ref not in self.documents:
                raise ValueError(f"Unknown document_ref '{document_ref}'")
            args.update(self.documents[document_ref])

        payload_index_ref = args.get("payload_index_ref")
        if payload_index_ref:
            if payload_index_ref not in self.payload_indexes:
                raise ValueError(f"Unknown payload_index_ref '{payload_index_ref}'")
            args["payload_indexes"] = self.payload_indexes[payload_index_ref]

        return args

    def _stage_modules(self, args: dict[str, Any]) -> dict[str, Any]:
        module_names = args.get("modules") or []
        missing = [name for name in module_names if name not in self.modules]
        if missing:
            raise ValueError(f"Missing modules for stage: {missing}")
        return {name: self.modules[name] for name in module_names}

    def _create_stage(self, stage_config: dict[str, Any]):
        name = stage_config.get("name")
        if not name:
            raise ValueError("Stage config missing 'name'")
        args = self._stage_args(stage_config)
        modules = self._stage_modules(args)
        return StageSelector.create(
            name,
            modules=modules,
            args=args,
            logger=logger,
        )

    def run(self, ctx: dict[str, Any] | None = None) -> bool:
        ctx = ctx if ctx is not None else {}

        for stage_config in self.stage_configs:
            name = stage_config.get("name", "<unknown>")
            if not stage_config.get("enabled", True):
                logger.info("Skipping disabled stage '%s'", name)
                continue

            try:
                stage = self._create_stage(stage_config)
                logger.info("Running stage '%s'", stage.name)
                should_continue = stage.process(ctx)
            except Exception:
                logger.exception("Stage '%s' failed unexpectedly", name)
                return False

            if not should_continue:
                logger.error("Stage '%s' stopped the pipeline", name)
                return False

        return True
