# Data ingestion — pipeline design

Design home for `src/ingestor`. Sourced from business requirement (ClickUp
`86exuhyar`, `86exujxe1`) and code-style reference `mlp-intrusion-backend`.
See `data-shape.md` for the concrete input and `business-requirement.md` for scope.

## Goal

Turn `shops.csv` into a clean, queryable vector index through an ordered,
config-driven pipeline so the RAG chatbot can retrieve grounded shop records.

## Code-style reference

Architecture is adapted from `~/workspace/aiops/mlp-intrusion-backend`
(commit `04ac5ad`, branch main). That repo's core selector is the same
`BaseToolSelector` pattern this repo already adopted in `src/libs/base/selector.py`.

Reused patterns:

- composition root (`main.py`) builds instances via selectors, injects them, runs.
- `Pipeline` orchestrator chains stages **in the order declared in yaml**, skipping
  `enabled: false`.
- `BaseStage` with `process(ctx) -> bool`; a `ctx` dict flows through stages; a stage
  returns `False` to short-circuit.
- define-once / reference-by-name: dependencies declared once in `module_config.yaml`,
  stages reference them by name in `pipeline.yaml`.

Adapted out (not copied):

- OpenTelemetry tracing / spans and per-stage logger adapters (we removed observability
  scope; use `src/libs/logger`).
- streaming/websocket loop → this is a **batch** run; `ctx` carries a pandas DataFrame,
  not a per-frame payload.
- `libs/` is reused only for generic capability (LLM embed, vector store, configs,
  logger). All ingestion-specific code lives in `src/ingestor`.

## Layout

```text
src/ingestor/
  main.py              # composition root: build stages via selector -> Pipeline -> run(ctx)
  config/
    manage.py          # ConfigManager (reuse src/libs/configs + env_interp)
    pipeline.yaml      # stages list + order + enabled + args (schema_ref)
    module_config.yaml # writer deps (embedding, vector_store) + schemas
  pipeline/
    main.py            # Pipeline orchestrator
  stages/
    base.py            # BaseStage(ABC): name + process(ctx) -> bool
    selector.py        # StageSelector (flat _PROVIDERS)
    loader/
    validator/
    normalizer/
    feature_builder/
    writer/
scripts/ingest.py      # thin entry -> ingestor.main
```

There is no central `types.py` and no `entities.py`: the column→type **schema lives in
yaml** (single source of truth), and each stage performs its own input IO check and owns
its own per-type behavior.

## Pipeline flow

```mermaid
flowchart TD
  cfg[config yaml + @env] --> entry[ingestor/main.py]
  entry -->|build via selectors| reg[stages + libs llm/vector]
  entry --> pipe[Pipeline orchestrator]
  pipe --> run[run ctx in yaml order]
  run --> s1[loader] --> s2[validator] --> s3[normalizer] --> s4[feature_builder] --> s5[writer]
  s5 --> db[(vector upsert)]
```

## Stage IO contract (ctx)

Each stage checks its own required inputs at the start of `process(ctx)`; if a required
input is missing it logs and returns `False` (short-circuit).

| Stage | Input check | Writes to ctx |
|-------|-------------|---------------|
| loader | configured path is readable | `ctx["df"]` (raw DataFrame) |
| validator | `df` present; columns match schema | `ctx["df"]` (clean), `ctx["rejected"]` |
| normalizer | `df` present | `ctx["df"]` (normalized) |
| feature_builder | embed/metadata columns present | `ctx["documents"]` (id + text + metadata) |
| writer | `documents` present | vector upsert; `ctx["written"]` count |

## Type registry (schema-driven)

`schemas.shop` in yaml maps each column to a type. Validator and normalizer each hold
their own `{type: fn}` map — they do not share a module.

| type | validate | normalize |
|------|----------|-----------|
| `text` | required → non-blank | strip |
| `category` | text | strip |
| `mall` | in alias map (else warn + keep) | → canonical: `ICONSIAM` / `Siam Center` / `Siam Paragon` |
| `time` | matches a known pattern | → `HH:MM` 24h; unparseable → null + log |
| `floor` | in {numeric, `G`, `M`} | keep label as-is |

Normalization tables (mall aliases, time formats) are specified in `data-shape.md`.

## Config schema

```yaml
# pipeline.yaml — Pipeline runs stages in this order, skipping enabled: false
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

# module_config.yaml — define-once, reference-by-name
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

`@env VAR|default` is resolved by `src/libs/configs/env_interp.py` before use.

## LLM / embedding + deployment

- Embeddings go through the **litellm** provider (`src/libs/llm/client/litellm`), the
  OpenAI SDK pointed at a litellm proxy `base_url`. The API key lives at the proxy.
- Deliverable `docker-compose` runs the litellm proxy + Qdrant alongside the app
  (erp-multi-agent pattern). Local vs Docker is switched by env host values, not by code.

## Testing approach

- **Integration-first, no separate unit layer, no service mocks.** The real pipeline runs
  end-to-end against Qdrant in-process `:memory:` mode and a deterministic fake embedder
  (no proxy/network/key in the default test run).
- **Exception:** mall-name and time normalization are pure functions and are tested
  directly (input → expected) because they are the graded core.
- A live smoke test (real proxy + Qdrant container) is optional and opt-in, excluded from
  the default `unittest discover` run. See `rules/testing/data-ingestion/index.md`.

## Behavioral decisions (map to rules task 86exujxe1)

| Concern | Decision |
|---------|----------|
| Input contract | CSV with the 7 known columns; missing column → validator fails fast |
| Validation | `shop_name` + `mall_name` required; blank → reject row |
| Idempotency | stable id from `(canonical_mall, shop_name)`; rerun = full upsert, same index |
| Duplicate handling | same id → upsert (no duplicate points) |
| Partial failures | one bad row does not abort the batch; collect into `ctx["rejected"]` |
| Bad-record behavior | drop + log (`bad_record: drop_and_log`); never embed null required fields |

## Out of scope (this design)

- Retrieval, LLM generation, REST API, UI (separate requirement areas).
- pandas dependency, base-class scaffolding, provider implementations, tests
  (next implementation round).
