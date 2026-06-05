"""Streamlit multi-turn chat UI for the mall chatbot.

A consumer-facing chat assistant for mall shoppers. It holds no business logic:
every user message is sent to the FastAPI ``POST /chat`` endpoint and the
grounded answer is rendered into a running chat transcript.

A stable ``thread_id`` is generated per browser session and sent on every
request so the backend memory layer can correlate turns. The id is internal
plumbing and is never shown to the shopper.

Run with::

    streamlit run src/mall_chatbot/ui/app.py

Configure the API base URL with ``MALL_CHATBOT_API_URL`` (default
``http://localhost:8000``).
"""

from __future__ import annotations

import os
import uuid
from typing import Any

import requests
import streamlit as st

DEFAULT_API_URL = "http://localhost:8000"
REQUEST_TIMEOUT_SECONDS = 60

GREETING = "Hi! Ask me anything about the shops in the mall."
SAMPLE_QUESTIONS = [
    "Where can I buy running shoes?",
    "What shops are in ICONSIAM?",
    "Where is Rolex and what floor?",
    "Which shops are open after 9pm?",
]
UNREACHABLE_MESSAGE = (
    "Sorry, I can't reach the shop assistant right now. "
    "Please try again in a moment."
)
GENERIC_ERROR_MESSAGE = (
    "Sorry, something went wrong while looking that up. "
    "Please try rephrasing your question."
)


def get_api_url() -> str:
    """Return the chatbot API base URL, trimming any trailing slash."""
    return os.getenv("MALL_CHATBOT_API_URL", DEFAULT_API_URL).rstrip("/")


def new_thread_id() -> str:
    """Create an internal, per-session conversation id for backend memory."""
    return f"ui-{uuid.uuid4().hex[:12]}"


def init_session_state() -> None:
    """Initialize per-session chat transcript and stable thread id."""
    if "thread_id" not in st.session_state:
        st.session_state.thread_id = new_thread_id()
    if "messages" not in st.session_state:
        # Each message: {"role": "user" | "assistant", "content": str}
        st.session_state.messages = []
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None


def request_chat(*, api_url: str, query: str, thread_id: str) -> str:
    """Call ``POST /chat`` and return the assistant answer text.

    Raises ``requests.RequestException`` for transport errors and
    ``RuntimeError`` for non-2xx responses, so the caller can show a friendly
    message without leaking provider internals to the shopper.
    """
    response = requests.post(
        f"{api_url}/chat",
        json={"query": query, "thread_id": thread_id},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    if not response.ok:
        raise RuntimeError(GENERIC_ERROR_MESSAGE)
    body = response.json()
    return body.get("response", "")


def render_message(message: dict[str, Any]) -> None:
    """Render a single transcript message."""
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


def append_and_render(role: str, content: str) -> None:
    """Persist a message to the transcript and render it immediately."""
    message = {"role": role, "content": content}
    st.session_state.messages.append(message)
    render_message(message)


def handle_prompt(prompt: str, api_url: str) -> None:
    """Send one shopper question and render the assistant's reply."""
    append_and_render("user", prompt)

    with st.chat_message("assistant"):
        with st.spinner("Looking that up..."):
            try:
                answer = request_chat(
                    api_url=api_url,
                    query=prompt,
                    thread_id=st.session_state.thread_id,
                )
            except requests.RequestException:
                st.markdown(UNREACHABLE_MESSAGE)
                st.session_state.messages.append(
                    {"role": "assistant", "content": UNREACHABLE_MESSAGE}
                )
                return
            except RuntimeError as exc:
                st.markdown(str(exc))
                st.session_state.messages.append(
                    {"role": "assistant", "content": str(exc)}
                )
                return
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})


def main() -> None:
    """Render the consumer-facing mall chatbot chat UI."""
    st.set_page_config(page_title="Mall Shop Assistant", page_icon="🛍️")
    init_session_state()
    api_url = get_api_url()

    header = st.container()
    with header:
        title_col, action_col = st.columns([5, 1])
        title_col.title("🛍️ Mall Shop Assistant")
        if action_col.button("New chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.thread_id = new_thread_id()
            st.session_state.pending_prompt = None
            st.rerun()

    prompt = st.chat_input("Ask about mall shops...")
    if prompt is None and st.session_state.pending_prompt:
        prompt = st.session_state.pending_prompt
    st.session_state.pending_prompt = None

    # Greeting + suggestion chips, shown only on a fresh conversation when the
    # shopper has not just picked a suggestion.
    if not st.session_state.messages and not prompt:
        with st.chat_message("assistant"):
            st.markdown(GREETING)
        st.caption("Try asking:")
        chip_cols = st.columns(2)
        for index, sample in enumerate(SAMPLE_QUESTIONS):
            column = chip_cols[index % 2]
            if column.button(sample, key=f"sample-{index}", use_container_width=True):
                st.session_state.pending_prompt = sample
                st.rerun()

    for message in st.session_state.messages:
        render_message(message)

    if prompt:
        handle_prompt(prompt, api_url)


if __name__ == "__main__":
    main()
