# Query space — what users can ask

Enumerated from the master business use cases (ClickUp `86exuhyar`) crossed with the
actual `shops.csv` column values. Purpose: know the retrieval target before building
ingestion, so the document builder stores the right metadata shape.

This is a **retrieval/requirements reference**, not a retrieval implementation. Ingestion's
job is only to make the metadata in each point support these query types.

Generating this catalog also sized the storage requirement: the data is a **single
denormalized entity** (one shop "table", no joins) and the queries need only exact filters,
semantic similarity, hybrid (filter + vector), and time range — **no SQL aggregation,
joins, or relational features.** Combined with the non-functional requirement that this is
a **customer-facing chatbot needing low-latency retrieval**, a purpose-built vector engine
fits better than a relational DB. This is why PostgreSQL + pgvector is not warranted and the
vector store stays Qdrant (see ADR-001).

## Vocabulary (actual values, 12 rows)

| Column | Values |
|--------|--------|
| mall (canonical) | ICONSIAM · Siam Center · Siam Paragon |
| category | Sports · Electronics · Cafe · Fashion · Beauty · Books · Supermarket · Jewelry |
| floor | 1 · 2 · 3 · G · M |
| shop | Nike · Apple Store · Starbucks · Zara · Sephora · Adidas · Kinokuniya · Gourmet Market · Rolex · Uniqlo · Lush · H&M |
| open_time | 08:00–11:00 |
| close_time | 20:00–22:00 |

## Query catalog

| Type | Use case | Example | Mechanism |
|------|----------|---------|-----------|
| A. By category | UC1 | "ร้านกีฬามีอะไรบ้าง" → Nike, Adidas | exact filter `category` or semantic (synonym) |
| B. By mall | UC2 | "ร้านใน ICONSIAM" | exact filter `mall_name` (needs canonical) |
| C. By floor | UC2 | "ชั้น G มีร้านไหน" | exact filter `floor` |
| D. Shop-specific | UC3 | "Starbucks เปิดกี่โมง" | exact match `shop_name` → attributes |
| E. Semantic / intent | UC4 | "ซื้อรองเท้าวิ่งได้ที่ไหน" → Nike | vector search on description/shop |
| **F. Composite / hybrid ★** | UC1+UC2 | "sports shop ใน Icon Siam" → Nike (not Adidas) | semantic + metadata filter together |
| G. Time-based | UC3 | "ร้านไหนยังเปิดหลัง 3 ทุ่ม" | range filter on numeric time |
| H. Aggregation | – | "Siam Paragon มีกี่ร้าน" → 4 | count/group — weak for pure RAG |
| I. No-answer | UC5 | "ร้านอาหารญี่ปุ่น" → none | score threshold / empty → "unavailable" |

`★` F is the exercise's own acceptance example ("sports shop in Icon Siam → Nike") and
forces hybrid retrieval (semantic intent + a hard mall filter).

## Mechanism → Qdrant capability (engine vs our client wrapper)

The Qdrant engine covers every type we need; the gap is only in our thin client wrapper
(`src/libs/database/vector/qdrant/main.py`), which today wraps `MatchValue` exact filters
only. Source: Qdrant docs — Indexing (payload index types) + Filtering (Match/Range/bool clauses).

| Type | Qdrant engine | Our client today | Gap to close |
|------|---------------|------------------|--------------|
| A/B/C/D exact | `Match` (`keyword`/`integer` index) | `MatchValue` ✅ | (optional) `MatchAny` for IN |
| E semantic | dense vector search | `search()` ✅ | none |
| F hybrid | vector + filter in one query | `search(filter=...)` ✅ | none |
| G range (time) | `Range` on `integer`/`float`/`datetime` index | ❌ | add `Range`; store numeric time |
| H aggregation | Facet API = counts only | — | simple count over one entity, do in app |
| I no-answer | score + `is_empty`/`is_null` | score only | threshold (retrieval side) |

Key correction: Qdrant **does** support time/range queries natively (numeric or datetime
payload index + `Range` gte/lte). The earlier "Qdrant has no range" note referred to our
client wrapper, not the engine.

## How natural language becomes a query (no LLM-to-DB coupling)

The LLM client only exposes `generate()` + `embed()`. It never builds Qdrant queries.
Translating a question into a filter is **our retrieval code**, optionally helped by an LLM
slot-extraction step that returns a small fixed JSON we define and validate:

```text
question
  ├─ (optional) LLM slot extraction → {intent, mall_name, category, floor, open_after, ...}
  ├─ embed(intent or full question) → vector
  ├─ our code maps slots → Qdrant filter (deterministic, validated)
  └─ search(vector, filter) → context → LLM generate(answer)
```

This is analogous to text-to-SQL but safer: the model fills a constrained slot schema we
control instead of emitting raw query strings, so there is no invalid-query or injection
path. Generality is lower than SQL, but the query space here is a single entity with simple,
fully-enumerated filters — no relational complexity that would need SQL.

## What ingestion must prepare (the only ingestion-side obligations)

1. **Normalized metadata in the payload** (B, C, D, F) — store canonical `mall_name`,
   `floor`, `category`, `shop_name`, not raw values, so exact filters match.
2. **Numeric time alongside display** (G) — store `open_minutes` / `close_minutes` (int)
   in addition to display `open_time` / `close_time`, so range filters work.
3. **Embed text + structured metadata together** (E, F) — each point carries both the
   combined `embed_text` (for semantic) and the individual fields (for filtering).

Out of ingestion scope: aggregation (H), no-answer thresholds (I), and slot extraction —
those belong to the retrieval / API layer.
