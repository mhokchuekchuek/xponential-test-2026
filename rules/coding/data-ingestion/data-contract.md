# Data Ingestion Data Contract Rules

## What Data Contract Means

The data contract is the project-specific description of source fields, required values,
normalization, document ids, document text, metadata payload, and idempotency. Reusable
ingestion code must consume that contract from config/docs; it must not hardcode one
dataset's field names or values into framework code.

## Required Inputs

```text
docs/data-ingestion/data-contract.md
config/module_config.yaml
```

Use the repo doc for how to document an active data contract. The actual field list comes
from the active task/config, not from reusable rules.

## Data Contract I/O

Input:

- source records from the configured loader
- `schemas.<name>` column→type mapping from yaml
- feature-builder config for id fields, metadata fields, and embed text fields

Output:

- normalized `ctx["df"]` with the same row count as the source
- validation reports/warnings and `ctx["corrections"]` (no row drops)
- one document per source record in `ctx["documents"]`
- payload metadata required by downstream filters and answer grounding

## Validation Rules

- A missing schema column makes the validator fail fast.
- Required non-blank fields are declared in config, not hardcoded.
- Blank required fields are reported as validation issues; the row is preserved.
- The validator is non-destructive: no row is dropped, rejected, or filtered.
- Data-quality issues travel as `validation_report`/`validation_warnings` metadata and are
  still embedded/written so source rows are never lost.

## Normalization Rules

- `schemas.<name>` maps each configured column to a logical type.
- Validator owns its own `{type: validate_fn}` map.
- Normalizer owns its own `{type: normalize_fn}` map.
- Type names and aliases come from the active data contract/config.
- Unknown or unparseable values follow the contract's configured non-destructive policy
  (`keep`, `warn`, or `null`); the validator does not reject rows.
- Do not guess missing or unparseable business values.

## Document Rules

Each source row becomes one document (no row is dropped before this stage):

```python
{
    "id": "<uuid-string>",
    "embed_text": "<pipe-joined text>",
    "metadata": {...},
}
```

- `id` is deterministic from configured natural-key fields.
- `embed_text` uses configured `mixed_cols` and separator.
- Metadata includes configured normalized fields needed for filtering/source display.
- Derived metadata fields, if any, are declared by config or the active data contract.
- Omit derived metadata when source values are null unless the contract says otherwise.

## Idempotency Rules

- Stable ids make repeated runs upsert the same vector points.
- Duplicate natural keys resolve to the same id.
- A deterministic row-number fallback is allowed only when the configured natural key is
  unavailable; do not use row number as the primary id strategy.
- Never create duplicate vector points for the same logical record.

## Must Not

- Do not drop, reject, or filter rows in the validator; every source row must reach the
  document/write stages with its data-quality metadata.
- Do not store unnormalized values in filterable payload fields when the contract requires
  canonical values.
- Do not use row number as the primary vector id or use random UUIDs.
- Do not place schema or document entity definitions in a central code file.
