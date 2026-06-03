# Data ingestion — business requirement

Backup of ClickUp tasks `86exuhyar` (master, ingestion steps) and `86exujxe1`
(rules). See `data-shape.md` for the concrete input.

## Goal

Turn `shops.csv` into a clean, queryable vector index so the RAG chatbot can retrieve
relevant shop records and answer grounded questions.

## Scope

- Read `shops.csv`.
- Clean and normalize:
  - mall names -> canonical (alias map).
  - open/close times -> one display format.
  - validate required fields, handle blanks.
- Build one document per shop, preserving metadata for filtering / source display.
- Generate embeddings and store documents in a local vector DB.
- Provide a script to rebuild the index from CSV.

## Non-goals

- No PDF parsing (input is CSV, not the erp-multi-agent PDF pattern).
- No real chunking — 12 rows, one document per shop.
- No retrieval / LLM / API logic here (separate requirement areas).
- No LLM-based structured extraction (deterministic CSV cleaning is enough).

## Constraints

- Use existing `src/libs` selectors for embeddings and vector store; keep
  business-specific cleaning out of `src/libs`.
- Config via YAML + `@env` for keys/URLs; never hardcode secrets.
- Deterministic, testable cleaning functions (unit-tested per `86exuhyar` step 2).

## Success criteria

- [ ] Clean dataset produced from raw CSV.
- [ ] Unit tests cover mall-name and time normalization.
- [ ] Every CSV row becomes a document with metadata.
- [ ] Index can be rebuilt and queried locally.
- [ ] Retrieval sanity: "sports shop in Icon Siam" -> Nike; "beauty shops in Siam
      Center" -> Sephora / Lush (validated downstream in retrieval).

## Behavioral rules to encode (from rules task 86exujxe1)

| Concern | Decision for this dataset |
|---------|---------------------------|
| Input contract | CSV with the 7 known fields; missing column -> fail fast. |
| Validation | `shop_name` + `mall_name` required; blank -> skip row + log. |
| Idempotency | Rebuild is full-replace of the collection; rerun yields same index. |
| Duplicate handling | Stable doc id from (canonical mall + shop) -> upsert, no dupes. |
| Partial failures | One bad row must not abort the batch; collect + report. |
| Bad-record behavior | Drop + log bad rows; never embed records with null required fields. |

## Source references

- ClickUp master: https://app.clickup.com/t/86exuhyar (steps 2-4).
- ClickUp rules: https://app.clickup.com/t/86exujxe1.
- PDF: `~/Downloads/retail-rag-interview-exercise (1).pdf` (section 2.1 Data Ingestion).
