# **🛒 POST /chat**

Mall chatbot endpoint for grounded shop questions.


---


## **📍 Location**

[`src/mall_chatbot/api/routes/chat.py`](../../../src/mall_chatbot/api/routes/chat.py)

App entrypoint:

[`src/mall_chatbot/api/app.py`](../../../src/mall_chatbot/api/app.py)


---


## **🔄 Code Flow**

![Code Flow](../assets/diagrams/api_chat_flow.svg)


---


## **📥 Request Schema**

`src/mall_chatbot/api/schemas/chat.py`

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `query` | string | Yes | - | User question. Must be non-empty. |
| `thread_id` | string | Yes | - | Conversation thread id. Must be non-empty. Reuse it across turns to keep memory (LangGraph checkpointer); follow-ups inherit the prior turn's scope. Use a fresh id to start a new conversation. |
| `user_id` | string | No | `None` | Caller-provided user id. Passed through; not stored on tools. |
| `include_sources` | bool | No | `false` | Include retrieved source records in response. |
| `include_steps` | bool | No | `false` | Include plan/retrieval/count steps in response. |


---


## **📤 Response Schema**

| Field | Type | Description |
|-------|------|-------------|
| `response` | string | Final answer or unavailable message |
| `thread_id` | string | Conversation thread id, echoed from the request |
| `sources` | list/null | Retrieved sources when `include_sources=true` |
| `steps` | list/null | Execution steps when `include_steps=true` |


### 📦 **Source Schema**

| Field | Type | Description |
|-------|------|-------------|
| `id` | string/null | Vector point id |
| `score` | number/null | Vector similarity score when available |
| `metadata` | object | Shop metadata from vector payload |
| `text` | string/null | Embedded/source text |


---


## **💡 Example**


### 📤 **Request**

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "sports shop in Icon Siam",
    "thread_id": "thread-123",
    "include_sources": true,
    "include_steps": true
  }'
```


### 📥 **Response**

```json
{
  "response": "The sports shop in Icon Siam is Nike...",
  "thread_id": "thread-123",
  "sources": [
    {
      "id": "...",
      "score": 0.91,
      "metadata": {
        "shop_name": "Nike",
        "mall_name": "ICONSIAM",
        "category": "Sports",
        "floor": "1"
      },
      "text": "Nike | Sports | ICONSIAM | floor 1 ..."
    }
  ],
  "steps": [
    {"name": "plan", "data": {"mall_name": "ICONSIAM", "category": "Sports"}},
    {"name": "retrieve", "data": {"source_count": 1}}
  ]
}
```


---


## **🧭 Other Endpoints**

| Method | Path | Purpose | Source |
|--------|------|---------|--------|
| `GET` | `/` | API/UI descriptor JSON (points to the Streamlit UI) | `src/mall_chatbot/api/app.py` |
| `GET` | `/health` | Health check, returns `{"status":"ok"}` | `src/mall_chatbot/api/app.py` |

The browser demo is the standalone Streamlit app
(`src/mall_chatbot/ui/app.py`), served on port `8501`, not from `GET /`.


---


## **❌ Errors**

| Status | Description | First Check |
|--------|-------------|-------------|
| `422` | Request validation failed, e.g. empty `query` or missing/empty `thread_id` | Request body |
| `500` | Chatbot service unavailable | LLM/Qdrant env and `dependencies/mall_chatbot.py` |

The route intentionally returns a generic `500` detail:

```json
{"detail":"Mall chatbot service is unavailable."}
```

This avoids leaking provider details or prompt content.
