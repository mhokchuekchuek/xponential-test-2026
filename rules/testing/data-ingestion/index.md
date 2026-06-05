# Data Ingestion Testing Rules

## Purpose

Prove that ingestion behavior satisfies the active data contract, not merely that the
pipeline runs. Dataset-specific cases come from the active requirement or contract docs;
this rule file stays generic.

## Source Basis

- Coding rules: `rules/coding/data-ingestion/index.md`.
- Architecture docs: `docs/data-ingestion/pipeline.md`.
- Data-contract guide: `docs/data-ingestion/data-contract.md`.
- Active task/requirement supplies concrete field names, aliases, and expected examples.

## Test Strategy: integration-first

The ingestion layer is tested with integration tests: the real pipeline and real stages run
end-to-end against in-process dependencies. Keep remote services out of the default test
run.

- Use in-process or lightweight fake implementations for external modules.
- Use deterministic fake embeddings for default tests.
- Run pure normalization/parsing functions directly when they are core business logic.
- Prefer real lightweight fakes over `unittest.mock` for LLM/vector dependencies.

## Test layout: `tests/unit` vs `tests/integration`

Tests are split by scope, not by source mirror:

- `tests/unit/**` — pure, single-unit tests with no cross-stage wiring (typed
  normalizer/validator modules, `src/libs` selectors). Fast and dependency-free.
- `tests/integration/**` — the real pipeline wired across stages.
  - `tests/integration/ingestor/test_pipeline.py` — hermetic end-to-end (Qdrant
    `:memory:` + fake embedder); runs in the default suite.
  - `tests/integration/ingestor/test_pipeline_live.py` — opt-in live run against real
    Qdrant + litellm, guarded by `RUN_INGESTOR_LIVE_INTEGRATION=1`.

`make test` runs everything hermetically; `make test-unit` / `make test-integration`
run one half; `make test-live` enables the opt-in live test.

## Required Tests

### Contract behavior

- Required-field blanks are reported as validation issues, not row drops.
- Missing schema columns fail fast.
- Unknown or unparseable values follow the contract's non-destructive policy.
- The validator preserves every source row; `ctx["corrections"]` is produced for the
  normalizer.
- Rows with data-quality issues are still normalized, built, and written with trace
  metadata.

### Pipeline behavior

- Every enabled stage runs in `pipeline.yaml` order.
- Disabled stages are skipped.
- A stage with missing required `ctx` input returns `False` and does not raise.
- The pipeline short-circuits when a stage returns `False`.

### Document/write behavior

- Each valid source record becomes exactly one configured document.
- Document ids are deterministic from configured natural-key fields.
- Metadata contains the configured normalized fields required by downstream retrieval.
- Re-running ingestion upserts the same logical records without duplicates.

### Optional live integration

Live tests against real external services are opt-in only. Guard them with an env flag and
exclude them from the default `python3 -m unittest discover -s tests` run (use a pytest
`skipif` on the flag so the module is collected only by pytest, not by unittest discovery).

The ingestion live integration lives in
`tests/integration/ingestor/test_pipeline_live.py`. It runs the real pipeline
against a real Qdrant server and a real litellm proxy (1536-dim embeddings) and is enabled
with `RUN_INGESTOR_LIVE_INTEGRATION=1` after `docker compose up -d qdrant litellm`. It must
verify the non-destructive contract on the live engine: every source row becomes one point,
reruns stay idempotent, and overnight/time-range filters work through the real Qdrant
`should`/OR filter shape.

## Required Verification

- Build small in-memory datasets from the active contract examples; do not rely only on a
  full source file fixture.
- Run `make test` before handoff; the default run must pass without containers, network
  access, or API keys.
- Run `python3 -m unittest discover -s tests` as a supplementary compatibility check when
  data-ingestion changes affect unittest-discoverable tests.

## Verification Checklist

- [ ] Contract-required blanks are reported as issues without dropping the row.
- [ ] Schema mismatch fails fast.
- [ ] Normalization/parsing cases from the active contract are tested directly.
- [ ] Validator preserves row count and produces `ctx["corrections"]`.
- [ ] Rows with data-quality issues are still embedded and written with trace metadata.
- [ ] Document build matches configured id/text/metadata fields.
- [ ] Idempotency: second run produces same ids and no duplicate points.
- [ ] Stage short-circuit and order/enabled behavior are covered.
- [ ] Default tests avoid remote services, containers, and API keys.
- [ ] `python3 -m unittest discover -s tests` passes.
