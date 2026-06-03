# Libs Layer Coding Rules

## Business Requirement

Reuse the `erp-multi-agent` libs-layer pattern to build shared infrastructure code for `xponential-test-2026` while avoiding ERP-specific logic and unnecessary providers.

## Source Basis

Use existing Knowledge Layer first:

- `erp-multi-agent-extension-conventions`
- `erp-multi-agent-runtime-layering`
- `erp-multi-agent-validation-gap`

Only reread upstream source when those records are stale or insufficient for the target implementation.

## Required Structure

```text
src/libs/
  <capability>/
    base.py
    selector.py
    <provider>/
      main.py
```

## Rules

- Put only reusable infrastructure in `src/libs/`: config, logging, database clients, vector stores, LLM clients, parsers, chunkers, prompt managers, and observability.
- Define stable base abstractions before provider implementations.
- Use selector/factory modules with an explicit provider registry instead of hardcoding provider classes in business logic.
- Provider implementations must receive configuration through constructor arguments, not hidden globals.
- External services must be swappable behind the same interface.
- Do not put ingestion flow, agent orchestration, API routes, or business decisions in `src/libs/`.
- Do not copy `.env`, secrets, generated files, caches, or provider code that is not needed yet.
- Prefer the smallest first slice: base selector + one capability + one provider.

## Implemented Capabilities

| Capability | Base | Selector | Providers | Status |
|---|---|---|---|---|
| base | — | `selector.py` (BaseToolSelector, nested+flat+logger) | — | done |
| logger | — | — | `logger.py` (get_logger, setup_logging) | done |
| configs | `base.py` (BaseConfigManager) | `selector.py` (ConfigSelector) | dynaconf | done |
| configs/env_interp | — | — | `env_interp.py` (@env VAR\|default) | done |
| database/key_value | `base.py` (BaseKeyValueClient) | `selector.py` (KeyValueSelector) | redis | done |
| database/sql | `base.py` (BaseSQLDatabase) | `selector.py` (SQLSelector) | sqlite | done |
| database/vector | `base.py` (BaseVectorStore) | `selector.py` (VectorStoreSelector) | qdrant | done |
| llm/client | `base.py` (BaseLLM) | `selector.py` (LLMClientSelector) | litellm, langchain | done |

## Adaptation Rules

- Change all `libs.*` imports to `src.libs.*`.
- Change all `from libs.logger.logger` to `from src.libs.logger.logger`.
- Do not import ERP-specific modules, LangGraph checkpointer wiring, or Streamlit UI code.
- Provider implementations that require external packages (redis, qdrant-client, openai, langchain-openai, dynaconf) must fail gracefully with ImportError hints if the package is missing.
- Keep base abstractions pure ABC — no vendor imports in base.py.
- Selector `_PROVIDERS` paths must use `src.libs.*` package format.

## Initial Reuse Scope

Start with:

1. `BaseToolSelector` pattern.
2. Logger helper.
3. One concrete capability only after its business need is clear.

Do not copy all `erp-multi-agent` libs at once.
