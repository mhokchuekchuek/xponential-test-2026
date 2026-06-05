# **💻 Local Development Setup**

Development environment for the Retail RAG mall chatbot.


---


## **📑 Table of Contents**

- [Documentation](#-documentation)
- [Quick Start](#-quick-start)
- [Verify Installation](#-verify-installation)
- [Access Services](#-access-services)
- [Troubleshooting](#-troubleshooting)


---


## **📖 Documentation**

| | | |
|:---:|:---:|:---:|
| [🏗️ **Architecture**](architecture/README.md)<br/>Layering and flow | [🖥️ **UI**](ui/README.md)<br/>Browser demo | [🔗 **API**](api/chat.md)<br/>Endpoint contract |
| [🧪 **Evaluation**](evaluation/README.md)<br/>Validation commands | [🔄 **Modules**](modules/README.md)<br/>Workflow, agent, tools | [🏠 **Docs Home**](README.md)<br/>Reader path |


---


## **🚀 Quick Start**


### 1️⃣ **Setup Environment**

```bash
make install
make env
```

Edit `.env` locally when running live LLM calls. Do not commit secrets.


### 2️⃣ **Start Docker Services**

```bash
make up
```

This starts:

- Qdrant (port `6333`) - vector database
- LiteLLM Proxy (port `4000`) - LLM gateway


### 3️⃣ **Build the Vector Index**

```bash
make ingest
```

This reads `data/shops.csv`, validates/normalizes rows, builds one document per shop, and writes to Qdrant.


### 4️⃣ **Start API**

```bash
make serve
```


### 5️⃣ **Start UI**

In a second terminal:

```bash
make ui
```


### 6️⃣ **Run Validation**

```bash
make test
.venv/bin/python -m pip check
```

Live checks, when `.env` has a valid key:

```bash
make test-live
make test-mall-chatbot-live
```


---


## **✅ Verify Installation**

Health check:

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

API descriptor check:

```bash
curl http://localhost:8000/ | head
```

UI check:

```text
http://localhost:8501/
```

Chat smoke:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "sports shop in Icon Siam",
    "thread_id": "demo",
    "include_sources": true,
    "include_steps": true
  }'
```


---


## **🔗 Access Services**

| Service | URL |
|---------|-----|
| Browser UI | http://localhost:8501/ |
| API Server | http://localhost:8000 |
| API Descriptor | http://localhost:8000/ |
| API Docs | http://localhost:8000/docs |
| Health | http://localhost:8000/health |
| LiteLLM Proxy | http://localhost:4000 |
| Qdrant Dashboard | http://localhost:6333/dashboard |


---


## **❌ Troubleshooting**

| Symptom | First check | Likely area |
|---------|-------------|-------------|
| API import fails | `requirements.txt` includes FastAPI/Uvicorn; run `pip check` | Dependencies |
| UI does not load | `make serve` is running, then start `make ui` and open `http://localhost:8501/`; `GET /` on port `8000` is only the API descriptor | UI |
| `/chat` returns 500 | Qdrant/LiteLLM env values and `dependencies/mall_chatbot.py` | Composition root |
| `sports shop in Icon Siam` returns Adidas | Planner filters in `MallAnswerAgent.plan()` | Agent planning |
| No-answer hallucination | Empty-source path and system prompt | Agent grounding |
| Count answer is wrong | `ShopCountTool.count_sources()` and source ids/names | Tooling |
| Live tests skip | `RUN_*` env flags and valid `.env` API key | Validation setup |


---


## **🛡️ Safe Extension Workflow**

1. Add or update a behavior case under `configs/evaluation/mall_chatbot/{single_turn,multi_turn,negative}/` (or a focused pytest).
2. Change planner/tool/API/UI behavior.
3. Run `make test` and `pip check`.
4. Run live checks only when external API calls are acceptable.
5. Update docs after validation, not before.
