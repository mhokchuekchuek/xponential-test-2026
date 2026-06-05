# Evaluation Improvement Round 4

## Result

| Suite | Passed | Failed | Total |
|---|---:|---:|---:|
| mall_chatbot strict full business eval | 24 | 0 | 24 |

Artifacts:

- `results/evaluation-full/round4/mall_chatbot_results.json`
- `results/evaluation-full/round4/mall_chatbot_summary.csv`

## Test Case Status

| Test Case Group | Category | Status | Solution |
|---|---|---|---|
| 12 row-level shop hour cases | Evaluation coverage | Passed | Full fixture now covers every row from `data/shops.csv`. |
| Category/mall/floor/hybrid/semantic/count/no-answer cases | Business coverage | Passed | Existing planner/tool behavior plus stricter evaluation covered query-space requirements. |
| Broad time cases | Code | Passed | Deterministic list formatting enumerates every source returned by time filters. |

## Fix Classification

| Fix Type | Applied? | Summary |
|---|---|---|
| Code | Yes | Broad exact filters use lookup/high limits; time/list answers are deterministically formatted from source metadata. |
| Evaluation | Yes | Dataset expanded to all 12 rows and full query-space coverage; added `expected_source_count` and strict `response_contains_all` expectations. |
| Prompt | Yes | Prompt files and fallback prompts now tell the model not to say unavailable when sources exist and to list all source shops for list questions. |
