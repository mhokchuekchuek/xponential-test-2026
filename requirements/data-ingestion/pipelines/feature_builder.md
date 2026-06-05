# Feature builder stage requirement

## Goal

Transform normalized shop rows into vector-ready documents with deterministic ids, searchable embedding text, normalized metadata, and validation/source traceability.

## Scope

- Build exactly one document per source row after normalization.
- Generate a deterministic document id from normalized/canonical `(mall_name, shop_name)` when available.
- Use a deterministic fallback id strategy when a row has missing/uncorrected identifiers so the row is still represented and no data is silently lost.
- Build `embed_text` from configured mixed columns:
  - `shop_name`
  - `category`
  - `mall_name`
  - `floor`
  - `description`
  - `open_time`
  - `close_time`
- Build metadata payload fields:
  - `mall_name`
  - `shop_name`
  - `category`
  - `floor`
  - `description`
  - `open_time`
  - `close_time`
  - `open_minutes`
  - `close_minutes`
  - `cross_midnight`
- Include validation/source traceability metadata from validator/normalizer, such as raw values, correction status, warnings, or issue flags when available.
- Automatically derive numeric `open_minutes` and `close_minutes` from normalized display times when document config enables `include_time_minutes: true`.
- Automatically derive `cross_midnight: true` when both time values are parseable and
  `close_minutes < open_minutes`; otherwise `false` for parseable same-day hours.

## Time minute metadata

`open_time` and `close_time` remain normalized `HH:MM` display values for answers and
source display. `open_minutes` and `close_minutes` are derived integer metadata for
Qdrant range filters, not source CSV fields. Example: `21:30` becomes `1290` minutes from
midnight, allowing queries such as shops open after 21:00.

For same-day hours, retrieval can answer "open at X" with:

```python
{
    "open_minutes": {"lte": query_minutes},
    "close_minutes": {"gte": query_minutes},
}
```

Tests must include the overnight fixture from `data-shape.md`:

```text
Night Market: 22:00-02:00
open_minutes: 1320
close_minutes: 120
cross_midnight: true
```

For this case, `HH:MM` display values alone are not enough for range semantics, and simple
`open_minutes <= query <= close_minutes` will fail. Retrieval/vector-client logic must use
an OR/`should` filter:

```text
normal shop:      open_minutes <= query <= close_minutes
cross-midnight:  query >= open_minutes OR query <= close_minutes
```

## Example feature builder config

`pipeline.yaml`:

```yaml
pipeline:
  stages:
    - name: feature_builder
      enabled: true
      args:
        document_ref: shop_document
```

`module_config.yaml`:

```yaml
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

    include_time_minutes: true
    include_cross_midnight: true

    embed_text:
      fields:
        - shop_name
        - category
        - mall_name
        - floor
        - description
        - open_time
        - close_time
      separator: " | "
```

Feature builder has no DB provider. It only creates `ctx["documents"]`; embedding and
Qdrant writes happen in `writer`.

## Files to update for this stage

Before implementation, keep the requirement/data-contract files aligned:

| File | Required change |
|---|---|
| `requirements/data-ingestion/data-shape.md` | Owns the source 12-row dataset contract and the required overnight test fixture. |
| `requirements/data-ingestion/query-space.md` | Owns the query obligation that time filters must handle same-day and cross-midnight hours. |
| `requirements/data-ingestion/pipelines/feature_builder.md` | Owns the feature-builder stage contract, file update list, and acceptance criteria. |

## Research and Knowledge gates

Research Layer:

- Use the existing Qdrant capability research for numeric range support.
- If implementation needs nested OR/`should` filters for "open at X" across midnight,
  create or refresh Research evidence for that exact filter shape before calling it
  implementation-ready.

Knowledge Layer:

- Do not write a Knowledge record just because this requirement adds the `Night Market`
  test fixture.
- After feature-builder/vector-client behavior is implemented and tests pass, promote the
  validated reusable time payload contract to Knowledge:
  - display fields: `open_time`, `close_time`;
  - numeric range fields: `open_minutes`, `close_minutes`;
  - overnight semantic: `cross_midnight`.
- Update Knowledge `source-map.md`, `contracts.md`, and `freshness.md` as part of that
  promotion.

Implementation should touch only feature-builder/document-shape files unless the task also
changes vector filtering behavior:

| File | Required change |
|---|---|
| `config/pipeline.yaml` | Configure `feature_builder` with `document_ref: shop_document`. |
| `config/module_config.yaml` | Define `documents.shop_document`: deterministic id fields, fallback id fields, metadata fields, `include_time_minutes`, and `embed_text.fields`. |
| `config/module_config.yaml` | Include `include_cross_midnight: true` and add `cross_midnight: bool` to payload indexes when writer config owns index definitions. |
| `src/ingestor/stages/feature_builder/main.py` | Build one document per normalized row; create deterministic id, `embed_text`, metadata, derived `open_minutes` / `close_minutes`, and `cross_midnight`. Do not call embedding or Qdrant here. |
| `src/libs/database/vector/qdrant/main.py` | Only if validating actual "open at X" filtering for overnight rows: support nested boolean filters / OR (`should`) in addition to simple range filters. |
| `tests/integration/ingestor/test_pipeline.py` | Add the `Night Market` overnight fixture; assert one document per source/test row, deterministic ids, expected metadata, derived time minutes, `cross_midnight`, and trace metadata preservation. |
| `tests/unit/libs/database/vector/*` or retrieval tests | If Qdrant filtering is in scope, assert the filter shape can match both same-day and cross-midnight hours. |

Feature builder still has no DB provider. It creates payload metadata only. Actual
OR/`should` filter execution belongs to the Qdrant client or retrieval layer.

## Inputs and preconditions

- `ctx["df"]` exists from `normalizer`.
- Normalized rows include the configured id, text, and metadata fields, or enough trace/source fields to build deterministic fallback ids.
- Validation and normalization trace metadata is available when produced upstream.

## Output and success condition

- `ctx["documents"]` contains one document per source row.
- Each document has:
  - `id` — deterministic UUID/string compatible with the vector store;
  - `embed_text` — combined natural-language/search text;
  - `metadata` — normalized payload for filtering/source display plus validation traceability.

## Failure behavior

The stage must stop the pipeline when:

- `ctx["df"]` is missing;
- configured id/text/metadata fields are absent and no deterministic fallback id can be built;
- deterministic id generation cannot be performed.

Feature builder must not silently drop rows. If a row cannot be converted into a document, the failure must be explicit because it would otherwise cause data loss.

## Non-goals

- No CSV loading.
- No schema/reference validation.
- No row-level rejection/drop policy.
- No embedding API calls.
- No vector-store writes.
- No retrieval ranking or answer generation.

## Acceptance criteria

- [ ] The 12-row dataset produces 12 documents.
- [ ] Re-running with the same normalized/canonical mall/shop values produces the same ids.
- [ ] Rows with validation warnings still produce deterministic documents with trace metadata.
- [ ] `embed_text` includes enough shop, mall, category, floor, description, and hours context for semantic retrieval.
- [ ] Metadata supports exact filters for mall, shop, category, and floor when canonical values are available.
- [ ] Metadata includes numeric time fields when display times are parseable.
- [ ] The overnight test fixture produces `open_minutes=1320`, `close_minutes=120`, and
      `cross_midnight=true`.
