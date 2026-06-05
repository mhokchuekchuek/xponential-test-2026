# **🏗️ Pipeline Architecture & Design**

This page explains the technical architecture, design decisions, and execution lifecycle of the Retail RAG data ingestion pipeline (`src/ingestor/`).

---

## **🎯 Reader Goal**

Use this page to understand how the ingestion system is composed, how config options affect execution, and how raw files are processed and loaded into the vector database.

This page serves as an **explanation-oriented guide** for developers or agents before modifying or adding stages to `src/ingestor/`.

---

## **🧠 Source of Truth**

This design implements accepted architectural decisions:

| Source | Relevant Decision |
| :--- | :--- |
| `~/mhok-kn/knowledge/.../decisions.md` | **ADR-002**: Staged pipeline + shared `ctx` + declarative YAML configuration |
| `~/mhok-kn/knowledge/.../decisions.md` | **ADR-001**: Choice of Qdrant as the vector store and payload filtering schemas |
| `~/mhok-kn/knowledge/.../freshness.md` | Verified high-confidence memory snapshot |

---

## **🔄 Execution Lifecycle**

The ingestion pipeline runs as a sequential, configuration-driven series of stages. The diagram below illustrates how configuration files build runtime adapters and stage modules, and how they interact with the shared pipeline context (`ctx`).

```mermaid
graph TD
    Config[pipeline.yaml] --> Comp[Composition Root]
    Env[Env Vars] --> Comp
    Comp -->|Instantiates| Sel[StageSelector]
    Comp -->|Builds| SharedCtx[Shared ctx]
    Sel -->|Loads| L[LoaderStage]
    Sel -->|Loads| V[ValidatorStage]
    Sel -->|Loads| N[NormalizerStage]
    Sel -->|Loads| F[FeatureBuilderStage]
    Sel -->|Loads| W[WriterStage]
    SharedCtx --> L
    L -->|Writes df| SharedCtx
    SharedCtx --> V
    V -->|Writes report| SharedCtx
    SharedCtx --> N
    N -->|Updates df| SharedCtx
    SharedCtx --> F
    F -->|Writes docs| SharedCtx
    SharedCtx --> W
    W -->|Upserts| Qdrant[(Qdrant DB)]
```

---

## **🧩 Core Architecture Concepts**

### **1. Composition Root**
The entry point of the ingestion run (e.g., `scripts/ingest.py` or `src/ingestor/main.py`) acts as the Composition Root. It:
* Loads active YAML files through `ConfigManager`.
* Automatically interpolates system environment variables using `@env VAR|default`.
* Orchestrates and wires vendor adapters (like Qdrant or embedding providers) behind abstract base interfaces (`BaseVectorStore`, `BaseLLM`).
* Constructs the ordered stages list and triggers `Pipeline.run(ctx)`.

### **2. Shared Context (`ctx`)**
Stages do not return processed datasets directly to one another. Instead, they share a loosely typed dictionary context (`ctx`).
* **State Preservation:** A stage inspects `ctx` for dependencies, performs its processing, writes its output back to `ctx`, and returns a boolean value (`True` to continue, `False` to halt execution).
* **Isolation:** Because stages communicate solely through the `ctx` boundary, they are highly decoupled and can be tested in isolation with mock input states.

### **3. Config-Driven Orchestration**
The ordering, activation, and arguments of each stage are entirely declarative, coming from `/config/pipeline.yaml`. Adding a stage or altering parameters does not require changing core pipeline execution code.

---

## **📖 Architectural Glossary**

To ensure consistent communication across developers and agents, the following terms are precisely defined for this codebase:

| Term | Definition |
| :--- | :--- |
| **Pipeline** | The top-level orchestrator that sequentially executes a set of registered stages. |
| **Stage** | An atomic, single-responsibility step of the ingestion process implementing the `BaseStage` interface. |
| **Shared Context (`ctx`)** | The shared dictionary payload passed between stages to maintain pipeline state. |
| **Loader** | The first stage of the pipeline, responsible for parsing source data (CSV, JSON, etc.) and placing a pandas DataFrame into `ctx["df"]`. |
| **Validator** | A stage that evaluates raw data constraints, checking schemas and producing warnings/reports without throwing fatal errors. |
| **Normalizer** | A stage that takes raw values and standardizes them (e.g., lowercase, float parsing, address formatting) according to validation recommendations. |
| **Feature Builder** | A stage that constructs deterministic unique IDs and formats fields into the searchable text template to prepare for embedding. |
| **Writer** | The final stage that generates vector embeddings and writes the documents and metadata payloads to the vector database. |
| **Composition Root** | The unique location in an application where the dependency injection graph is configured and instantiated. |

---

## **🛡️ Associated Coding & Testing Rules**

This conceptual architecture is enforced via granular rules. Refer to these operational documents before editing the code:

* [🛡️ Coding Entrypoint](../../rules/coding/data-ingestion/index.md)
* [🛡️ Pipeline Execution Rules](../../rules/coding/data-ingestion/pipeline.md)
* [🛡️ Stage Configuration Guidelines](../../rules/coding/data-ingestion/config.md)
* [🧪 Data Ingestion Testing Rules](../../rules/testing/data-ingestion/index.md)
