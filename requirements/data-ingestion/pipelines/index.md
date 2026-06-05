# Data ingestor pipeline requirements

Local Requirements Layer snapshot for the `data-ingestion` pipeline, split by stage so implementation and review can trace each stage to its business obligation.

Source of truth remains ClickUp tasks `86exuhyar` and `86exujxe1`; this directory mirrors the accepted local requirement without introducing new business scope.

## Goal

Run `shops.csv` through an ordered, config-driven data-ingestor pipeline that loads raw shop records, validates/enriches them with non-destructive reference checks, normalizes records using validator-produced corrections, builds one searchable document per source row, and writes an idempotent vector index for downstream RAG retrieval.

## Affected systems

- Input data: `data/shops.csv` or `@env SHOPS_CSV|data/shops.csv`.
- Ingestion implementation: `src/ingestor/**`.
- Ingestion config: `config/pipeline.yaml` for workflow/order and `config/module_config.yaml` for named providers, schemas, documents, and indexes.
- Shared capabilities: `src/libs/configs/**`, `src/libs/llm/**`, `src/libs/database/vector/**`, `src/libs/logger/**`.
- Optional mall reference capability: a Qdrant-backed lookup can read existing `mall_name`
  payload values from the `shops` collection when that collection is seeded before
  ingestion; the validator still needs a current-batch fallback when the collection is empty.
- Vector storage: Qdrant collection `shops` with 1536-dimensional embeddings.
- Downstream systems: retrieval, agent/API, and UI consume the resulting payloads but are not implemented by ingestion.

## Stage sequence

The pipeline must execute enabled stages in this order unless config intentionally disables a stage for a controlled test case:

| Order | Stage | Requirement file | Business responsibility |
|---:|---|---|---|
| 1 | `loader` | [`loader.md`](loader.md) | Load raw source records through the configured loader provider/path. |
| 2 | `validator` | [`validator.md`](validator.md) | Non-destructively check raw rows against schema/reference data and produce corrections/warnings. |
| 3 | `normalizer` | [`normalizer.md`](normalizer.md) | Apply validator-produced corrections and normalize values while preserving raw/trace data. |
| 4 | `feature_builder` | [`feature_builder.md`](feature_builder.md) | Build deterministic document ids, embedding text, and metadata payloads. |
| 5 | `writer` | [`writer.md`](writer.md) | Embed documents and write/upsert them into the vector store. |

The short-lived `cleaner` stage requirement is superseded. `validator` and `normalizer` are separate because normalizer depends on validator's correction map, for example `{wrong_word: correct_word}`.

## Cross-stage requirements

- Stage order and `enabled` flags come from pipeline config, not hardcoded business logic.
- Stages run sequentially for the same batch: `validator` must complete before `normalizer` starts.
- Module/provider/reference selection comes from config; stages receive configured providers instead of constructing vendor clients directly.
- Stages communicate through the shared pipeline context (`ctx`) only.
- Each stage must check its required upstream context before doing work.
- A missing pipeline-level precondition, such as missing required columns or unresolved reference provider, stops the pipeline and reports/logs the reason.
- Row-level data-quality issues must not cause validator row drops.
- Validator must preserve all rows from `ctx["df"]`; it may only add reports, warnings, issue flags, and correction maps.
- Final run output must report source, validation issue, normalized, document, and written counts.
- Retrieval, LLM answer generation, REST API, UI, and prompt behavior stay out of ingestion.

## Dataset, Research, and Knowledge gate

Requirements Layer owns the active dataset contract:

- `data/shops.csv` remains the source-backed 12-row fixture from the exercise unless
  ClickUp/source data changes.
- Tests must include the extra `Night Market` overnight row from `data-shape.md` as a
  required edge-case fixture, but that row must not be silently added to the source CSV.
- If the real dataset changes, refresh Requirements from the source/ClickUp first.

Research Layer owns evidence gaps:

- Existing Qdrant research supports numeric `Range` filters.
- If implementation depends on nested OR/`should` filters for cross-midnight queries, add
  or refresh Research Layer evidence before treating that filter shape as proven.
- Keep failed query/filter approaches as Research evidence, not as durable Knowledge.

Knowledge Layer owns validated reusable facts only after implementation:

- Do not promote the `Night Market` test fixture or `cross_midnight` semantics to
  Knowledge before code and tests prove them.
- After validation passes, promote the reusable time-payload contract:
  `open_time`/`close_time` for display, `open_minutes`/`close_minutes` for range filters,
  and `cross_midnight` for overnight hours.
- Update Knowledge `source-map.md`, `contracts.md`, and `freshness.md` when promoting the
  validated contract.

## Data-type validation and normalization requirements

The schema remains the single source of truth for field-to-logical-type mapping and simple field-level settings:

```yaml
schemas:
  shop:
    fields:
      mall_name:
        type: mall
        required: true
      shop_name: {type: text, required: true}
      category: {type: text}
      floor: {type: floor}
      description: {type: text}
      open_time: {type: time}
      close_time: {type: time}
```

Validator loops through configured schema fields and delegates each field to the validator for that field's logical type. Validators are non-destructive: they return issues/warnings/corrections but never remove rows. No per-field `reference_provider` or `correction_strategy` is required for the MVP; the logical type selects the validator behavior.

Normalizer loops through the same schema and delegates each field to the normalizer for
that field's logical type. It applies validator-produced corrections plus deterministic
normalizers, writes normalized values back to `ctx["df"]`, and preserves row count and
trace metadata. No separate validation/normalization policy YAML is required for the MVP.

| Type | Validator responsibility | Normalizer responsibility |
|---|---|---|
| `text` | report blank required values; do not drop row | strip text |
| `category` | report blanks/unknowns only if configured; do not drop row | strip source vocabulary |
| `mall` | compare raw mall values with configured/reference DB values first; if no mapping exists, use the first corrected/canonical value observed for that mall group in the current batch; produce `{wrong: canonical}` corrections | apply correction; fallback to cleaned raw value when no correction exists |
| `time` | optionally report unparseable raw values; do not drop row | parse supported formats into `HH:MM`; unparseable optional values become null + warning |
| `floor` | report unsupported labels only if configured; do not drop row | trim and preserve labels such as `1`, `2`, `3`, `G`, `M` |

## Success criteria

- [ ] The provided 12-row shop dataset can be read from CSV.
- [ ] Validator preserves all source rows and does not write row-level rejections.
- [ ] Validator produces mall correction mappings by checking reference values first, then falling back to the first corrected/canonical batch value, e.g. `icon-siam -> ICONSIAM`.
- [ ] Validator reports unknown mall values as warnings/issues without dropping rows.
- [ ] Normalizer applies validator corrections to `ICONSIAM`, `Siam Center`, and `Siam Paragon`.
- [ ] Supported time formats normalize to 24-hour `HH:MM`; unparseable optional times become null and are reported/logged.
- [ ] Each source row produces exactly one document with deterministic id, embedding text, normalized metadata, and validation traceability.
- [ ] The required overnight test fixture produces normalized display time, numeric minute
      payloads, and `cross_midnight=true` without changing the source CSV.
- [ ] Qdrant contains one point per source row after rebuild/upsert, with no duplicate points across reruns.
- [ ] Downstream retrieval can filter by canonical mall/category/floor/shop and use numeric time metadata for range queries.

## Validation plan

Implementation work against this requirement should be validated with:

```bash
python3 -m unittest discover -s tests
```

Default tests must avoid network access, containers, and API keys by using in-process or deterministic fake embedding/vector dependencies. Live proxy/Qdrant smoke tests are optional and opt-in only.

## Related requirement files

- [`../business-requirement.md`](../business-requirement.md) — top-level data-ingestion business snapshot.
- [`../data-shape.md`](../data-shape.md) — concrete `shops.csv` data contract and normalization examples.
- [`../query-space.md`](../query-space.md) — downstream retrieval/query obligations that ingestion metadata must support.
- [`../pipeline-design.md`](../pipeline-design.md) — architecture rationale and config-driven design details.
