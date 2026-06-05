# **🤖 Mall Chatbot Documentation**

Documentation for the Retail RAG mall chatbot API, UI, agent stack, and evaluation harness.

> 💡 **Tip:** If you only need to run the app, start with [Local Development Setup](runbook.md). If you need to change behavior, read [Architecture](architecture/README.md) first.


---


## **📋 Overview**

One grounded chatbot workflow answers mall-shop questions from Qdrant records produced by the ingestion pipeline.

| Area | Purpose |
|------|---------|
| **UI** | Browser demo served at `GET /` |
| **API** | FastAPI `/chat` and `/health` endpoints |
| **Workflow** | Request-scoped chat flow |
| **Agent** | Deterministic query planning + grounded answering |
| **Tools** | Search, lookup, count, and source formatting |
| **Evaluation** | YAML cases, live/API runner, JSON/CSV results |


---


## **📖 Documentation**

| | | |
|:---:|:---:|:---:|
| [🏗️ **Architecture**](architecture/README.md)<br/>Code and system architecture | [🖥️ **UI**](ui/README.md)<br/>Browser demo | [🔗 **API**](api/chat.md)<br/>REST endpoints |
| [🔄 **Modules**](modules/README.md)<br/>Workflow, agent, tools | [🧪 **Evaluation**](evaluation/README.md)<br/>Behavior validation | [💻 **Runbook**](runbook.md)<br/>Local setup and troubleshooting |


---


## **🏗️ System Architecture**

<details>
<summary>📊 System Architecture</summary>

![System Flow](assets/diagrams/system_flow.svg)

</details>


---


## **🔄 Chatbot Workflow**

```text
GET /
  -> browser UI
  -> POST /chat
  -> ChatbotService
  -> MallChatbotRepository
  -> MallChatbotWorkflow
  -> MallAnswerAgent
  -> ShopSearchTool / ShopLookupTool / ShopCountTool / ShopSourceFormatterTool
  -> BaseLLM + BaseVectorStore
```

**Grounding rule:** the LLM only sees retrieved source records; it does not generate Qdrant queries.


---


## **🚀 Quick Start**

```bash
make up
make ingest
make serve
```

Open the UI:

```text
http://localhost:8000/
```

Smoke test the API:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query":"sports shop in Icon Siam","include_sources":true}'
```


---


## **📝 Design Decisions**

| Decision | Description | Applies To | Link |
|----------|-------------|------------|------|
| Feature slice | Keep chatbot API/usecase/repository/modules together | `src/mall_chatbot/**` | [Architecture](architecture/README.md) |
| Plain workflow | Use a Python workflow until branching/memory needs LangGraph | `MallChatbotWorkflow` | [Workflow](modules/workflows/mall_chatbot/main.md) |
| Deterministic planning | Application code maps slots to filters | `MallAnswerAgent` | [Agent](modules/agents/mall_answer/main.md) |
| Thin UI | Serve a static browser demo from FastAPI | `GET /` | [UI](ui/README.md) |
| Deterministic evaluation | Use explicit checks instead of LLM-as-judge for this small scope | `evaluation/**` | [Evaluation](evaluation/README.md) |


---


## **🔮 Future Improvements**

| Improvement | Description | Improves | Notes |
|-------------|-------------|----------|-------|
| Persistent memory | Store conversation history beyond pass-through `thread_id` | Workflow/API | Not implemented |
| Rich UI | Add screenshots/design system or separate frontend if required | UI | Current UI is a demo |
| Query planner expansion | Add more slot patterns or validated JSON slot extraction | Agent | Do not expose Qdrant syntax to prompts |
