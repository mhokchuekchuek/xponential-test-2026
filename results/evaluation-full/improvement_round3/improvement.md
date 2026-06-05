# Evaluation Improvement Round 3

## Result

| Suite | Passed | Failed | Total |
|---|---:|---:|---:|
| mall_chatbot strict full business eval | 21 | 3 | 24 |

Artifacts:

- `results/evaluation-full/round3/mall_chatbot_results.json`
- `results/evaluation-full/round3/mall_chatbot_summary.csv`

## Test Case Status

| Test Case | Category | Status | Evidence | Solution |
|---|---|---|---|---|
| `time_after_9pm` | Prompt + Code | Failed | Sources contained all 11 shops, but response said unavailable. | Do not rely on LLM for broad list/time answers; deterministically format source lists. |
| `time_open_at_2030` | Prompt + Code | Failed | Sources contained 11 shops, but response omitted `Kinokuniya`. | Deterministically enumerate every returned source. |
| `time_open_before_or_at_9am` | Prompt + Code | Failed | Sources contained `Starbucks` and `Gourmet Market`, but response omitted `Gourmet Market`. | Deterministically enumerate every returned source. |

## Fix Classification

| Fix Type | Needed? | Notes |
|---|---|---|
| Code | Yes | Add deterministic list formatting for multi-source list/time queries. |
| Evaluation | Already tightened in round 2 | `response_contains_all` exposed the incomplete answers. |
| Prompt | Already improved in round 2, but insufficient alone | Keep prompt wording, but code should enforce list completeness. |
