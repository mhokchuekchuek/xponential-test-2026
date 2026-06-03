# Coding Rules

## Code Organization

All application logic should live under `src/`.

```text
src/
  libs/        # shared reusable utilities, clients, providers, base abstractions
  ingestor/    # data ingestion flows, parsers, validators, ingestion pipelines
  agents/      # agent workflows, prompts, orchestration, tool usage logic
```

## Shared Rules

- Keep business-specific behavior out of `src/libs/`.
- Prefer small typed interfaces and provider implementations over hardcoded vendor logic.
- Use repo-local rules in the most specific matching folder before general coding rules.
- Do not copy upstream files blindly; adapt names, dependencies, and validation to this repo.
- Use `uv venv` for Python virtual environments and pin dependencies in `requirements.txt` with specific versions.

## Business Use-Case Rules

- `libs/` — see `libs/index.md`.
- `python-environment/` — see `python-environment/index.md`.
