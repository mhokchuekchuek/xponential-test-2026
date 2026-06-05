# Evaluation Round 3 Improvement Plan

## Priority 1: Deterministic List Answers

- Problem: Even with complete sources and clearer prompts, the LLM can omit records or incorrectly say unavailable for broad list/time questions.
- Solution: For multi-source list/time queries, format the answer deterministically from normalized source metadata instead of asking the LLM to enumerate.
- Files to modify:
  - `src/mall_chatbot/modules/agents/mall_answer/main.py`
  - `tests/integration/mall_chatbot/test_agent_hermetic.py`

## Re-run Plan

```bash
.venv/bin/python scripts/run_eval.py mall_chatbot --in-process-live --output-dir results/evaluation-full/round4
.venv/bin/python -m pytest tests/integration/mall_chatbot/test_agent_hermetic.py tests/integration/mall_chatbot/test_eval.py tests/unit/evaluation/test_live_prompt_config.py tests/unit/mall_chatbot/test_query_plan.py -v
```
