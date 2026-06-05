# Writer stage requirement

## Goal

Embed documents and write them to the configured vector store so downstream retrieval can search/filter shop records while preserving validation/source traceability.

## Scope

- Resolve configured `embedding` and `vector_store` modules.
- Use the litellm embedding provider through the repo's LLM abstraction.
- Use Qdrant as the vector-store provider for the `shops` collection.
- Write every document produced by `feature_builder`.
- Upsert deterministic ids so rebuilds are idempotent and do not create duplicate points.
- Store normalized metadata and validation/source traceability as vector payload.

## Inputs and preconditions

- `ctx["documents"]` exists from `feature_builder`.
- Module config declares `modules.embedding` and `modules.vector_store`.
- Embedding config resolves model/provider settings without hardcoded secrets.
- Vector-store config resolves collection name, host/path, and vector size.

## Output and success condition

- The vector store contains one point per document produced by `feature_builder`.
- `ctx["written"]` records the number of successfully written documents.
- Written payloads include normalized metadata needed by `query-space.md`:
  - exact filters: `mall_name`, `shop_name`, `category`, `floor` when available;
  - time range support: `open_minutes`, `close_minutes`, and `cross_midnight` when parseable;
  - source display: `description`, `open_time`, `close_time`;
  - validation/source traceability for warnings, fallback canonicalization, or unresolved references.

## Failure behavior

The stage must stop the pipeline when:

- `ctx["documents"]` is missing;
- embedding or vector-store modules are missing or unsupported;
- embedding generation fails for the batch;
- vector upsert fails.

Writer must not silently drop documents. If a document cannot be written, the failure must be explicit and counted/reported.

## Non-goals

- No row validation or normalization.
- No document id/text construction beyond consuming `ctx["documents"]`.
- No retrieval search, answer generation, REST API, or UI behavior.
- No direct secret management; secrets/config values must come from environment/config mechanisms.

## Acceptance criteria

- [ ] Writer embeds and upserts every document from `ctx["documents"]`.
- [ ] Writer reports the written count.
- [ ] A rerun with the same documents does not duplicate vector points.
- [ ] Vector payloads include normalized filter metadata, numeric time fields, and validation/source traceability.
- [ ] Default tests can run with deterministic/in-process dependencies instead of live network services.
