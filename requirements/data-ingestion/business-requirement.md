# Data ingestion — business requirement

Backup of ClickUp tasks `86exuhyar` (master, ingestion steps) and `86exujxe1`
(rules). See `data-shape.md` for the concrete input.

## Goal

Turn `shops.csv` into a clean, queryable vector index so the RAG chatbot can retrieve
relevant shop records and answer grounded questions, while preserving source rows and data-quality traceability.

## Scope

- Read `shops.csv`.
- Validate/reference-check raw records without dropping rows:
  - required source columns must exist;
  - required fields are reported as validation issues, not row drops;
  - mall values are checked against the configured mall reference source when available;
  - validator produces correction mappings such as `{raw_value: canonical_value}` for downstream normalization.
- Normalize records:
  - apply validator-produced correction maps to mall names;
  - keep raw values and validation metadata for traceability;
  - open/close times -> one display format when parseable.
- Build one document per source row, preserving metadata for filtering/source display and validation traceability.
- Generate embeddings and store documents in a local vector DB.
- Provide a script to rebuild the index from CSV.

## Non-goals

- No PDF parsing (input is CSV, not the erp-multi-agent PDF pattern).
- No real chunking — 12 rows, one document per shop.
- No retrieval / LLM / API logic here (separate requirement areas).
- No LLM-based structured extraction (deterministic CSV/reference checking is enough).

## Constraints

- Use existing `src/libs` selectors for embeddings and vector store; keep
  business-specific cleaning out of `src/libs`.
- Config via YAML + `@env` for keys/URLs; never hardcode secrets. Keep MVP ingestion config to `pipeline.yaml` + `module_config.yaml` instead of many small config files.
- `mall_name` schema config only needs `type: mall` and `required: true` for the MVP;
  mall reference behavior is selected by the typed mall validator and optional
  `mall_reference` module, not hardcoded stage logic.
- Validator must never reject/drop rows; it only annotates, reports, and produces corrections.
- Validator loads reference data once per run, not once per row.
- Normalizer must run after validator because it depends on validator-produced corrections.
- Deterministic, testable validation and normalization functions (unit-tested per `86exuhyar` step 2).

## Success criteria

- [ ] Clean dataset produced from raw CSV.
- [ ] Unit tests cover mall-name reference checking/correction and time normalization.
- [ ] Every CSV source row remains represented after validation; no row is lost by validator.
- [ ] Every CSV source row becomes a document with metadata and validation traceability.
- [ ] Required test fixtures include an overnight opening-hours row that proves
      `open_minutes`, `close_minutes`, and `cross_midnight` behavior without mutating the
      provided source CSV.
- [ ] Index can be rebuilt and queried locally.
- [ ] Retrieval sanity: "sports shop in Icon Siam" -> Nike; "beauty shops in Siam
      Center" -> Sephora / Lush (validated downstream in retrieval).

## Behavioral rules to encode (from rules task 86exujxe1)

| Concern | Decision for this dataset |
|---------|---------------------------|
| Input contract | CSV with the 7 known fields; missing column -> fail fast at stage level. |
| Pipeline | `loader -> validator -> normalizer -> feature_builder -> writer`. |
| Validator purpose | Non-destructive reference check and correction production; never row rejection. |
| Required identifiers | `shop_name` + `mall_name` issues are reported, not dropped by validator. |
| Mall alias check | Validator checks raw mall values against reference values first; if no mapping exists, it uses the first corrected/canonical batch value and stores `{wrong: canonical}` corrections. |
| Unknown mall alias | Unknown alias is not row-fatal; keep row, record warning/check miss, and let normalizer apply fallback. |
| Normalization | Normalizer applies validator corrections and preserves raw/trace fields. |
| Idempotency | Rebuild is full-replace/upsert of the collection; rerun yields same index. |
| Duplicate handling | Stable doc id from normalized/canonical mall + shop when available; fallback id must still be deterministic. |
| Data preservation | No row-level data loss in validator; data-quality issues travel as metadata/reporting. |

## Data ingestor pipeline requirements

The data ingestor must run as an ordered, config-driven pipeline. Stage-level business
requirements now live under [`pipelines/`](pipelines/) so each stage has a focused,
reviewable requirement snapshot:

| Order | Stage | Requirement file |
|-------|-------|------------------|
| 1 | `loader` | [`pipelines/loader.md`](pipelines/loader.md) |
| 2 | `validator` | [`pipelines/validator.md`](pipelines/validator.md) |
| 3 | `normalizer` | [`pipelines/normalizer.md`](pipelines/normalizer.md) |
| 4 | `feature_builder` | [`pipelines/feature_builder.md`](pipelines/feature_builder.md) |
| 5 | `writer` | [`pipelines/writer.md`](pipelines/writer.md) |

The short-lived `cleaner` replan is superseded by this split-stage design because the
validator must produce correction/reference metadata that the normalizer applies later.

Read [`pipelines/index.md`](pipelines/index.md) for the cross-stage requirement,
affected systems, success criteria, and validation plan. This top-level file keeps the
business scope and dataset obligation; the `pipelines/` files own stage-specific inputs,
outputs, failure behavior, non-goals, and acceptance criteria.

## Source references

- ClickUp master: https://app.clickup.com/t/86exuhyar (steps 2-4).
- ClickUp rules: https://app.clickup.com/t/86exujxe1.
- PDF: `~/Downloads/retail-rag-interview-exercise (1).pdf` (section 2.1 Data Ingestion).
