# **🧪 Evaluation Framework**

Deterministic behavior evaluation for the Retail RAG mall chatbot.


---


## **📑 Table of Contents**

- [Overview](#-overview)
- [Quick Start](#-quick-start)
- [Documentation](#-documentation)
- [Checks](#-checks)
- [Directory Structure](#-directory-structure)
- [Dataset Format](#-dataset-format)
- [Conversation Memory (Multi-turn)](#-conversation-memory-multi-turn)
- [Output Files](#-output-files)
- [Continuous Improvement Rounds](#-continuous-improvement-rounds)
- [Design Decisions](#-design-decisions)


---


## **📋 Overview**

Evaluates whether the chatbot retrieves the expected shop sources and returns grounded responses.

![Evaluation Flow](../assets/diagrams/evaluation_flow.svg)


---


## **🚀 Quick Start**


### 🌐 **Run Against a Running API**

```bash
.venv/bin/python scripts/run_eval.py mall_chatbot --base-url http://localhost:8000
```


### 🧪 **Run In-Process Live**

Uses real LLM embeddings/completions and in-memory Qdrant seeded from dataset fixtures.

```bash
.venv/bin/python scripts/run_eval.py mall_chatbot --in-process-live
```


### 📁 **Write to Explicit Output Directory**

```bash
.venv/bin/python scripts/run_eval.py mall_chatbot \
  --in-process-live \
  --output-dir results/evaluation-live
```


### 🖥️ **Run UI/API Smoke**

```bash
.venv/bin/python -m pytest tests/integration/mall_chatbot/test_chat_api_hermetic.py -v
```


---


## **📖 Documentation**

| | | |
|:---:|:---:|:---:|
| [💡 **Examples**](examples.md)<br/>Default cases and sample results | [🔗 **API**](../api/chat.md)<br/>Endpoint under evaluation | [🤖 **Agent**](../modules/agents/mall_answer/main.md)<br/>Behavior being evaluated |


---


## **⚖️ Checks**

| Check | Purpose |
|-------|---------|
| `expected_status` | Expected HTTP status code. Defaults to `200`. |
| `required_source_shop_names` | Every listed shop must appear in `sources`. |
| `forbidden_source_shop_names` | Listed shops must not appear in `sources`. |
| `response_contains_any` | At least one term must appear in response text. |
| `response_contains_all` | Every term must appear in response text. |
| `unavailable: true` | Response must contain unavailable/no-data wording and sources must be empty. |
| `expected_count` | Response must include the expected integer. |


---


## **📁 Directory Structure**

```text
evaluation/
├── loader.py                         # YAML dataset loader (file or directory)
├── repositories/
│   └── mall_chatbot.py               # External API + in-process live adapters
└── usecases/
    └── mall_chatbot.py               # Per-turn scoring and result persistence

configs/evaluation/mall_chatbot/      # Default dataset (loaded as a directory)
├── fixtures.yaml                     # Shared 12-shop fixtures for every category
├── single_turn/                      # One query per case (row hours + query space)
│   ├── row_hours.yaml
│   └── query_space.yaml
├── multi_turn/                       # Anaphoric follow-ups sharing a thread_id
│   └── refine_scope.yaml
└── negative/                         # No-answer / out-of-domain refusals
    └── no_answer.yaml

scripts/
└── run_eval.py                       # CLI entrypoint
```

The dataset is loaded as a **directory**: `fixtures.yaml` seeds the shared shop
fixtures, and every `cases` entry under `single_turn/`, `multi_turn/`, and
`negative/` is collected. A case's category defaults to its parent folder name.


---


## **📄 Dataset Format**

The dataset is split by **category**, each modeling a different conversation
shape. All categories draw from the same `fixtures.yaml` shop set.

| Category | Folder | Shape | What it proves |
|----------|--------|-------|----------------|
| Single-turn | `single_turn/` | one `query` per case | Retrieval/answer correctness for a standalone question |
| Multi-turn | `multi_turn/` | a `turns:` list sharing one `thread_id` | Conversation memory + anaphoric follow-ups inherit prior scope |
| Negative | `negative/` | `unavailable: true` | The bot refuses when there is no grounded answer |

### **Shared fixtures (`fixtures.yaml`)**

```yaml
name: mall_chatbot
fixtures:
  shops:
    - shop_name: Nike
      mall_name: ICONSIAM
      category: Sports
      floor: "1"
      open_minutes: 600
      close_minutes: 1320
      text: Nike | Sports | ICONSIAM | floor 1 | ...
```

### **Single-turn case**

```yaml
cases:
  - id: hybrid_sports_icon_siam
    query: Which sports shop is in Icon Siam?
    expectations:
      expected_status: 200
      required_source_shop_names: [Nike]
      forbidden_source_shop_names: [Adidas]
      response_contains_any: [Nike]
```

### **Multi-turn case**

Every turn runs on the case `thread_id`, so the chatbot accumulates
conversation memory. The second turn ("which of **those** …") is anaphoric: it
inherits the first turn's resolved scope (here, `mall_name: ICONSIAM`) instead
of re-planning from scratch. A multi-turn case passes only if **all** turns pass.

```yaml
cases:
  - id: iconsiam_then_open_after_9pm
    thread_id: mt-iconsiam-open
    turns:
      - query: Which shops are in Icon Siam?
        expectations:
          required_source_shop_names: [Nike, Apple Store, Starbucks, Uniqlo]
          expected_source_count: 4
      - query: Which of those are open after 9pm?   # inherits ICONSIAM scope
        expectations:
          required_source_shop_names: [Nike, Apple Store, Starbucks, Uniqlo]
          expected_source_count: 4
```

### **Negative case**

```yaml
cases:
  - id: no_answer_japanese_restaurant
    query: Where can I find a Japanese restaurant in Icon Siam?
    expectations:
      unavailable: true
```


---


## **🧠 Conversation Memory (Multi-turn)**

Multi-turn evaluation exercises the chatbot's memory layer, built on
**LangGraph**:

- The workflow is a `StateGraph` with a `messages` channel (`add_messages`
  reducer). The repository **compiles it with a checkpointer**
  (`MemoryCheckpointerRepository` → LangGraph `MemorySaver`).
- Turns sharing a `thread_id` accumulate history; the agent carries the prior
  turn's resolved scope (`mall` / `category` / `floor` / `shop`) in a `context`
  channel so anaphoric follow-ups refine the previous selection.
- The provider is selectable via `MALL_CHATBOT_CHECKPOINTER_PROVIDER`
  (default `memory`).


---


## **📊 Output Files**

| File | Purpose |
|------|---------|
| `mall_chatbot_results.json` | Full case-level details: per-turn checks, requests, responses, sources, steps, plus `category` and `is_multi_turn` |
| `mall_chatbot_summary.csv` | Quick pass/fail scan with `category`, turn count, failed turns, failed checks, and source names |


---


## **📈 Continuous Improvement Rounds**

The chatbot was iteratively optimized over **4 distinct rounds** of rigorous evaluation and feedback against the business dataset to reach a stable 100% pass rate.

### **Round 1: Scaling Retrieval Limits (Code Fix)**
* **Problem:** Broad temporal queries (e.g. *"which shops are open after 9pm?"*) failed because default vector search retrieval (`k=5`) missed several matching shops from the full list.
* **Solution:** Increased broad time-range query retrieval limits so the pipeline could capture all matching source shop records.
* **Result:** Passed 22/24 cases (failures remaining on strict response-text checks).

### **Round 2: Tightening Validation (Evaluation & Prompt Fix)**
* **Problem:** Source checks passed, but manual review found LLM response completeness issues—e.g., the model claimed information was unavailable even when matching sources were retrieved, or it listed only some sources.
* **Solution:** Tightened evaluations by adding strict `response_contains_all` checks. Refined agent prompts to forbid "no-data" responses when sources are present and mandated listing all retrieved shops.
* **Result:** 24/24 passed initially, but failed when stricter validation expectations were activated.

### **Round 3: Enforcing Answer Completeness (Code & Prompt Fix)**
* **Problem:** Even with refined prompts, the LLM occasionally omitted source shops (e.g., `Kinokuniya` or `Gourmet Market`) in long list answers, failing the newly tightened `response_contains_all` checks.
* **Solution:** Replaced pure LLM listing with **deterministic source-list formatting** in the response generator layer to guarantee every retrieved source shop is explicitly named.
* **Result:** Passed 21/24 cases under the newly introduced strict verification criteria.

### **Round 4: Achieving 100% Deterministic Passing (Production Ready)**
* **Problem:** Full coverage of all 12 source csv rows needed to be fully verified.
* **Solution:** Scaled the final test fixtures and cases to test all shop categories, malls, floors, semantic combinations, count targets, and temporal bounds.
* **Result:** **24/24 test cases fully passed** under the strictest verification mode.


---


## **📝 Design Decisions**

| Decision | Description | Applies To |
|----------|-------------|------------|
| Deterministic checks | Use explicit source/count/no-answer checks instead of LLM-as-judge | Current evaluation |
| Category split | Single-turn / multi-turn / negative folders sharing one `fixtures.yaml` | Dataset layout |
| LangGraph memory | Compile the workflow with a checkpointer so turns sharing a `thread_id` keep history | Multi-turn cases |
| Context inheritance | Agent carries prior-turn scope so anaphoric follow-ups refine the previous selection | Multi-turn cases |
| API mode | Evaluate a running app through `POST /chat` | External validation |
| In-process live mode | Build runtime stack in process with real LLM and memory Qdrant | Live behavior validation |
| UI smoke via pytest | Validate `GET /` separately from behavior scoring | Browser demo |
