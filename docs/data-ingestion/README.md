# **🔄 Data Ingestion Documentation**

Welcome to the data ingestion documentation for the Retail RAG pipeline. This layer is responsible for preparing raw shop data, validating its quality, normalizing formatting inconsistencies, building searchable semantic documents, and indexing them in Qdrant.

---

## **🗺️ Reading Paths**

Depending on your goal, please follow these paths:

* **Understand the design & code architecture:** Read [🏗️ Pipeline Architecture](pipeline.md).
* **Learn how stable dataset contracts are structured:** Read [📄 Data Contract Guide](data-contract.md).
* **Check concrete business rules/schemas for the current dataset:** See [📋 Requirements Layer](../../requirements/data-ingestion/business-requirement.md).
* **See operational code constraints & instructions:** See [🛡️ Coding Rules](../../rules/coding/data-ingestion/index.md) and [🧪 Testing Rules](../../rules/testing/data-ingestion/index.md).

---

## **📋 Pipeline Stages & Flow**

The data ingestor runs as an ordered, config-driven sequence of stages. Each stage communicates through a shared pipeline context (`ctx`).

| Order | Stage | Class / Module | Purpose | Main Outputs |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Loader** | `LoaderStage` | Loads raw data from a source file | `ctx["df"]` (raw records) |
| **2** | **Validator** | `ValidatorStage` | Performs non-destructive checks against schema & references | `ctx["validation_report"]`, `ctx["corrections"]` |
| **3** | **Normalizer** | `NormalizerStage` | Applies corrections and type-specific normalizations | `ctx["df"]` (normalized columns) |
| **4** | **Feature Builder** | `FeatureBuilderStage` | Generates deterministic document IDs & searchable text | `ctx["documents"]` |
| **5** | **Writer** | `WriterStage` | Generates embeddings and upserts documents to Qdrant | Vector store points, `ctx["written"]` |

---

## **🎯 Architectural Goal**

The ultimate objective of this layer is to build a high-fidelity, standardized semantic search index in Qdrant.

> ⚠️ **Important Boundary:** Runtime chatbot and RAG retrieval code must query the compiled vector store and its payload metadata. They must **never** read raw files (like `shops.csv`) or bypass the ingestion pipeline to guarantee consistent query/filtering performance.
