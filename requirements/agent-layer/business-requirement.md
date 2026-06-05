# Agent layer — business requirement

Backup of the agent-layer requirement derived from ClickUp master task `86exuhyar`
and the local query catalog in `requirements/data-ingestion/query-space.md`.

## Goal

Build the Retail RAG chatbot agent layer that receives a user question, retrieves
relevant shop records from the Vector DB, and generates a grounded conversational
answer through the chat API.

The agent must answer only from Vector DB records produced by the `shops.csv`
ingestion pipeline. If the retrieved context does not contain the answer, it must
say the information is unavailable instead of guessing.

## Scope

- Orchestrate the runtime flow:
  `question -> optional slot extraction -> retrieval/filter planning -> Vector DB context -> LLM answer`.
- Support the query catalog from `requirements/data-ingestion/query-space.md`:
  - category queries.
  - mall and floor queries.
  - shop-specific attribute questions.
  - semantic intent / recommendation questions.
  - hybrid semantic + metadata filter queries.
  - time-range queries.
  - simple one-entity counts where needed.
  - no-answer cases.
- Generate a final response suitable for `POST /chat`.
- Use retrieved Vector DB shop records as the only grounding material for the answer.
- Keep source records available internally so the API can later return answer-only or
  answer-plus-sources.
- Keep prompt and orchestration behavior observable and validation-ready through the
  real runtime dependency path.

## Required code layering

Copy the **conceptual layering** from `erp-multi-agent`, adapted to the smaller
Retail RAG scope. The target layer shape is:

```text
src/
  mall_chatbot/
    api/
    dependencies/
    usecases/
    repositories/
    modules/
      tools/
      agents/
      workflows/
    prompts/
```

The runtime call chain should be:

```text
POST /chat
  -> ChatService / use case
  -> MallChatbotWorkflow
  -> MallAnswerAgent
  -> mall_chatbot tools
  -> BaseVectorStore / BaseLLM providers
```

### `tools/`

Tools are single-purpose capabilities. A tool should do one narrow job and should be
safe to call from an agent or workflow.

Required tool responsibilities:

- retrieve shops from Vector DB by semantic query plus deterministic metadata filters.
- retrieve exact shop records by canonical shop/mall/category/floor metadata when needed.
- answer deterministic single-entity count queries without asking the LLM to invent counts.
- support opening-hour/time metadata queries using numeric time fields produced by ingestion.
- format retrieved shop records into source snippets for grounded answering.

Tool constraints:

- Tools must not read raw `shops.csv` at request time.
- Tools must not import provider SDKs directly; use `BaseVectorStore` / `BaseLLM`.
- Tools must not keep mutable request, user, or thread state on singleton instances.
- Tools must return structured outputs that preserve source metadata for grounding.
- Tools and prompts must not embed Qdrant API reference syntax. Qdrant filter construction
  belongs in deterministic application/vector-client code and is validated by tests.

### `agents/`

Agents coordinate more than one tool or combine planning, retrieval, and answer generation.
For the first implementation, the primary agent is `MallAnswerAgent`.

Required agent responsibilities:

- inspect the user question.
- build deterministic retrieval slots/filters for known mall chatbot query types.
- call the appropriate tools.
- decide when retrieved context is empty or insufficient.
- generate a final grounded answer using only retrieved source records.

Agent constraints:

- The LLM must not generate raw Qdrant queries.
- The first implementation uses deterministic slot/filter extraction in application code;
  no LLM slot extraction is required. If LLM slot extraction is ever added later, it must
  emit a small fixed JSON shape that application code validates before retrieval.
- The agent must not infer mall/shop facts from general model knowledge.

### `workflows/`

Workflows compose agents and tools into the end-to-end mall chatbot flow.

Required first workflow:

```text
receive query
  -> plan query / extract deterministic slots
  -> retrieve shop records
  -> handle count/time/no-answer branches
  -> generate grounded answer
  -> return answer plus optional sources
```

Workflow constraints:

- Workflow state must be request-scoped and passed through method arguments/context.
- Do not copy `erp-multi-agent` mutable singleton tool-state patterns such as setting a
  user/customer id on shared tool instances.
- LangGraph is optional later; the first workflow may be a plain Python class if that
  keeps the prototype simpler.

## Non-goals

- No direct `shops.csv` reading in the agent runtime.
- No CSV ingestion, cleaning, normalization, embedding, or index rebuilding.
- No API route implementation details beyond the response behavior the agent must support.
- No UI/demo work.
- No raw LLM-generated Qdrant, SQL, or database queries.
- No provider-specific SDK usage inside agent orchestration.

## Constraints

- Runtime retrieval source is the Vector DB, not the raw CSV file.
- LLM provider is LiteLLM proxy through `src.libs.llm.client.BaseLLM`.
- Vector search is Qdrant through `src.libs.database.vector.BaseVectorStore`.
- Prompts should be loaded through the prompt manager when prompt management is used.
- Agent orchestration must depend on injected abstractions, not direct provider imports.
- Natural-language to filter mapping must be deterministic application code. If LLM slot
  extraction is used, it must return a small fixed JSON schema that is validated before use.
- Prompt templates are for grounded answer generation from retrieved source records only;
  they must not teach the model Qdrant API/filter syntax.
- Do not store mutable request, user, or thread state on singleton agents or tools.
- Do not log secrets, full API keys, or sensitive prompt payloads.
- Validation should exercise the real runtime dependency path when feasible. Live LLM,
  Qdrant, Docker, or API-key dependent checks may be opt-in/environment-gated instead of
  mandatory for every local run.

## Success criteria

- [ ] The agent answers supported shop questions using only retrieved Vector DB context.
- [ ] No-answer cases return an explicit unavailable/no-data response and do not hallucinate.
- [ ] Hybrid query example `"sports shop in Icon Siam"` retrieves and answers with Nike only.
- [ ] Shop-specific questions return correct attributes such as mall, floor, category,
      description, and opening hours when present in retrieved records.
- [ ] Time-range questions use numeric time metadata prepared by ingestion.
- [ ] Aggregation-style questions over the single shop entity are handled deterministically
      by application code, not by the LLM inventing counts.
- [ ] Validation demonstrates the intended real integration path or clearly documents any
      environment-gated checks needed for live LLM/Qdrant verification.

## Behavioral rules to encode

| Concern | Required behavior |
|---------|-------------------|
| Runtime source | Retrieve context from Vector DB records; do not read raw `shops.csv` at request time. |
| Grounding | Use only retrieved shop records as answer evidence. |
| No-answer | Empty/low-confidence retrieval -> say unavailable; do not infer from general knowledge. |
| Slot extraction | Optional LLM extraction must emit validated fixed JSON only. |
| Filter planning | Application code maps validated slots to Qdrant filters deterministically. |
| Provider boundary | Agent code uses `BaseLLM`, prompt manager, vector store, config, and logger via DI. |
| State safety | Request/thread/user state is passed explicitly or scoped per request; no singleton mutation. |
| Observability | Log decisions and failures at a safe summary level without secrets or full prompts. |
| Validation | Prefer real integration-path validation where feasible; gate live LLM/Qdrant checks by environment when needed. |

## Open decision

- API response shape is still open: answer-only vs answer plus retrieved sources.

## Source references

- ClickUp master: https://app.clickup.com/t/86exuhyar.
- Query catalog: `requirements/data-ingestion/query-space.md`.
- Provider decisions: `requirements/data-ingestion/open-questions.md`.
- Knowledge records:
  - `erp-multi-agent-runtime-layering`.
  - `erp-multi-agent-prompt-management`.
  - `erp-multi-agent-concurrency-memory-gotcha`.
