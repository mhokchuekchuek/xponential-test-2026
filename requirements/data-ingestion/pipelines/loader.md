# Loader stage requirement

## Goal

Load raw shop records from the configured source and make them available to downstream validation without applying business cleaning.

## Scope

- Resolve the configured loader stage provider.
- Use the stage provider declared in config; for the current dataset the required provider is `csv`.
- Read from `@env SHOPS_CSV|data/shops.csv` unless config overrides the path.
- Write raw records into the pipeline context for the `validator` stage.

## Inputs and preconditions

- Pipeline config enables `loader`.
- Loader stage args declare the selected provider and source path.
- The selected loader provider exists and returns a DataFrame.
- The configured source path is readable.

## Output and success condition

- `ctx["df"]` contains the raw DataFrame returned by the loader.
- Raw values are preserved for downstream schema validation and normalization.

## Failure behavior

The stage must fail the pipeline when:

- the selected provider is unsupported;
- the configured source cannot be read;
- the provider does not return a tabular DataFrame-like object.

The failure should be logged/reported with enough context to identify the missing provider/path.

## Non-goals

- No schema validation.
- No required-field rejection.
- No mall/time normalization.
- No document construction.
- No embedding or vector-store writes.

## Acceptance criteria

- [ ] A valid `shops.csv` source produces `ctx["df"]` for `validator`.
- [ ] Missing/unreadable source fails the stage instead of producing an empty success.
- [ ] Loader can be extended with another source provider without changing downstream stages.
