# Evaluation Round 2 Improvement Plan

## Priority 1: Tighten Answer-Completeness Checks

- Problem: Source-level checks passed even when final answer text omitted expected shops or said unavailable.
- Solution: Add `response_contains_all` expectations for list-style business queries.
- Files modified:
  - `configs/evaluation/mall_chatbot/cases.yaml`

## Priority 2: Prompt List Completeness

- Problem: The LLM can produce incomplete list answers even when all sources are provided.
- Solution: Update system/user prompts to require answering from provided sources and listing every matching `shop_name` for list queries.
- Files modified:
  - `src/mall_chatbot/prompts/mall_answer_system.txt`
  - `src/mall_chatbot/prompts/mall_answer_user.txt`
  - `src/mall_chatbot/modules/agents/mall_answer/main.py`

## Re-run Plan

```bash
.venv/bin/python scripts/run_eval.py mall_chatbot --in-process-live --output-dir results/evaluation-full/round3
.venv/bin/python -m pytest tests/integration/mall_chatbot/test_agent_hermetic.py tests/integration/mall_chatbot/test_eval.py tests/unit/evaluation/test_live_prompt_config.py tests/unit/mall_chatbot/test_query_plan.py -v
```
