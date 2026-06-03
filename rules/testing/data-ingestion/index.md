# Data Ingestion Testing Rules

## Purpose

Prove that the ingestion pipeline satisfies the business requirement: raw `shops.csv`
is validated, cleaned/normalized, turned into one document per shop, and stored idempotently.
Tests must verify behavior (cleaning correctness, contracts), not only that code runs.

## Source Basis

- Coding rules: `rules/coding/data-ingestion/index.md`.
- Data shape + normalization tables: `requirements/data-ingestion/data-shape.md`.
- Behavioral contract: `requirements/data-ingestion/business-requirement.md`.
- Existing in-repo precedent: `tests/libs/database/sql` runs a real SQLite client
  in-process (integration style, no mocks).

## Test Strategy: integration-first

The ingestion layer is tested with **integration tests** — the real pipeline and real
stages run end-to-end against in-process dependencies. There is **no separate unit-test
layer and no service mocking**.

- **Vector store**: use Qdrant in-memory mode (`:memory:`) so writer/idempotency run in
  the test process without a container or network.
- **Embedding**: use a deterministic fake/stub embedder (e.g. hash text → fixed-length
  float vector). Tests must not call the litellm proxy or any paid/remote embedding API.
- **Exception — normalization is tested directly**: mall-name and time normalization are
  the graded core. Call the normalizer's functions directly with input → expected output,
  in addition to exercising them through the pipeline. Do not route these assertions
  through a mock; they are pure functions.

Do not introduce `unittest.mock` for the LLM client or vector store. If a dependency
cannot run in-process, prefer a real lightweight fake over a mock.

## Required Tests

### Normalization (direct, highest priority — graded by the exercise)

- **Mall name** — every raw variant maps to the correct canonical:
  `Icon Siam` / `icon-siam` / `ICONSIAM` → `ICONSIAM`;
  `Siam Center` / `Siam-Center` → `Siam Center`;
  `Siam Paragon` / `SiamParagon` → `Siam Paragon`.
  An unknown mall is kept (cleaned) and logged, not dropped.
- **Time** — every raw format maps to `HH:MM` 24h:
  `10:00 AM`/`10am`/`10.00` → `10:00`; `9.30` → `09:30`; `0900` → `09:00`;
  `10:00 PM`/`10pm` → `22:00`; `2200`/`22.00` → `22:00`; `21.30` → `21:30`;
  `8:00 PM` → `20:00`. An unparseable value → `null` + log.
- **Floor** — numeric and `G`/`M` are preserved as-is (no coercion).

### Pipeline integration (run the real pipeline)

- **Validation** — a row missing `shop_name` or `mall_name` (or blank) ends up in
  `ctx["rejected"]`, not in the vector store.
- **Input contract** — a CSV missing a schema column makes the validator fail fast.
- **Partial failure** — a batch with one bad row still processes the good rows; the bad
  row appears in `ctx["rejected"]`.
- **Bad-record behavior** — a record with a null required field is never embedded /
  written.
- **Document build** — every valid row becomes exactly one document with the configured
  metadata keys and a combined `embed_text`.
- **Idempotency / duplicate** — running the pipeline twice against the same `:memory:`
  store yields the same stable ids from `(canonical_mall, shop_name)` and no duplicate
  points (upsert). Assert by counting points and comparing ids before/after the second run.
- **Stage IO check** — a stage given a `ctx` missing its required input returns `False`
  (short-circuit) and does not raise.
- **Order + enabled** — the `Pipeline` runs stages in `pipeline.yaml` order and skips
  `enabled: false`.

### Live (smoke only, optional, not in the default run)

- A separate, opt-in smoke test may run the real litellm proxy + Qdrant container to
  confirm wiring. It must be skippable (e.g. guarded by an env flag) and must not be part
  of `python3 -m unittest discover -s tests`.

## Required Verification

- Build small in-memory DataFrames from the real raw variants (see `data-shape.md`), not
  the full CSV file, so cases are explicit.
- Run `python3 -m unittest discover -s tests` before handoff; the default run must pass
  without any container, network, or API key.

## Verification Checklist

- [ ] Mall-name normalization tested directly, covering all raw variants + unknown-mall.
- [ ] Time normalization tested directly, covering all raw formats + unparseable case.
- [ ] Floor values asserted unchanged.
- [ ] Validation: missing/blank `shop_name`/`mall_name` → `ctx["rejected"]` (via pipeline).
- [ ] Input-contract: missing schema column → validator fails fast.
- [ ] Partial-failure: good rows processed, bad row in `ctx["rejected"]`.
- [ ] Bad-record: null required field never embedded/written.
- [ ] Document build: one document per valid row with configured metadata + `embed_text`.
- [ ] Idempotency: second run → same ids, no duplicate points (Qdrant `:memory:`).
- [ ] Stage short-circuit: missing ctx input → `process` returns `False`.
- [ ] Order/enabled: yaml order honored, disabled stage skipped.
- [ ] No `unittest.mock` for LLM/vector; deterministic fake embedder + `:memory:` store.
- [ ] `python3 -m unittest discover -s tests` passes with no container/network/API key.
