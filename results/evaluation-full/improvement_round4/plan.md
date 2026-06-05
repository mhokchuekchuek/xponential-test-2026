# Evaluation Round 4 Completion Plan

## Status

Round 4 passed all strict full-business cases. No additional functional fixes are required for the current business query catalog.

## Final Validation Plan

```bash
.venv/bin/python -m pytest tests/integration/mall_chatbot/test_agent_hermetic.py tests/integration/mall_chatbot/test_eval.py tests/unit/evaluation/test_live_prompt_config.py tests/unit/mall_chatbot/test_query_plan.py -v
make test
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m pip check
```

## Remaining Optional Work

- Add a separate live external-API eval round if a long-running API server is intentionally started.
- Keep cross-midnight coverage in tests; the full 12-row business dataset itself has no overnight row.
