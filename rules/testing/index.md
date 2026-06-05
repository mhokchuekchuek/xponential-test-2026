# Testing Rules

## Purpose

Testing must prove that the implementation satisfies the business requirement and does not only prove that code runs.

## Required Verification

- Unit-test reusable logic where possible.
- Add regression tests for bug fixes.
- Mock external services by default.
- Run available validators before handoff.
- If no validators exist yet, document manual checks and add the minimum test setup needed for the changed layer.

## Business Use-Case Rules

- `libs/` — see `libs/index.md`.
- `data-ingestion/` — see `data-ingestion/index.md`.
- `mall_chatbot/` — see `mall-chatbot/index.md`.
