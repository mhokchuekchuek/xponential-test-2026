# Mall Chatbot Testing Rules

## Purpose

Mall-chatbot tests must prove grounded Retail RAG behavior through the real application
boundaries where feasible, while keeping external LLM, Qdrant, API, and Docker checks
opt-in by default.

## Required Coverage

- Unit-test deterministic planning, filter construction, answer-helper behavior, prompt
  wiring, provider selection, and pure tool logic.
- Use hermetic integration tests for API/usecase/repository/workflow/agent behavior with
  fake or in-memory providers.
- Keep evaluation datasets, rubrics, and result writing under `evaluation/**`,
  `configs/evaluation/**`, and `scripts/run_eval.py`; runtime code must not import them.
- Evaluation must request observable sources/steps when scoring behavior.
- Add or update evaluation cases before changing supported query behavior, no-answer
  handling, multi-turn memory, or deterministic source-attribute formatting.

## Live and Optional Checks

- External API evaluation (`make eval`) requires a running service and writes result
  artifacts.
- In-process live evaluation (`make eval-live`) can exercise the real LLM plus in-memory
  Qdrant and should be treated as opt-in/API-key-dependent.
- `make test-mall-chatbot-live` is the opt-in live API gate for real service validation.

## Required Verification

- Run `make test` before handoff for hermetic validation.
- Run `.venv/bin/python -m pip check` when dependency or provider wiring changes.
- Run live evaluation/API checks only when environment variables, services, and API-key
  access are intentionally available.

## Verification Checklist

- [ ] Category, mall/floor, shop-specific attribute, semantic, hybrid, time, count, and
  no-answer paths are covered by tests or evaluation cases.
- [ ] Multi-turn memory changes have a thread-scoped regression test.
- [ ] Runtime-to-evaluation import boundaries are checked.
- [ ] Evaluation failures persist artifacts and return non-zero status.
- [ ] Live checks are documented as opt-in, not required for every local run.
