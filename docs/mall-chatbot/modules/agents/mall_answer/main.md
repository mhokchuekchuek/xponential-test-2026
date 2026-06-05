# **🤖 MallAnswerAgent**

Deterministic planner and grounded answer agent for mall shop questions.


---


## **📍 Location**

[`src/mall_chatbot/modules/agents/mall_answer/main.py`](../../../../../src/mall_chatbot/modules/agents/mall_answer/main.py)


---


## **📋 Overview**

`MallAnswerAgent` coordinates retrieval tools and answer generation.

Unlike a ReAct agent, it does not let the model decide which database query to run. It plans filters in deterministic application code, retrieves source records, and only then calls the LLM to produce a grounded answer.


---


## **⚙️ Configuration**

| Property | Value |
|----------|-------|
| LLM abstraction | `BaseLLM` |
| Vector abstraction | Tools use `BaseVectorStore` |
| Planning style | Deterministic slot/filter extraction |
| Default retrieval `k` | `5` |
| Count retrieval limit | `100` |
| Minimum score | `0.2` |


---


## **📥 Input State**

| Field | Type | Description |
|-------|------|-------------|
| `query` | `str` | User question |
| `thread_id` | `str` | Conversation thread id (required) |
| `user_id` | `str | None` | Pass-through user id |
| `context` | `dict` | Prior-turn resolved scope; inherited on anaphoric follow-ups |
| `steps` | `list[dict]` | Existing workflow steps, usually empty |


---


## **📤 Output State**

| Field | Type | Description |
|-------|------|-------------|
| `response` | `str` | Final answer or unavailable message |
| `sources` | `list[dict]` | Normalized source records used for grounding |
| `steps` | `list[dict]` | Includes `plan`, `retrieve`, or `count` steps |
| `plan` | `dict` | Serialized `MallQueryPlan` |
| `error` | `None` | Reserved error field |


---


## **🧭 Planning**

`MallAnswerAgent.plan()` maps known language into a `MallQueryPlan`.

| Slot | Examples | Output |
|------|----------|--------|
| Mall | `Icon Siam`, `iconsiam`, `ไอคอนสยาม` | `mall_name=ICONSIAM` |
| Category | `sports`, `running`, `shoes`, `กีฬา` | `category=Sports` |
| Shop | `Nike`, `Starbucks`, `H&M` | `shop_name=<canonical>` |
| Floor | `floor G`, `level 2`, `ชั้น 1` | `floor=<value>` |
| Count | `how many`, `count`, `กี่ร้าน` | `is_count=True` |
| Time | `open at 10:00`, `after 9pm`, `open at 1am` | minutes filters; `open at` uses `cross_midnight` OR logic |
| Unsupported | `Japanese restaurant`, `sushi` | unavailable branch |


---


## **🔄 Execution Paths**


### ✅ **Normal Answer**

```text
plan(query)
  -> retrieve sources with lookup/search tool
  -> normalize + score-filter sources
  -> generate answer with BaseLLM.generate()
```


### 🔢 **Count**

```text
plan(query)
  -> retrieve count sources
  -> count unique sources with ShopCountTool
  -> format deterministic count response
```


### ❌ **No Answer**

```text
unsupported category OR no sources
  -> return "I do not have that information in the available shop data."
```


---


## **🔧 Tools**

| Tool | Purpose | Documentation |
|------|---------|---------------|
| `ShopSearchTool` | Embed query and run vector search | [tools/README.md](../../tools/README.md) |
| `ShopLookupTool` | Exact metadata lookup | [tools/README.md](../../tools/README.md) |
| `ShopCountTool` | Deterministic unique source counting | [tools/README.md](../../tools/README.md) |
| `ShopSourceFormatterTool` | Normalize sources and build prompt context | [tools/README.md](../../tools/README.md) |


---


## **🛡️ Grounding**

The system prompt instructs the LLM to answer only from source records and to say information is unavailable when missing.

Code enforces this before generation: if no normalized source exists, the LLM is not called.

Prompts are not a query-planning surface. They do not include Qdrant API or filter syntax; `MallAnswerAgent.plan()` and the vector-store wrapper own deterministic filter construction.


---


## **💡 Example Flows**


### 🔎 **Hybrid Retrieval**

```text
Query: "Which sports shop is in Icon Siam?"

1. plan -> filters: {"mall_name": "ICONSIAM", "category": "Sports"}
2. search -> source: Nike
3. answer -> "The sports shop in Icon Siam is Nike..."
```


### 🌙 **Cross-Midnight Time Filter**

```text
Query: "What is open at 1am?"

1. plan -> same-day branch OR overnight branch
2. search -> source: Night Market when the overnight fixture is indexed
3. answer -> generated only from retrieved source records
```


---


## **🔗 Related Files**

| File | Purpose |
|------|---------|
| `src/mall_chatbot/modules/workflows/mall_chatbot/main.py` | Calls the agent |
| `src/mall_chatbot/modules/tools/shop_search.py` | Semantic retrieval |
| `src/mall_chatbot/modules/tools/shop_lookup.py` | Exact lookup |
| `src/mall_chatbot/modules/tools/shop_count.py` | Count handling |
| `src/mall_chatbot/modules/tools/shop_source_formatter.py` | Source formatting |
