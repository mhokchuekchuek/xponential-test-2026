# Requirements

Local backup of business requirements sourced from ClickUp, so implementation does
not need to hit the ClickUp MCP frequently. ClickUp remains the source of truth;
update these files when the corresponding tasks change.

## Master requirement

**Retail RAG chatbot** — build a working Retrieval-Augmented Generation chatbot for a
Mall App that answers user questions about mall shops and tenants using **only the
provided `shops.csv` data**.

- ClickUp task: https://app.clickup.com/t/86exuhyar
- Source PDF: `~/Downloads/retail-rag-interview-exercise (1).pdf`
- Source CSV: `~/Downloads/shops (1).csv`
- Origin: Xponential take-home interview exercise (IP of Xponential Co., Ltd. — do not
  reuse outside the interview process).

### Expected outcome

A prototype AI service that can ingest shop data, retrieve relevant shop records, and
generate grounded conversational answers through a REST API. Simple UI demo is a bonus.

### Business use cases

1. Find shops by category (sports, fashion, cafe, beauty).
2. Find shops by mall or floor (e.g. shops in Icon Siam, or floor G).
3. Answer shop-specific questions (location, category, description, opening hours).
4. Recommend shops from natural-language intent ("where can I buy athletic shoes?").
5. Handle no-answer cases without hallucinating; answer only from CSV-backed context.

### End-to-end pipeline

```text
shops.csv
  -> validate/reference-check raw data without dropping rows
  -> normalize/canonicalize using validator-produced corrections
  -> one document per source row (+ metadata + validation trace)
  -> embed
  -> vector store (Chroma / FAISS / Qdrant)
  -> semantic retrieval (top-k, optional metadata match)
  -> LLM generation (grounded, no hallucination)
  -> REST API (POST /chat)
  -> (bonus) simple UI
```

### Deliverables (from PDF)

- Source code (RAG pipeline + API), unit tests, Dockerfile.
- `README.md` with setup, API-key config, architecture overview, and data
  cleaning / chunking / embedding strategy.
- Config files: `requirements.txt`, `.env.example`.

### Production considerations (graded)

- Modularity (ingestion / retrieval / LLM / API separated).
- Unit tests for core logic.
- Docker portability.
- Prompt engineering that prevents hallucinations.
- Graceful error handling (missing data, API timeouts).

### Global gates

- Answers grounded only in the provided CSV.
- Prompt prevents hallucinations.
- Tests and Docker must pass before completion.

## Requirement areas

- `data-ingestion/` — CSV ingestion, non-destructive validation/reference checks,
  normalization, document building, indexing.
  - `pipelines/index.md` — ordered data-ingestor pipeline requirement, with one focused
    stage requirement file per active stage (`loader`, `validator`, `normalizer`,
    `feature_builder`, `writer`). The short-lived `cleaner` replan is superseded.
  - `query-space.md` — enumerated user query catalog (A–I) + Qdrant capability mapping;
    defines what metadata ingestion must prepare. Vector store decision: ADR-001 (Qdrant).
- `agent-layer/` — runtime agent orchestration that retrieves from Vector DB records
  produced by ingestion and generates grounded chat answers.

## Related ClickUp tasks

- `86exuhyar` — Business requirements: Retail RAG chatbot (this master requirement).
- `86exujw3d` — Create project rules structure (parent of rules subtasks).
- `86exujxe1` — Rules: data ingestion (defines `rules/coding/data-ingestion` + testing).
