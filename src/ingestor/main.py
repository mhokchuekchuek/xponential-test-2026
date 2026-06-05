"""Ingestion composition root."""

from __future__ import annotations

from typing import Any

from config.manage import ConfigManager
from src.ingestor.pipeline.main import Pipeline
from src.libs.database.vector.selector import VectorStoreSelector
from src.libs.llm.client.selector import LLMClientSelector
from src.libs.logger.logger import get_logger, setup_logging

logger = get_logger(__name__)


def _coerce_value(key: str, value: Any) -> Any:
    if value == "":
        return None
    if key in {"port", "vector_size", "max_tokens"} and isinstance(value, str):
        if value.isdigit():
            return int(value)
    if key in {"create_collection"} and isinstance(value, str):
        return value.lower() in {"1", "true", "yes", "on"}
    return value


def _coerce_args(args: dict[str, Any]) -> dict[str, Any]:
    return {key: _coerce_value(key, value) for key, value in args.items()}


def build_modules(
    module_configs: dict[str, dict[str, Any]],
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    modules = dict(overrides or {})

    for name, module_config in module_configs.items():
        if name in modules:
            continue

        provider = module_config.get("provider")
        args = _coerce_args(module_config.get("args") or {})

        if name == "embedding":
            modules[name] = LLMClientSelector.create(provider, **args)
        elif name in {"vector_store", "mall_reference"}:
            modules[name] = VectorStoreSelector.create(provider, **args)
        else:
            raise ValueError(f"Unknown module name: {name}")

    return modules


def create_pipeline(
    config: dict[str, Any] | None = None,
    modules: dict[str, Any] | None = None,
) -> Pipeline:
    config = config or ConfigManager().as_dict()
    module_configs = config.get("modules") or {}
    resolved_modules = build_modules(module_configs, overrides=modules)
    return Pipeline(
        stage_configs=(config.get("pipeline") or {}).get("stages") or [],
        modules=resolved_modules,
        schemas=config.get("schemas") or {},
        documents=config.get("documents") or {},
        payload_indexes=config.get("payload_indexes") or {},
    )


def run(
    config: dict[str, Any] | None = None,
    modules: dict[str, Any] | None = None,
    ctx: dict[str, Any] | None = None,
) -> tuple[bool, dict[str, Any]]:
    ctx = ctx if ctx is not None else {}
    pipeline = create_pipeline(config=config, modules=modules)
    return pipeline.run(ctx), ctx


def _source_count(ctx: dict[str, Any]) -> int | None:
    raw = ctx.get("raw_df")
    if raw is not None:
        return len(raw)
    df = ctx.get("df")
    return len(df) if df is not None else None


def main() -> None:
    setup_logging()
    success, ctx = run()
    logger.info(
        "Ingestion finished (success=%s, source=%s, issues=%d, warnings=%d, "
        "documents=%d, written=%s)",
        success,
        _source_count(ctx),
        sum(
            len(field.get("issues") or [])
            for field in (ctx.get("validation_report") or {}).values()
        ),
        len(ctx.get("validation_warnings") or []),
        len(ctx.get("documents") or []),
        ctx.get("written"),
    )
    raise SystemExit(0 if success else 1)


if __name__ == "__main__":
    main()
