# Data Ingestion Coding Rules

This file is a route map only. Read the focused rule files before implementing or
reviewing ingestion code.

## Repo Docs

- Detailed design: `docs/data-ingestion/pipeline.md`
- Data contract template: `docs/data-ingestion/data-contract.md`

Docs are the explanation layer. Update these docs from accepted Knowledge/ADR before
changing focused rules that depend on architecture or data-contract context.

## Scope Summary

- These are reusable coding rules for ingestion flows, not a dataset contract.
- Dataset-specific fields, aliases, ids, and expected query behavior belong in the active
  task/requirement or a project-specific contract doc.
- The code should read source records, validate them, normalize them, build configured
  documents, and write them through injected modules.

## Rule Files

Read in this order:

1. `pipeline.md` — orchestration boundary, entrypoints, pipeline I/O, and stage ordering.
2. `stages.md` — `BaseStage`, stage file shape, per-stage I/O checks, and ctx contract.
3. `config.md` — config files, yaml schema, env interpolation, and no-secrets rules.
4. `modules.md` — injectable modules, selector pattern, LLM/vector-store wiring.
5. `data-contract.md` — how code consumes a dataset-specific contract without hardcoding it.

## Top-Level Boundaries

- All ingestion-specific code lives under `src/ingestor/`.
- `src/libs/` is reusable infrastructure only: LLM embedding, vector store, configs,
  env interpolation, logger, and shared base abstractions.
- Do not place ingestion flow, dataset semantics, metadata rules, API routes, or agent
  orchestration in `src/libs/`.
- Do not create central `types.py` or `entities.py`; the column→type schema lives in yaml.
- Do not add tracing, websocket, streaming, or UI layers unless this repo's business
  requirement explicitly needs them.

## Required Structure

```text
src/ingestor/
  main.py
  config/
    manage.py
    pipeline.yaml
    module_config.yaml
  pipeline/main.py
  stages/
    base.py
    selector.py
    loader/
    validator/
    normalizer/
    feature_builder/
    writer/
scripts/ingest.py
```

## Verification Checklist

- [ ] The focused rule files were read, not only this index.
- [ ] All ingestion code is under `src/ingestor/`.
- [ ] `src/libs/` changes, if any, are generic reusable capabilities.
- [ ] No central `types.py` / `entities.py`; schema is in yaml.
- [ ] Every stage has explicit input checks and declared outputs.
- [ ] Stage order, module references, paths, hosts, and model names come from config.
- [ ] No dataset-specific values are embedded in reusable rules or framework code.
