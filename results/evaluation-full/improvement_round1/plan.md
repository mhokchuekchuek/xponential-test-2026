# Evaluation Round 1 Improvement Plan

## Priority 1: Broad Time Retrieval Limit

- Problem: `MallAnswerAgent._retrieve_sources()` uses `default_k=5` for time-range queries, so broad time filters return only five matching records even when eleven shops match.
- Solution: Use `count_limit` for time-filtered non-count retrieval so broad business queries can return all matching shop sources.
- Files to modify:
  - `src/mall_chatbot/modules/agents/mall_answer/main.py`
  - `tests/integration/mall_chatbot/test_agent_hermetic.py`

## Priority 2: Preserve Expanded Business Evaluation

- Problem: Previous evaluation dataset only covered 3/12 rows and did not assert source counts.
- Solution: Keep full row-level dataset coverage and `expected_source_count` scoring.
- Files modified:
  - `configs/evaluation/mall_chatbot/cases.yaml`
  - `evaluation/loader.py`
  - `evaluation/usecases/mall_chatbot.py`

## Re-run Plan

```bash
.venv/bin/python scripts/run_eval.py mall_chatbot --in-process-live --output-dir results/evaluation-full/round2
.venv/bin/python -m pytest tests/integration/mall_chatbot/test_agent_hermetic.py tests/integration/mall_chatbot/test_eval.py tests/unit/evaluation/test_live_prompt_config.py -v
make test
.venv/bin/python -m pip check
```
