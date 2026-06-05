# **🔧 Tools**

Single-purpose capabilities used by `MallAnswerAgent`.


---


## **📍 Location**

[`src/mall_chatbot/modules/tools/`](../../../../src/mall_chatbot/modules/tools/)


---


## **📋 Overview**

Tools keep provider calls and source formatting behind small, explicit classes.

They do not read raw `shops.csv` at request time, do not store mutable request state, and do not rely on prompts to produce Qdrant API syntax.


---


## **🧩 Components**

| Tool | Location | Purpose |
|------|----------|---------|
| `ShopSearchTool` | `shop_search.py` | Embed query and search Qdrant through `BaseVectorStore.search()` |
| `ShopLookupTool` | `shop_lookup.py` | Exact metadata lookup through `BaseVectorStore.get()` |
| `ShopCountTool` | `shop_count.py` | Count unique shop sources deterministically |
| `ShopSourceFormatterTool` | `shop_source_formatter.py` | Normalize sources and create answer context |


---


## **🔎 ShopSearchTool**

Semantic/hybrid retrieval.

```text
query
  -> BaseLLM.embed([query])
  -> BaseVectorStore.search(query_embedding, k, filter)
  -> raw vector results
```

| Input | Type | Description |
|-------|------|-------------|
| `query` | `str` | Text to embed and search |
| `filters` | `dict | None` | Optional deterministic metadata filters |
| `k` | `int | None` | Result limit |


---


## **🎯 ShopLookupTool**

Exact metadata lookup for known shop/mall/category/floor fields.

```text
filters
  -> remove non-exact range filters
  -> BaseVectorStore.get(filter, limit, with_vectors=False)
```


---


## **🔢 ShopCountTool**

Handles aggregation-style count questions without asking the LLM to invent counts.

Unique source key:

```text
source["id"] OR "{mall_name}|{shop_name}"
```


---


## **🧾 ShopSourceFormatterTool**

Normalizes records for API responses and builds compact source context for the LLM.

| Display Field |
|---------------|
| `shop_name` |
| `mall_name` |
| `category` |
| `floor` |
| `description` |
| `open_time` |
| `close_time` |

Context shape:

```text
Source 1: shop_name=Nike; mall_name=ICONSIAM; category=Sports; floor=1; ...
```


---


## **🛠️ Extension Guide**

1. Keep each tool single-purpose.
2. Inject `BaseLLM` / `BaseVectorStore` instead of importing SDKs.
3. Return structured data, not prose-only strings.
4. Add or update an evaluation case before relying on the behavior.
5. Wire the tool in `src/mall_chatbot/dependencies/mall_chatbot.py`.
