# **🔄 MallChatbotWorkflow**

LangGraph workflow for mall chatbot questions, with conversation memory.


---


## **📍 Location**

[`src/mall_chatbot/modules/workflows/mall_chatbot/main.py`](../../../../../src/mall_chatbot/modules/workflows/mall_chatbot/main.py)

State:

[`src/mall_chatbot/modules/workflows/mall_chatbot/state.py`](../../../../../src/mall_chatbot/modules/workflows/mall_chatbot/state.py)


---


## **📋 Overview**

`MallChatbotWorkflow` sits between the repository and `MallAnswerAgent`.

It extends `BaseWorkflow` and exposes `build()`, which returns an **uncompiled**
LangGraph `StateGraph`. The repository compiles it once with a checkpointer so
turns that share a `thread_id` accumulate conversation memory. The graph is a
single `answer` node; it can gain branching or extra agents later without
changing the repository contract.


---


## **🔄 Code Flow**

```text
MallChatbotRepository.__init__()
  -> MallChatbotWorkflow.build()            # uncompiled StateGraph
  -> graph.compile(checkpointer=...)        # repository owns memory

MallChatbotRepository.invoke(query, thread_id, user_id)
  -> app.invoke({...}, config={"configurable": {"thread_id": ...}})
  -> answer node: MallAnswerAgent.execute(state)
  -> append HumanMessage + AIMessage to the `messages` channel
  -> persist resolved scope to the `context` channel
```


---


## **📊 State**

| Field | Type | Description |
|-------|------|-------------|
| `query` | `str` | User question |
| `thread_id` | `str` | Conversation thread id (required end to end) |
| `user_id` | `str | None` | Request user id, pass-through only |
| `messages` | `list[BaseMessage]` | Conversation history (`add_messages` reducer) |
| `context` | `dict` | Prior-turn resolved scope for anaphoric follow-ups |
| `response` | `str` | Final answer |
| `sources` | `list[dict]` | Retrieved grounding records |
| `steps` | `list[dict]` | Plan/retrieval/count trace |
| `error` | `str | None` | Reserved error field |


---


## **💡 Implementation**

```python
def build(self) -> StateGraph:
    graph = StateGraph(MallChatbotState)
    graph.add_node("answer", self._answer)
    graph.set_entry_point("answer")
    graph.add_edge("answer", END)
    return graph

def _answer(self, state: MallChatbotState) -> dict[str, Any]:
    result = dict(self.answer_agent.execute(dict(state)))
    return {
        ...,
        "messages": [
            HumanMessage(content=state["query"]),
            AIMessage(content=result.get("response", "")),
        ],
    }
```

Memory lives in the checkpointer (owned by the repository), not on shared
singleton tools, so no request-specific data leaks across threads.


---


## **🔗 Related Files**

| File | Purpose |
|------|---------|
| `src/mall_chatbot/modules/workflows/base.py` | `BaseWorkflow` ABC (`build()`) |
| `src/mall_chatbot/repositories/chatbot/main.py` | Compiles the graph with a checkpointer and invokes it |
| `src/mall_chatbot/repositories/checkpointer/memory/main.py` | LangGraph `MemorySaver`-backed memory |
| `src/mall_chatbot/modules/agents/mall_answer/main.py` | Executes agent logic, inherits prior-turn scope |
| `src/mall_chatbot/api/routes/chat.py` | Exposes workflow result through HTTP |
