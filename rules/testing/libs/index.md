# Libs Layer Testing Rules

## Business Requirement

Verify that reusable libs-layer code is correct, swappable, and safe to use before any business layer depends on it.

## Test Scope

For every libs capability:

- Test the base interface contract where practical.
- Test selector behavior for known providers, unknown providers, missing provider classes, and import failures.
- Test provider initialization with explicit configuration.
- Test error paths and ensure exceptions are not swallowed silently.
- Mock network, database, LLM, vector store, Redis, Langfuse, or other external services by default.

## Required Test Shape

```text
tests/
  libs/
    <capability>/
      test_<capability>_selector.py
      test_<provider>.py
```

## Validation Rules

- Do not require real external services for default test runs.
- Do not log secrets or full prompts/payloads in tests.
- Include at least one negative/error-path test for each selector or provider.
- If adapting code from any external source, add tests in this repo instead of assuming external behavior is already verified.

## First Slice

For the first libs reuse task, test:

1. Provider registry success path.
2. Unknown provider failure.
3. Missing provider class/import failure behavior.
