# Data Ingestion Module and Selector Rules

## What Modules Mean

Modules are configured dependencies injected into stages. They wrap reusable capabilities
such as embedding and vector storage. Modules are built once in the composition root and
passed into stages; stages use interfaces, not vendor constructors.

## Required Files

```text
src/ingestor/main.py
src/ingestor/stages/selector.py
config/module_config.yaml
src/libs/**/selector.py
```

## Module I/O

Input:

- `modules` section from `module_config.yaml`
- provider names and args
- selectors from `src.libs.*` and `src.ingestor.stages.selector`

Output:

- `modules: dict[str, object]` keyed by module name, for example `embedding` and
  `vector_store`
- stage instances with only the modules they requested in `pipeline.yaml`

## Selector Rules

- Use `StageSelector` to build stages from provider names.
- Use `LLMClientSelector` to build the embedding module.
- Use `VectorStoreSelector` to build the vector-store module.
- Selector registries must be explicit provider maps, not dynamic filesystem scanning.
- Selector provider paths use `src.*` import paths.
- Unknown provider names fail fast with a clear error.

## LLM / Embedding Module Rules

- Writer calls `BaseLLM.embed(...)`.
- Embeddings go through the configured LLM provider selected by `LLMClientSelector`.
- The writer must not import `openai` or call a remote API directly.
- Provider URL, model, timeout, retries, and credentials come from config/environment.

## Vector Store Module Rules

- Writer talks to `BaseVectorStore`, not a concrete vector-store client.
- In-process/test mode is selected through config args for default integration tests.
- Network service mode is selected through config args for local or Docker service runs.
- Payload indexes and filters belong in reusable vector-store capabilities, not in
  ingestion-specific branches.

## Must Not

- Do not instantiate vendor clients inside `Pipeline` or ordinary stage logic.
- Do not pass raw config dicts deep into business logic when a module/interface is enough.
- Do not hide provider settings in globals.
- Do not add a module unless a stage references it by name.
