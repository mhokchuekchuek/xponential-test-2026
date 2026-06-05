# Evaluation Improvement Round 1

## Result

| Suite | Passed | Failed | Total |
|---|---:|---:|---:|
| mall_chatbot full business eval | 22 | 2 | 24 |

Artifacts:

- `results/evaluation-full/round1/mall_chatbot_results.json`
- `results/evaluation-full/round1/mall_chatbot_summary.csv`

## Test Case Status

| Test Case | Category | Status | Evidence | Solution |
|---|---|---|---|---|
| `time_after_9pm` | Code | Failed | Retrieved 5/11 expected sources: `Gourmet Market`, `Starbucks`, `Kinokuniya`, `Apple Store`, `Sephora`; missing `Nike`, `Uniqlo`, `Zara`, `Adidas`, `Lush`, `H&M`. | Increase broad time retrieval limit so range-filtered queries can return all matching shop rows. |
| `time_open_at_2030` | Code | Failed | Retrieved 5/11 expected sources: `Gourmet Market`, `Starbucks`, `Kinokuniya`, `Adidas`, `Apple Store`; missing `Nike`, `Uniqlo`, `Zara`, `Sephora`, `Lush`, `H&M`. | Use a high retrieval limit for broad time-window queries instead of default `k=5`. |

## Fix Classification

| Fix Type | Needed? | Notes |
|---|---|---|
| Code | Yes | Agent retrieval limits are too small for broad time queries. |
| Evaluation | Yes | Round setup expanded dataset to 12 shop rows and added `expected_source_count` checks. |
| Prompt | No | Failures are missing retrieved sources, not answer wording. |
