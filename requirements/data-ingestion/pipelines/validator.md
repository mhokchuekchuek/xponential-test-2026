# Validator stage requirement

## Goal

Inspect raw shop records against schema/reference data and produce validation reports, warnings, and correction mappings without dropping any source row.

## Scope

- Verify that the input DataFrame contains the seven required fields from `data-shape.md`:
  - `mall_name`
  - `shop_name`
  - `category`
  - `floor`
  - `description`
  - `open_time`
  - `close_time`
- Loop through configured schema fields and delegate each field to the validator module for
  that field's logical type, for example `mall`, `text`, `time`, or `floor`.
- For `type: mall`, check the configured mall reference source first. For the MVP this may
  be a Qdrant-backed lookup against existing `mall_name` payload values in the `shops`
  collection, seeded before ingestion when available.
- If no existing reference mapping is found, use the first corrected/canonical version
  observed for that mall group as the canonical value for the current run.
- Produce correction mappings such as `{wrong_mall_value: canonical_mall_value}` for
  `normalizer`.
- Report required-field blanks, unknown mall values, and parse/check issues as metadata/warnings.
- Preserve all rows in `ctx["df"]` exactly for downstream normalization.

## Inputs and preconditions

- `ctx["df"]` exists from `loader`.
- Pipeline/config provides the active schema reference, currently `schemas.shop`.
- Schema field config declares only the logical `type` and simple field settings such as
  `required`; field-level `reference_provider` or `correction_strategy` config is not
  required for the MVP.
- A mall reference module can be resolved when configured. The MVP may use the Qdrant
  provider against the same `shops` collection used by the writer; an empty reference
  collection is not row-fatal because the mall validator has the first-corrected-version
  fallback for the current batch.

## Validator layer flow

The validator stage is the orchestration layer. It loops over configured schema fields and
delegates field-specific behavior to validator modules:

```text
ctx["df"] + schema_ref
  -> load schema.fields
  -> fail fast if any schema field is missing from df columns
  -> for each schema field:
       field.type -> ValidatorSelector -> typed validator module
       typed validator returns issues/warnings/corrections
  -> merge typed results into validation_report, validation_warnings, corrections
  -> keep ctx["df"] unchanged
```

The intended validator module layout is:

```text
src/ingestor/modules/validators/
  base.py
  selector.py
  text/main.py
  mall/main.py
  time/main.py
  floor/main.py
```

For `type: mall`, the flow is:

```text
raw mall values from ctx["df"]["mall_name"]
  -> read configured mall_reference once, if available
  -> build comparison keys from raw and reference values, e.g. lowercase and remove spaces/punctuation
  -> compare raw values with existing reference values from Qdrant payloads by comparison key
  -> if a reference value matches, use that existing payload value as canonical
  -> if no reference mapping exists, use the first corrected/canonical batch value
  -> for each wrong/variant value, emit {"wrong version": "correct version"}
  -> return corrections["mall_name"] for normalizer
```

The Qdrant reference lookup uses the configured collection directly. It does not need
extra field-level config such as `lookup_field`, `canonical_field`,
`reference_provider`, or `correction_strategy` for the MVP.

Example when Qdrant already has canonical `mall_name` payload values:

```text
reference values: ["ICONSIAM", "Siam Center", "Siam Paragon"]
raw values:       ["Icon Siam", "icon-siam", "ICONSIAM", "Siam-Center"]

corrections["mall_name"] = {
  "Icon Siam": "ICONSIAM",
  "icon-siam": "ICONSIAM",
  "Siam-Center": "Siam Center"
}
```

## Example validator config

`pipeline.yaml`:

```yaml
pipeline:
  stages:
    - name: validator
      enabled: true
      args:
        schema_ref: shop
        modules: [mall_reference]
```

`module_config.yaml`:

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
```

If Docker/local init creates and seeds the `shops` collection before ingestion, the
mall reference module can use those existing `mall_name` payload values. If the collection
is empty, the mall validator must still preserve rows and use the batch fallback.

## Output and success condition

- `ctx["df"]` still contains all source rows from loader; validator does not remove rows.
- `ctx["validation_report"]` contains row/field-level check results.
- `ctx["validation_warnings"]`, if present, contains non-fatal warnings such as unknown mall values.
- `ctx["corrections"]` contains reference- or batch-derived mappings for downstream normalizer, for example:

```python
{
    "mall_name": {
        "Icon Siam": "ICONSIAM",
        "icon-siam": "ICONSIAM",
        "Siam-Center": "Siam Center",
    }
}
```

Missing required schema columns fail the stage; row-level issues do not drop data.

## Failure behavior

The stage must stop the pipeline only for pipeline-level failures:

- `ctx["df"]` is missing;
- one or more required schema columns are missing;
- the configured schema reference cannot be resolved;
- a configured required reference provider cannot be resolved or loaded.

The stage must not reject, drop, or filter individual rows. Row-level problems are reported and passed downstream.

## Non-goals

- No source loading.
- No mutation/canonicalization of source values in `ctx["df"]`.
- No row-level rejection/drop behavior.
- No deterministic document id generation.
- No embedding-text construction.
- No embedding or vector-store writes.

## Acceptance criteria

- [ ] A missing required column fails the stage.
- [ ] Validator preserves the same row count it received from loader.
- [ ] Blank `shop_name` and blank `mall_name` are reported as issues, not dropped.
- [ ] Mall variants produce correction mappings for normalizer by checking the reference
      source first, then falling back to the first corrected/canonical value observed in
      the current batch.
- [ ] Unknown mall values are reported as warnings/issues without row loss when no
      reference or confident batch canonicalization exists.
- [ ] Configured reference data is loaded once per run, not once per row.
- [ ] `ctx["corrections"]` is available for `normalizer`.
