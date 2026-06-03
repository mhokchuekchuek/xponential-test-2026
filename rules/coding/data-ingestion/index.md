# Data Ingestion Coding Rules

## Business Requirement

Turn `shops.csv` into a clean, queryable vector index for the Retail RAG chatbot
(ClickUp `86exuhyar`). Data ingestion must read, validate, clean/normalize, build one
document per shop, embed, and store to a vector DB through an ordered, config-driven
pipeline (rules task `86exujxe1`).

## Source Basis

Use existing Knowledge Layer first:

- `mlp-intrusion-backend-pipeline-architecture` — pipeline/stages/ctx pattern.
- `mlp-intrusion-backend-config-conventions` — declarative yaml + define-once.
- `mlp-intrusion-backend-selector-cross-ref` — StageSelector == `BaseToolSelector`.
- `erp-multi-agent-ingestion-pipeline` — reference flow (parse → embed → vector).

Design home: `requirements/data-ingestion/pipeline-design.md`.
Input shape: `requirements/data-ingestion/data-shape.md`.
Only reread upstream source when those records are stale or insufficient.

## Required Structure

```text
src/ingestor/
  main.py              # composition root
  config/
    manage.py          # ConfigManager (reuse src/libs/configs + env_interp)
    pipeline.yaml      # stages list + order + enabled + args
    module_config.yaml # writer deps + schemas
  pipeline/main.py     # Pipeline orchestrator
  stages/
    base.py            # BaseStage(ABC): name + process(ctx) -> bool
    selector.py        # StageSelector (flat _PROVIDERS)
    loader/ validator/ normalizer/ feature_builder/ writer/
scripts/ingest.py      # thin entry -> ingestor.main
```

## Rules

### Layer boundary

- All ingestion-specific code lives under `src/ingestor/`. Do not add it to `src/libs/`.
- Reuse `src/libs/` only for generic capability: LLM embedding, vector store, configs,
  env interpolation, logger. Do not modify `src/libs/` for ingestion needs.
- The column→type **schema lives in yaml**, not in a code file. Do not create a central
  `types.py` or an `entities.py` for the MVP.

### Stage + pipeline pattern

- Every stage subclasses `BaseStage` and implements `name` and `process(ctx) -> bool`.
- A single `ctx` dict flows through stages. A stage reads its inputs from `ctx` and
  writes its outputs back to `ctx`.
- Each stage performs its **own input IO check** at the start of `process`. If a required
  input is missing or unreadable, log and return `False` (short-circuit); do not raise for
  expected/empty conditions.
- Return `True` to continue, `False` to stop the pipeline early.
- The `Pipeline` orchestrator runs stages **in the order declared in `pipeline.yaml`** and
  skips any stage with `enabled: false`. Do not hardcode stage order in Python.

### ctx contract

| Stage | Input check | Writes |
|-------|-------------|--------|
| loader | path readable | `ctx["df"]` |
| validator | `df` present; columns match schema | `ctx["df"]`, `ctx["rejected"]` |
| normalizer | `df` present | `ctx["df"]` |
| feature_builder | embed/metadata columns present | `ctx["documents"]` |
| writer | `documents` present | vector upsert; `ctx["written"]` |

### Type-driven validate / normalize

- `schemas.<name>` in yaml maps each column to a type (`text`, `category`, `mall`,
  `time`, `floor`).
- The validator holds its own `{type: validate_fn}` map; the normalizer holds its own
  `{type: normalize_fn}` map. They are not shared across stages.
- `mall` → canonical alias map; unknown mall → keep cleaned value + log warning (do not
  drop). `time` → `HH:MM` 24h; unparseable → `null` + log (do not guess). `floor` → keep
  numeric or `G`/`M` label as-is.

### Composition + config

- `scripts/ingest.py` is the only entry; real wiring happens in `src/ingestor/main.py`.
- Build provider/stage instances through selectors; inject them into the pipeline. Do not
  instantiate vendor clients inside a stage's business logic.
- Load config via `ConfigManager` (yaml + `@env VAR|default` through
  `src/libs/configs/env_interp.py`). Never hardcode secrets, paths, or model names.
- Dependencies are declared once in `module_config.yaml` and referenced by name in
  `pipeline.yaml` (define-once / reference-by-name).

### LLM / embedding provider

- Embeddings go through the **litellm** provider (`LLMClientSelector.create("litellm", ...)`
  → `src/libs/llm/client/litellm`), which uses the OpenAI SDK pointed at a litellm proxy
  `base_url`. The writer calls `BaseLLM.embed(...)`; it must not import `openai` directly.
- The proxy URL and model come from config: `proxy_url` via `@env LITELLM_PROXY_URL|...`,
  `embedding_model` (e.g. `text-embedding-3-small`, vector size 1536). The API key lives at
  the proxy, not in ingestion code.
- Deliverable: a `docker-compose` that runs the litellm proxy + Qdrant alongside the app
  (erp-multi-agent pattern). Local vs Docker is switched by the env host values
  (`localhost` vs service name), not by code.

### Vector store mode

- The writer talks to the vector store only through `BaseVectorStore`.
- The Qdrant provider must support an in-process **`:memory:`** mode (in addition to
  `host`/`port`) so integration tests run without a container. Select the mode through
  config args, not by branching in stage logic.

### Adapt, do not copy

- Use `src.ingestor.*` / `src.libs.*` import paths.
- Do not copy OpenTelemetry tracing, spans, or per-stage logger adapters from
  `mlp-intrusion-backend`; use `src/libs/logger`.
- This is a batch run: `ctx` carries a pandas DataFrame (`ctx["df"]`), not a per-frame
  streaming payload. Do not copy the websocket loop.
- `base.py` stays pure ABC — no vendor imports.

## Behavioral Contract

| Concern | Required behavior |
|---------|-------------------|
| Input contract | CSV with the 7 known columns; a missing column makes the validator fail fast |
| Validation | `shop_name` + `mall_name` required; blank required field → reject the row |
| Idempotency | stable id from `(canonical_mall, shop_name)`; a rerun upserts to the same index |
| Duplicate handling | same id → upsert; never create duplicate vector points |
| Partial failures | one bad row must not abort the batch; collect rejects into `ctx["rejected"]` |
| Bad-record behavior | `drop_and_log`; never embed a record with a null required field |

## Example config

```yaml
pipeline:
  stages:
    - name: loader
      enabled: true
      args: { provider: csv, path: "@env SHOPS_CSV|data/shops.csv" }
    - name: validator
      enabled: true
      args: { schema_ref: shop, required: [shop_name, mall_name], bad_record: drop_and_log }
    - name: normalizer
      enabled: true
      args: { schema_ref: shop }
    - name: feature_builder
      enabled: true
      args:
        id_from: [mall_name, shop_name]
        metadata: [mall_name, shop_name, category, floor, open_time, close_time, description]
        embed_text:
          mixed_cols: [shop_name, category, mall_name, floor, description, open_time, close_time]
          separator: " | "
    - name: writer
      enabled: true
      args: { modules: [embedding, vector_store] }

modules:
  embedding:
    provider: litellm
    args:
      proxy_url: "@env LITELLM_PROXY_URL|http://localhost:4000"
      embedding_model: text-embedding-3-small
  vector_store:
    provider: qdrant
    args: { collection_name: shops, vector_size: 1536 }

schemas:
  shop:
    mall_name: mall
    shop_name: text
    category: category
    floor: floor
    description: text
    open_time: time
    close_time: time
```

## Verification Checklist

- [ ] All ingestion code is under `src/ingestor/`; `src/libs/` is unmodified.
- [ ] No central `types.py` / `entities.py`; schema is in yaml.
- [ ] Every stage subclasses `BaseStage` and returns `bool` from `process(ctx)`.
- [ ] Each stage checks its own required ctx inputs before doing work.
- [ ] Stage order comes from `pipeline.yaml`; `enabled: false` is honored.
- [ ] Providers/stages are built through selectors and injected (no vendor client built
      inside stage logic).
- [ ] Config loads via yaml + `@env`; no hardcoded secrets, paths, or model names.
- [ ] Embeddings go through the litellm provider via `BaseLLM.embed`; no direct `openai`
      import in ingestion code.
- [ ] Qdrant provider supports `:memory:` mode selected via config (for integration tests).
- [ ] `docker-compose` runs litellm proxy + Qdrant + app; local/Docker switched by env host.
- [ ] Behavioral contract rows (input/validation/idempotency/duplicate/partial-failure/
      bad-record) are each satisfied.
- [ ] Imports use `src.ingestor.*` / `src.libs.*`; no OTel or streaming code copied in.
