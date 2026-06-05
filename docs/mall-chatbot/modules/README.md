# **📦 Modules**

Core building blocks for the mall chatbot.


---


## **📍 Location**

[`src/mall_chatbot/modules/`](../../../src/mall_chatbot/modules/)


---


## **📋 Overview**

Modules power the chatbot runtime. The workflow creates request state, the agent plans and answers, and tools execute retrieval/count/source-formatting work.


---


## **🧩 Components**

| | | |
|:---:|:---:|:---:|
| [🔄 **Workflow**](workflows/mall_chatbot/main.md)<br/>Request-scoped orchestration | [🤖 **Agent**](agents/mall_answer/main.md)<br/>Planning and grounded answer behavior | [🔧 **Tools**](tools/README.md)<br/>Search, lookup, count, formatter |


---


## **🔄 Module Flow**

```text
MallChatbotWorkflow
  -> MallAnswerAgent
    -> plan(query)
    -> ShopLookupTool OR ShopSearchTool OR ShopCountTool
    -> ShopSourceFormatterTool
    -> BaseLLM.generate()
```


---


## **📂 File Structure**

```text
src/mall_chatbot/modules/
├── workflows/
│   └── mall_chatbot/
│       ├── main.py
│       └── state.py
├── agents/
│   ├── base.py
│   └── mall_answer/main.py
└── tools/
    ├── shop_search.py
    ├── shop_lookup.py
    ├── shop_count.py
    └── shop_source_formatter.py
```


---


## **🛡️ Key Rules**

| Rule | Enforced By |
|------|-------------|
| No raw `shops.csv` access at runtime | Tools only use vector store payloads |
| No LLM-generated DB queries | `MallAnswerAgent.plan()` builds filters in code |
| No hallucination on empty context | `MallAnswerAgent` returns unavailable before generation |
| Request state is scoped per call | `MallChatbotWorkflow.invoke()` creates new state |
| Sources remain available for evaluation | `ShopSourceFormatterTool.normalize_sources()` |
