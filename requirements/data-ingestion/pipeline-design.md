# Data ingestion — pipeline design

Design home for `src/ingestor`. Sourced from business requirement (ClickUp
`86exuhyar`, `86exujxe1`) and code-style reference `mlp-intrusion-backend`.
See `data-shape.md` for the concrete input, `business-requirement.md` for scope,
and `pipelines/index.md` for stage-level business requirements.

## Goal

Turn `shops.csv` into a clean, queryable vector index through an ordered,
config-driven pipeline so the RAG chatbot can retrieve grounded shop records without losing source rows during validation.

## Architecture Summary

The ingestion layer follows Clean Architecture:

| Layer | Repo area | Responsibility |
|---|---|---|
| Outer orchestration shell | `scripts/ingest.py`, `src/ingestor/main.py`, `src/ingestor/pipeline/` | load config, build modules/stages, sequence stages |
| Stage orchestration | `src/ingestor/stages/*` | validate one step's inputs, loop configured fields where needed, transform `ctx`, return continue/stop |
| Ingestion-specific modules | `src/ingestor/modules/**` | typed validators, typed normalizers, and other domain-specific ingestion logic selected from schema logical types |
| Reusable adapters | `src/libs/**` | provide config, logging, dataloading, LLM, and vector-store capabilities behind interfaces |

Runtime flow:

```text
loader -> validator -> normalizer -> feature_builder -> writer
```

`validator` and `normalizer` must not run in parallel for the same batch. The normalizer depends on correction maps produced by validator.

## Stage IO contract (ctx)

| Stage | Input check | Writes to ctx |
|-------|-------------|---------------|
| loader | loader stage provider/path are configured; selected provider can read its source | `ctx["df"]` raw DataFrame |
| validator | `df` present; columns match schema; reference provider resolved | preserves `ctx["df"]`; writes `ctx["validation_report"]`, `ctx["validation_warnings"]`, `ctx["corrections"]` |
| normalizer | `df` and `corrections` present | `ctx["df"]` normalized DataFrame with same row count; `ctx["normalization_report"]`, `ctx["normalization_warnings"]`, and raw/trace metadata preserved |
| feature_builder | configured id/text/metadata columns present | `ctx["documents"]` id + text + metadata + validation trace |
| writer | `documents` present | vector upsert; `ctx["written"]` count |

## Reference/correction contract

Validator checks raw values against configured/reference values when available. For mall
values, the MVP can use a Qdrant-backed reference lookup against existing `mall_name`
payload values in the same `shops` collection used by writer. Docker/local init may
create and seed that collection before ingestion, but the validator must still support an
empty-reference fallback.

If no existing mapping is found for a mall group, the mall validator uses the first
corrected/canonical version observed in the current batch as the canonical value for that
run. Wrong or variant raw values are emitted as correction mappings for the normalizer.
Reference data must be loaded once per run, not once per row.

Example correction output:

```python
ctx["corrections"] = {
    "mall_name": {
        "Icon Siam": "ICONSIAM",
        "icon-siam": "ICONSIAM",
        "Siam-Center": "Siam Center",
    }
}
```

Validator never removes a row. Unknown mall values and blank values are validation
issues/warnings, not row drops.

## Type registry (schema-driven)

`schemas.shop` in yaml maps each column to a logical type. The validator stage loops over
`schemas.<name>.fields`, selects a typed validator module from that field's `type`, and
merges each validator result into `ctx["validation_report"]`,
`ctx["validation_warnings"]`, and `ctx["corrections"]`. Validator modules live under
`src/ingestor/modules/validators/**`, not `src/libs`, because they are
ingestion/domain-specific.

Validator and normalizer each own their own `{type: behavior}` map. Normalizer modules
live under `src/ingestor/modules/normalizers/**`; the normalizer stage loops through the
same schema fields and applies deterministic type-specific normalization without
dropping rows.

| type | validate/reference-check | normalize |
|------|--------------------------|-----------|
| `text` | report blank required values; do not drop row | strip |
| `category` | report only if configured | strip |
| `mall` | check reference DB/Qdrant values first; if none, use the first corrected/canonical batch value; produce correction map | apply correction; fallback to cleaned raw value |
| `time` | optionally report unparseable raw values | parse to `HH:MM`; unparseable optional value -> null + warning |
| `floor` | report unsupported labels only if configured | keep label as-is |

## Config schema

Keep ingestion config small for the MVP. Use only two primary YAML files:

```text
config/pipeline.yaml       # readable workflow/order + named refs
config/module_config.yaml  # providers + schema + document/vector output shape
```

Do not create separate validation/normalization/reference policy files for the MVP.
Validator and normalizer behavior is automatic from schema logical types; field-level
`reference_provider` and `correction_strategy` settings are not required.

### `pipeline.yaml`

```yaml
pipeline:
  stages:
    - name: loader
      enabled: true
      args:
        provider: csv
        path: "@env SHOPS_CSV|data/shops.csv"

    - name: validator
      enabled: true
      args:
        schema_ref: shop
        modules: [mall_reference]

    - name: normalizer
      enabled: true
      args:
        schema_ref: shop

    - name: feature_builder
      enabled: true
      args:
        document_ref: shop_document

    - name: writer
      enabled: true
      args:
        modules: [embedding, vector_store]
        payload_index_ref: shop_payload_indexes
```

### `module_config.yaml`

```yaml
modules:
  mall_reference:
    provider: qdrant
    args:
      host: "@env QDRANT_HOST|localhost"
      port: "@env QDRANT_PORT|6333"
      collection_name: "@env QDRANT_COLLECTION|shops"
      vector_size: 1536
      distance: Cosine
      create_collection: false
      location: "@env QDRANT_LOCATION|"

  embedding:
    provider: litellm
    args:
      proxy_url: "@env LITELLM_PROXY_URL|http://localhost:4000"
      api_key: "@env LITELLM_API_KEY|dummy"
      embedding_model: "@env EMBEDDING_MODEL|text-embedding-3-small"

  vector_store:
    provider: qdrant
    args:
      host: "@env QDRANT_HOST|localhost"
      port: "@env QDRANT_PORT|6333"
      collection_name: "@env QDRANT_COLLECTION|shops"
      vector_size: 1536
      distance: Cosine
      create_collection: true
      location: "@env QDRANT_LOCATION|"

schemas:
  shop:
    fields:
      mall_name:
        type: mall
        required: true

      shop_name:
        type: text
        required: true

      category:
        type: text

      floor:
        type: floor

      description:
        type: text

      open_time:
        type: time

      close_time:
        type: time

documents:
  shop_document:
    id_from: [mall_name, shop_name]
    fallback_id_from: [_source_row_number]

    metadata:
      - mall_name
      - shop_name
      - category
      - floor
      - description
      - open_time
      - close_time
      - validation_status
      - validation_warnings

    # Feature builder automatically adds open_minutes/close_minutes from normalized
    # open_time/close_time so Qdrant can do numeric range filters.
    include_time_minutes: true
    include_cross_midnight: true

    embed_text:
      fields: [shop_name, category, mall_name, floor, description, open_time, close_time]
      separator: " | "

payload_indexes:
  shop_payload_indexes:
    mall_name: keyword
    shop_name: keyword
    category: keyword
    floor: keyword
    open_minutes: integer
    close_minutes: integer
    cross_midnight: bool
```

### Automatic behavior from schema types

- `type: mall` — validator checks existing reference values first, falls back to the first corrected/canonical batch value when no reference mapping exists, writes correction mappings, and normalizer applies them.
- `type: text` — validator reports required blanks if `required: true`; normalizer trims.
- `type: floor` — normalizer trims and preserves labels such as `G` / `M`.
- `type: time` — normalizer parses to `HH:MM`; feature builder can derive `<prefix>_minutes` for range filters when `include_time_minutes: true`, and `cross_midnight` when `include_cross_midnight: true`.

### Normalizer flow

```text
ctx["df"] + ctx["corrections"] + schema_ref
  -> keep raw/pre-normalized values for traceability
  -> for each schema field:
       field.type -> NormalizerSelector -> typed normalizer module
       module normalizes values and returns warnings/trace metadata
  -> update ctx["df"] with normalized values
  -> write ctx["normalization_report"] and ctx["normalization_warnings"]
  -> preserve row count
```

For `mall`, normalizer applies `ctx["corrections"]["mall_name"]` exactly as produced by
validator. If a raw mall value has no correction, it keeps a cleaned raw fallback and
preserves the warning/trace. For `time`, normalizer parses only known formats from
`data-shape.md`; unparseable optional values become null.

`open_minutes` / `close_minutes` are not input fields and not a separate stage. They are derived metadata for queries like “shops open after 21:00”. Example: `21:30 -> 1290`.

Tests must include an overnight fixture such as `Night Market` (`22:00-02:00`) even though
the provided 12-row CSV has no overnight hours. Feature builder should derive
`open_minutes=1320`, `close_minutes=120`, and `cross_midnight=true`; Qdrant client or
retrieval-layer tests should cover the required OR/`should` filter shape for "open at X"
queries across midnight.

## Behavioral decisions

| Concern | Decision |
|---------|----------|
| Stage order | `loader -> validator -> normalizer -> feature_builder -> writer` |
| Validator row policy | non-destructive; no row-level reject/drop |
| Corrections | validator produces `{raw: canonical}` maps for normalizer |
| Unknown mall values | warning/report only; normalizer applies fallback |
| Idempotency | stable deterministic ids; fallback id strategy must also be deterministic |
| Data preservation | validation issues travel as metadata/reporting rather than causing data loss |

## Out of scope

- Retrieval, LLM generation, REST API, UI.
- Live database reference provider unless specifically selected in implementation.
- Row-level data deletion inside validator.
