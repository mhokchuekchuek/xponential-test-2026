"""FastAPI application for the mall chatbot."""

import os

from fastapi import FastAPI

from src.mall_chatbot.api.routes.chat import router as chat_router

app = FastAPI(title="Mall Chatbot API")
app.include_router(chat_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Return API health status."""
    return {"status": "ok"}


@app.get("/")
def root() -> dict[str, str]:
    """Describe the API and point to the Streamlit chat UI.

    The browser demo is the standalone Streamlit app
    (``src/mall_chatbot/ui/app.py``), not an HTML page served from here.
    """
    return {
        "service": "Mall Chatbot API",
        "chat_endpoint": "/chat",
        "health_endpoint": "/health",
        "ui": os.getenv("MALL_CHATBOT_UI_URL", "http://localhost:8501"),
    }
