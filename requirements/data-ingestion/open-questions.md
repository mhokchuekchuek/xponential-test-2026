# Open questions / decisions needed

From ClickUp `86exuhyar` "Blockers / Decisions Needed", plus ingestion specifics.

## Blockers (from master task)

1. **Embedding provider** — DECIDED: **litellm** proxy (`src/libs/llm/client/litellm`),
   `embedding_model: text-embedding-3-small`, vector size 1536. Key lives at the proxy.
2. **LLM provider** — DECIDED: **litellm** proxy (OpenAI SDK pointed at proxy `base_url`).
   Underlying model is configured at the proxy, not in ingestion code.
3. **Vector store** — DECIDED: **Qdrant** (see ADR-001 in the Knowledge Layer
   `decisions.md`). Covers semantic + exact + hybrid + time `Range` natively; reuses the
   existing `BaseVectorStore` provider and the erp docker-compose pattern. Implemented
   follow-ups: `Range`/`MatchAny`, nested `_or`/`_and` filters, `:memory:` support,
   numeric time payloads, and payload-index creation before ingest. PostgreSQL + pgvector rejected: the data is a single
   entity with no joins and the generated query space needs no SQL aggregation/relational
   features, so a relational DB adds a stack with no offsetting benefit.
4. **API response shape** — include retrieved sources alongside the answer, or
   answer only? (retrieval/API area, not ingestion)

## Resolved (this round)

- **Test strategy** — integration-first; no separate unit layer, no service mocks.
  Pipeline runs against Qdrant `:memory:` + deterministic fake embedder; mall/time
  normalization tested directly. Live proxy+container smoke is opt-in only.
- **Deployment** — `docker-compose` runs litellm proxy + Qdrant + app (erp pattern).
- **Input loading shape** — `loader` is source-agnostic at the stage boundary and uses
  configured stage args for the current `csv` provider/path
  (`@env SHOPS_CSV|data/shops.csv`). A separate `dataloader` module is unnecessary for the
  MVP unless another source provider is added later; cleaning stays downstream.
- **Cleaning stage shape** — `validator` and `normalizer` remain separate. Validator produces reference/correction metadata; normalizer applies it.
- **Mall reference source** — the typed `mall` validator checks configured reference values
  first, using Qdrant `shops.mall_name` payload values when the collection has been seeded.
  If no reference mapping exists, it uses the first corrected/canonical batch value and
  reports unknown values without dropping rows.

## Ingestion-specific decisions

These are resolved for the current data-ingestor pipeline requirement and mirrored in
`pipelines/index.md` plus the per-stage files:

5. **Canonical mall names** — `ICONSIAM`, `Siam Center`, `Siam Paragon`.
6. **Time display format** — 24-hour `HH:MM`; unparseable optional times become null and
   are logged/reported.
7. **Document text template** — configured `embed_text` combines shop, category, mall,
   floor, description, open time, and close time.
8. **Doc id strategy** — deterministic id from `(canonical mall_name, shop_name)`.

## Latest refinement

- **Validation phase shape** — `validator` and `normalizer` remain separate. Validator
  checks raw values against references and produces correction maps; normalizer applies
  those corrections.
- **No row rejection in validator** — validator must not reject/drop row-level data, to
  avoid data loss. It records issues/warnings/corrections only.

## Notes

- Ingestion has enough requirement detail to proceed through the staged pipeline files.
- Remaining open item in this document is API response shape, which belongs to retrieval/API,
  not data ingestion.
