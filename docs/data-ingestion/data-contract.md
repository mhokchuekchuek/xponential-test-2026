# **📄 Data Ingestion Data Contract Guide**

This guide provides instructions and templates for defining stable, human-readable data contracts for new datasets being ingested into the Retail RAG system.

---

## **🎯 Reader Goal**

Use this guide when you need to introduce a new dataset to the ingestion pipeline. It explains how to establish a clear contract that bridges business requirements, raw files, stage parameters, and the final metadata indexing in the vector store.

---

## **🧠 Source of Truth**

This guide supports the design choices accepted in the Knowledge Layer:

| Source | Relevant Decision |
| :--- | :--- |
| `~/mhok-kn/knowledge/.../decisions.md` | **ADR-002**: Stage schemas must be configured declaratively via YAML config rather than hardcoded in Python modules. |
| `~/mhok-kn/knowledge/.../decisions.md` | **ADR-001**: Vector store metadata shapes must strictly match downstream query and filter requirements. |

---

## **📌 Role of a Data Contract**

In our Clean Architecture pipeline, a **Data Contract** is the single source of truth describing the expected input records, normalization rules, and final indexed document shape for a given dataset.

It ensures that:
1. **Business Requirements** (such as required fields and normalization rules) are explicitly mapped.
2. **Config Parameters** in `pipeline.yaml` (schemas, Stage args, and document ids) directly implement the contract.
3. **Retrieval Interfaces** can deterministically query and filter vector store metadata.

---

## **📋 How to Construct a New Contract**

When a new source file is introduced (e.g., `shops.csv`), you **MUST** create a dataset-specific contract page under `docs/data-ingestion/contracts/<dataset-name>.md` following this structure:

### **1. Input Schema & Constraints**
* Define raw field names, logical types (string, float, category), nullable behavior, and optional defaults.
* Cross-reference the source requirement file under `requirements/data-ingestion/`.

### **2. Validation & Quality Rules**
* Define fail-fast criteria (e.g., must contain a non-null natural key).
* Define non-destructive validation behavior (warnings vs. auto-corrections).

### **3. Normalization Rules**
* Specify canonical values, casing, string stripping, and categorical mappings.

### **4. Target Document Shape**
* Specify how the raw fields map to the vector payload.
* **Deterministic ID:** Which fields are hashed or combined to form a stable natural key.
* **Embedding text:** A text template indicating how fields are formatted and joined into the searchable content chunk.
* **Metadata properties:** Explicit key-value types indexed in Qdrant to support metadata filtering.

---

## **⚙️ Mapping Contract to Ingestion Configuration**

Do not hardcode dataset schemas or column transformations in Python stages. Instead, implement the contract declaratively inside `/config/pipeline.yaml`:

```yaml
# Example: Mapping a shop dataset contract to stage configurations
stages:
  - name: loader
    type: LoaderStage
    args:
      source_path: "@env DATA_PATH|/data/shops.csv"

  - name: validator
    type: ValidatorStage
    args:
      schema_key: "shop_schema" # Points to the contract schema defined in config

  - name: normalizer
    type: NormalizerStage
    args:
      schema_key: "shop_schema"
      casing_rules:
        shop_name: "title"
        city: "lower"

  - name: feature_builder
    type: FeatureBuilderStage
    args:
      id_fields: ["shop_id"] # Natural key fields from the contract
      embed_fields: ["shop_name", "category", "description"]
      embed_separator: " | "

  - name: writer
    type: WriterStage
    args:
      collection_name: "retail_shops"
```

---

## **🧾 Traceability**

Every active contract must maintain complete traceability:

```mermaid
graph LR
    Req[Requirements File] -->|Defines Schema & Rules| Contract[dataset.md Contract]
    Contract -->|Implemented Declaratively via| Yaml[pipeline.yaml Config]
    Yaml -->|Loaded and Enforced by| Code[Python Ingestor Stages]
```

* **Requirements Link:** Link directly to the upstream snapshot in `requirements/data-ingestion/`.
* **Testing:** Ensure integration tests in `tests/integration/ingestor/` assert that incoming records are verified against the config-defined schemas.
