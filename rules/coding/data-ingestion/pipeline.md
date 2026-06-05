# Data Ingestion Pipeline Rules

## What Pipeline Means

The pipeline is the outer orchestration shell for ingestion. It wires configured stages,
runs them in order, passes one shared `ctx` dict, and stops when a stage returns `False`.
It must not contain CSV parsing, validation, normalization, embedding, or vector-store
business logic.

Detailed repo design: `docs/data-ingestion/pipeline.md`.

## Required Files

```text
src/ingestor/main.py          # composition root
src/ingestor/pipeline/main.py # Pipeline class
scripts/ingest.py            # thin CLI entrypoint
```

## Pipeline I/O

Input:

- resolved config from `config/manage.py`
- stage instances built from `pipeline.yaml`
- initial `ctx` dict, defaulting to an empty dict

Output:

- `bool` success/continue result from `Pipeline.run(ctx)`
- mutated `ctx` containing stage outputs such as `df`, `corrections`,
  `validation_report`, `documents`, `written`

## Rules

- `scripts/ingest.py` only calls the ingestion composition root; no business logic there.
- `src/ingestor/main.py` owns composition: load config, build modules, build stages, create
  the pipeline, and execute it.
- `Pipeline` runs stages in the order declared in `config/pipeline.yaml`.
- `enabled: false` stages are skipped without importing or instantiating that stage.
- Pipeline stop condition is only `stage.process(ctx) is False` or an unexpected exception.
- Expected empty/bad input conditions belong inside stages and should return `False`, not
  raise through the pipeline.
- The pipeline logs stage start, skip, stop, and exception events with `src/libs/logger`.
- The pipeline does not branch on vendor details, deployment mode, or test mode; those are
  module/config concerns.

## Must Not

- Do not hardcode stage order in Python.
- Do not instantiate vendor clients inside `Pipeline`.
- Do not make `Pipeline` depend on source parsing, vector-store clients, LLM clients, or
  dataframe libraries.
- Do not silently continue after a stage returns `False`.
