# **🏗️ Architecture**

System and code architecture for the Retail RAG mall chatbot.


---


## **📖 Documentation**

| | |
|:---:|:---:|
| [🔗 **API Reference**](../api/chat.md)<br/>Endpoint contracts | [🔄 **Modules**](../modules/README.md)<br/>Workflow, agent, tools |
| [🖥️ **UI Demo**](../ui/README.md)<br/>Browser entrypoint | [🧪 **Evaluation**](../evaluation/README.md)<br/>Validation path |


---


## **📋 Overview**

The chatbot follows a feature-sliced Clean Architecture shape adapted from `erp-multi-agent`.

| Pattern | Purpose | Implementation |
|---------|---------|----------------|
| Lightweight UI | Streamlit browser demo without frontend build tooling | `src/mall_chatbot/ui/app.py` runs separately and calls `POST /chat`; `GET /` returns an API descriptor with the UI URL |
| Clean Architecture | Separate HTTP, usecase, repository, and domain modules | `api` → `usecases` → `repositories` → `modules` |
| Repository Pattern | Keep workflow invocation behind an interface | `repositories/chatbot/` |
| Dependency Injection | Build providers/tools/agent/service in one composition root | `dependencies/mall_chatbot.py` |
| Selector Pattern | Swap providers through reusable infra selectors | `src.libs.*.selector` |
| Deterministic Planning | Keep DB filter construction out of the LLM | `MallAnswerAgent.plan()` |


---


## **🌐 System Architecture**

![System Flow](../assets/diagrams/system_flow.svg)


---


## **🔄 Runtime Flow**

1. Browser users open the Streamlit UI, typically at `http://localhost:8501`.
2. The UI posts the same JSON contract direct API callers use to `POST /chat` on the FastAPI service.
3. `chat()` receives `ChatRequest`.
4. FastAPI injects `ChatbotService` from `get_chatbot_service()`.
5. `ChatbotService.chat()` delegates to `MallChatbotRepository.invoke()`.
6. `MallChatbotRepository` runs the LangGraph graph compiled with a checkpointer, keyed by the required `thread_id` (conversation memory).
7. `MallChatbotWorkflow` loads any prior-turn context for the thread and calls `MallAnswerAgent.execute()`.
8. `MallAnswerAgent` plans filters, retrieves sources, and only then calls the LLM.
9. The route returns `ChatResponse`; the UI renders answer, sources, and steps.


---


## **📂 File Structure**

```text
src/mall_chatbot/
├── api/
│   ├── app.py
│   ├── routes/chat.py
│   └── schemas/chat.py
├── dependencies/
│   └── mall_chatbot.py
├── ui/
│   └── app.py
├── usecases/
│   └── chatbot/main.py
├── repositories/
│   └── chatbot/
│       ├── base.py
│       └── main.py
└── modules/
    ├── workflows/mall_chatbot/
    ├── agents/mall_answer/
    └── tools/
```


---


## **🧱 Layer Responsibilities**

| Layer | Location | Responsibility |
|-------|----------|----------------|
| UI | `src/mall_chatbot/ui/app.py` | Collect query and render API response |
| API | `src/mall_chatbot/api/` | HTTP endpoints and schemas |
| Dependencies | `src/mall_chatbot/dependencies/` | Runtime composition root |
| Usecases | `src/mall_chatbot/usecases/` | Application service boundary |
| Repositories | `src/mall_chatbot/repositories/` | Workflow invocation boundary |
| Modules | `src/mall_chatbot/modules/` | Workflow, agent, tools |
| Infrastructure | `src/libs/` | Generic LLM/vector/config/logger providers |
| Evaluation | `evaluation/`, `configs/evaluation/`, `scripts/run_eval.py` | Behavior validation harness |


---


## **🚧 Boundaries**

| Boundary | Rule |
|----------|------|
| UI | Uses public API only; no provider calls or raw CSV reads |
| API | No retrieval or LLM logic in route handlers |
| Usecase | Delegates to repository; does not know tool details |
| Repository | Compiles the workflow graph and owns conversation memory (LangGraph checkpointer, keyed by `thread_id`) |
| Workflow | Defines the LangGraph `StateGraph` (uncompiled); accumulates `messages`/`context`, no singleton request mutation |
| Agent | Plans filters in code; never accepts raw LLM-generated Qdrant queries |
| Tools | Use `BaseLLM` and `BaseVectorStore`; no direct provider SDK imports |
| Prompts | Ground final answers from retrieved records; never embed Qdrant API syntax |


---


## **🔗 Related Files**

| File | Purpose |
|------|---------|
| `src/mall_chatbot/api/app.py` | FastAPI app and UI route |
| `src/mall_chatbot/dependencies/mall_chatbot.py` | Composition root |
| `src/mall_chatbot/modules/agents/mall_answer/main.py` | Planner and answer agent |
| `src/libs/database/vector/qdrant/main.py` | Qdrant filter conversion |
