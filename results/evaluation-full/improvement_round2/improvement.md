# Evaluation Improvement Round 2

## Result

| Suite | Passed | Failed | Total |
|---|---:|---:|---:|
| mall_chatbot full business eval | 24 | 0 | 24 |

Artifacts:

- `results/evaluation-full/round2/mall_chatbot_results.json`
- `results/evaluation-full/round2/mall_chatbot_summary.csv`

## Manual Review Finding

Although deterministic source checks passed, manual review found two answer-completeness gaps:

| Test Case | Category | Status | Evidence | Solution |
|---|---|---|---|---|
| `time_after_9pm` | Prompt + Evaluation | Needs stricter check | Sources contained all 11 expected shops, but response said the information was unavailable. | Add strict `response_contains_all` expectations and make prompts say not to answer unavailable when sources exist. |
| `time_open_before_or_at_9am` | Prompt + Evaluation | Needs stricter check | Sources contained `Starbucks` and `Gourmet Market`, but response only mentioned Starbucks. | Add strict `response_contains_all` expectations for list-style queries and prompt the model to list every provided source shop. |

## Fix Classification

| Fix Type | Needed? | Notes |
|---|---|---|
| Code | Already fixed in round 1 | Broad time retrieval now returns all matching sources. |
| Evaluation | Yes | Add `response_contains_all` to broad/list cases so source-only success cannot mask incomplete answers. |
| Prompt | Yes | Clarify that if sources are present, the answer must not say unavailable, and list-style queries must include every `shop_name`. |
