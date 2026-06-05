# **🛒 Retail RAG Mall Chatbot**

Grounded Retrieval-Augmented Generation prototype for answering mall-shop questions from the provided `shops.csv` dataset.

> 💡 **Tip:** New to the project? Start with [Quick Start](#-quick-start), then open the Streamlit chat demo at `http://localhost:8501/`.


---


## **🔄 System Flow**


### 1️⃣ **Data Ingestion**

Validate, normalize, and index shop records without dropping source rows.

![System Flow](docs/mall-chatbot/assets/diagrams/system_flow.svg)

→ See [Data Ingestion Docs](docs/data-ingestion/README.md)


---


### 2️⃣ **Mall Chatbot API**

Process user questions through API → usecase → repository → workflow → agent/tools → providers.

→ See [Mall Chatbot Architecture](docs/mall-chatbot/architecture/README.md)


---


### 3️⃣ **UI Demo**

Run a Streamlit multi-turn chat demo that calls `POST /chat` over HTTP.

→ See [UI Demo](docs/mall-chatbot/ui/README.md)


---


## **📖 Documentation**

| | | |
|:---:|:---:|:---:|
| [🤖 **Mall Chatbot**](docs/mall-chatbot/README.md)<br/>API, UI, agent, tools, evaluation | [🖥️ **UI Demo**](docs/mall-chatbot/ui/README.md)<br/>Browser demo and request flow | [🔗 **API**](docs/mall-chatbot/api/chat.md)<br/>`/chat`, `/health`, and `/` |
| [🏗️ **Architecture**](docs/mall-chatbot/architecture/README.md)<br/>Layering and boundaries | [🧪 **Evaluation**](docs/mall-chatbot/evaluation/README.md)<br/>Behavior checks and live validation | [💻 **Runbook**](docs/mall-chatbot/runbook.md)<br/>Local setup and troubleshooting |


---


## **🚀 Quick Start**


### 1️⃣ **Install Dependencies**

```bash
make install
```


### 2️⃣ **Create Local Environment File**

```bash
make env
```

Set a real key locally before live LLM calls:

```text
OPENAI_API_KEY=...
```

Do not commit `.env` or real secrets.


### 3️⃣ **Start Services**

```bash
make up
```

This starts:

- Qdrant on `http://localhost:6333`
- LiteLLM proxy on `http://localhost:4000`


### 4️⃣ **Build the Vector Index**

```bash
make ingest
```


### 5️⃣ **Start the API**

```bash
make serve
```

API available at `http://localhost:8000`.


### 6️⃣ **Start the Streamlit UI**

In a second terminal (the UI calls the API over HTTP):

```bash
make ui
```

Open:

```text
http://localhost:8501/
```


---


## **✅ Verify Installation**

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "sports shop in Icon Siam",
    "include_sources": true,
    "include_steps": true
  }'
```


---


## **🧹 Data Strategy**

| Concern | Strategy |
|---------|----------|
| Source rows | Preserve every CSV row; validation issues do not drop rows |
| Mall names | Reference/batch correction maps normalize variants to canonical values |
| Time fields | Normalize to `HH:MM`; derive `open_minutes`, `close_minutes`, and `cross_midnight` |
| Chunking | No chunking; one document per shop row |
| Embedding text | Shop, category, mall, floor, description, and hours |
| Vector DB | Qdrant with deterministic ids for idempotent upserts |


---


## **🧪 Validation**

| Check | Result |
|-------|--------|
| `make test` | `168 passed, 4 skipped` |
| `unittest discover` | `166 tests OK` |
| `pip check` | passed |
| Live ingestion | `3 passed` |
| Live chatbot API | `2 passed` |
| Docker build + UI/import smoke | passed |
