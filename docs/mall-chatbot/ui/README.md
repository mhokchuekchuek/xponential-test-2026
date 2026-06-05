# **🖥️ Mall Chatbot UI**

Streamlit multi-turn chat demo for the Retail RAG mall chatbot.


---


## **📍 Location**

[`src/mall_chatbot/ui/app.py`](../../../src/mall_chatbot/ui/app.py)

Talks to the FastAPI backend over HTTP:

[`src/mall_chatbot/api/routes/chat.py`](../../../src/mall_chatbot/api/routes/chat.py)


---


## **🌐 Ports**

| Service | Port |
|---------|------|
| Streamlit UI | `8501` |
| FastAPI API | `8000` |

The UI is a separate process from the API. Start the API first, then the UI:

```bash
make serve   # FastAPI on http://localhost:8000
make ui      # Streamlit on http://localhost:8501
```

Open:

```text
http://localhost:8501
```


---


## **✨ Features**

Consumer-facing chat for mall shoppers — no debug controls or internal ids on
screen.

- Multi-turn chat transcript held in `st.session_state`
- Greeting + one-click suggested questions on a fresh conversation
- Grounded, conversational answers
- Friendly, shopper-safe messages when the assistant is unreachable or errors
  (no provider/internal details leaked)
- "New chat" button that clears the transcript and starts a fresh conversation
- A stable per-session `thread_id` is sent on every `POST /chat` for backend
  conversation memory — internal only, never shown to the shopper


---


## **🔄 Request Flow**

```text
Streamlit chat_input
  -> requests.post(MALL_CHATBOT_API_URL + "/chat")
  -> FastAPI POST /chat
  -> ChatbotService / workflow / agent / tools
  -> JSON response
  -> rendered into the chat transcript
```

The UI holds **no business logic** and never invents shop facts; it only renders
what the API returns.


---


## **🔗 API Endpoint**

```
POST /chat
```


### 📤 **Request**

```json
{
  "query": "Where can I buy running shoes?",
  "thread_id": "ui-ab12cd34ef56"
}
```

`thread_id` is generated per browser session for backend memory; the UI does
not request `sources` or `steps`.


### 📥 **Response**

```json
{
  "response": "The sports shop in Icon Siam is Nike...",
  "thread_id": "ui-ab12cd34ef56",
  "sources": null,
  "steps": null
}
```

The UI renders only the `response` text.


---


## **❌ Error Handling**

All errors render as a calm, shopper-safe assistant message — no status codes,
provider names, or internal hints are shown on screen.

| Error | UI Behavior | First Check |
|-------|-------------|-------------|
| Empty query | `st.chat_input` blocks empty submit | Chat input |
| `/chat` non-2xx | "Sorry, something went wrong... please rephrase" | API response / logs |
| API unreachable | "Sorry, I can't reach the shop assistant right now" | `make serve`, `curl /health` |


---


## **⚙️ Configuration**

| Variable | Source | Default |
|----------|--------|---------|
| `MALL_CHATBOT_API_URL` | UI environment | `http://localhost:8000` |
| `UI_PORT` | Makefile / compose | `8501` |
| `MALL_CHATBOT_UI_URL` | API `/` response, compose | `http://localhost:8501` |


---


## **✅ Validation**

| Command | Result |
|---------|--------|
| `make test` | hermetic suite passes |
| `.venv/bin/python -m pytest tests/integration/mall_chatbot/test_chat_api_hermetic.py -v` | root + chat routes pass |
| `.venv/bin/python -c "import src.mall_chatbot.ui.app"` | UI module imports cleanly |
