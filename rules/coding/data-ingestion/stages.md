# Data Ingestion Stage Rules

## What Stage Means

A stage is one ingestion step with a clear input, output, and failure boundary. Each stage
reads from `ctx`, validates its own inputs, writes its declared outputs, and returns `True`
to continue or `False` to short-circuit.

## Required Files

```text
src/ingestor/stages/base.py
src/ingestor/stages/selector.py
src/ingestor/stages/<stage>/__init__.py
src/ingestor/stages/<stage>/main.py
```

Each `main.py` must expose exactly one stage class named `<StageName>Stage`, for example
`LoaderStage` or `FeatureBuilderStage`.

## BaseStage Contract

- Subclass `BaseStage`.
- Implement `name` as the config-facing stage name.
- Implement `process(ctx: dict) -> bool`.
- Accept `modules=None`, `args=None`, and logger/config values through the constructor.
- Keep `base.py` a pure ABC; no source-parser, vector-store, LLM, or vendor imports.

## Required Stage I/O

Every stage `process()` must start with an input check and end with explicit writes.

| Stage | Input check | Writes |
|-------|-------------|--------|
| loader | configured CSV path exists and is readable | `ctx["df"]` |
| validator | `ctx["df"]` exists; columns match schema | `ctx["df"]` (unchanged), `ctx["validation_report"]`, `ctx["validation_warnings"]`, `ctx["corrections"]` |
| normalizer | `ctx["df"]` and `ctx["corrections"]` exist | `ctx["df"]` (same row count), `ctx["normalization_report"]`, `ctx["normalization_warnings"]`, `ctx["raw_df"]` |
| feature_builder | `ctx["df"]` exists; embed/metadata columns exist | `ctx["documents"]` |
| writer | `ctx["documents"]` exists; required modules exist | vector upsert, `ctx["written"]` |

## Input Check Rules

- Missing required input logs an error and returns `False`.
- Unreadable configured file logs an error and returns `False`.
- Row-level data-quality problems do not raise and do not drop rows; they are
  recorded as issues/warnings/corrections and passed downstream.
- Unexpected programmer errors may raise, but the pipeline must catch and log them.

## Stage-Specific Rules

- `loader`: only reads source data and writes a DataFrame; no validation beyond readable
  input and parse failure handling.
- `validator`: fails fast on missing required columns; checks fields via typed validator
  modules and writes `ctx["validation_report"]`, `ctx["validation_warnings"]`, and
  `ctx["corrections"]`. It is non-destructive and must not drop rows.
- `normalizer`: applies `ctx["corrections"]` and typed normalization to `ctx["df"]`,
  preserving row count and a `ctx["raw_df"]` trace copy; it does not build documents.
- `feature_builder`: builds deterministic document ids, `embed_text`, and metadata; it
  does not call embedding or vector-store services.
- `writer`: embeds documents and upserts vectors through injected modules only.

## Must Not

- Do not share validator and normalizer type maps through a global registry.
- Do not instantiate vendor clients inside stage business logic.
- Do not let one bad row abort the whole batch.
- Do not drop, reject, or filter rows inside the validator; data-quality issues travel as
  reports/warnings/corrections, never as row loss.
- Do not write undeclared ctx keys unless they are diagnostic keys such as `errors`.
