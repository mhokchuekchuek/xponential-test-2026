# Coding Rules

## Code Organization

All application logic should live under `src/`.

```text
src/
  libs/        # shared reusable utilities, clients, providers, base abstractions
  ingestor/    # data ingestion flows, parsers, validators, ingestion pipelines
  mall_chatbot/ # chatbot API, workflows, prompts, orchestration, tool usage logic
```

## Shared Rules

- Keep business-specific behavior out of `src/libs/`.
- Prefer small typed interfaces and provider implementations over hardcoded vendor logic.
- Use repo-local rules in the most specific matching folder before general coding rules.
- Do not copy code blindly from any source; adapt names, dependencies, and validation to this repo.
- Use `uv venv` for Python virtual environments and pin dependencies in `requirements.txt` with specific versions.

## Business Use-Case Rules

- `libs/` — see `libs/index.md`.
- `data-ingestion/` — see `data-ingestion/index.md`.
- `mall_chatbot/` — see `mall-chatbot/index.md`.
- `python-environment/` — see `python-environment/index.md`.

## Ingestor Convention

- `src/ingestor/` follows a stage/pipeline pattern: a `Pipeline` orchestrator runs
  `BaseStage` implementations in the order declared in `pipeline.yaml`, passing a single
  `ctx` dict through each stage. Ingestion-specific code stays out of `src/libs/`.
