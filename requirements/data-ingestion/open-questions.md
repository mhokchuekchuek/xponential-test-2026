# Open questions / decisions needed

From ClickUp `86exuhyar` "Blockers / Decisions Needed", plus ingestion specifics.

## Blockers (from master task)

1. **Embedding provider** — DECIDED: **litellm** proxy (`src/libs/llm/client/litellm`),
   `embedding_model: text-embedding-3-small`, vector size 1536. Key lives at the proxy.
2. **LLM provider** — DECIDED: **litellm** proxy (OpenAI SDK pointed at proxy `base_url`).
   Underlying model is configured at the proxy, not in ingestion code.
3. **Vector store** — DECIDED: **Qdrant** (see ADR-001 in the Knowledge Layer
   `decisions.md`). Covers semantic + exact + hybrid + time `Range` natively; reuses the
   existing `BaseVectorStore` provider and the erp docker-compose pattern. Follow-ups:
   add `Range`/`MatchAny` + `:memory:` to the client wrapper; store numeric time; create
   payload indexes before ingest. PostgreSQL + pgvector rejected: the data is a single
   entity with no joins and the generated query space needs no SQL aggregation/relational
   features, so a relational DB adds a stack with no offsetting benefit.
4. **API response shape** — include retrieved sources alongside the answer, or
   answer only? (retrieval/API area, not ingestion)

## Resolved (this round)

- **Test strategy** — integration-first; no separate unit layer, no service mocks.
  Pipeline runs against Qdrant `:memory:` + deterministic fake embedder; mall/time
  normalization tested directly. Live proxy+container smoke is opt-in only.
- **Deployment** — `docker-compose` runs litellm proxy + Qdrant + app (erp pattern).

## Ingestion-specific decisions

5. **Canonical mall names** — confirm final canonical labels (proposed in
   `data-shape.md`: `ICONSIAM`, `Siam Center`, `Siam Paragon`).
6. **Time display format** — confirm 24h `HH:MM` (proposed) vs 12h `h:MM AM/PM`.
7. **Document text template** — exact sentence layout for the embedded string.
8. **Doc id strategy** — confirm `(canonical_mall, shop_name)` as the stable key.

## Notes

- Remaining before implementing `src/ingestor`: confirm 3 (prod vector store), 5
  (canonical mall labels), 6 (time format), 7 (document text template), 8 (doc id key).
