# Coding Rules

## Core Principles

- Prefer simple, readable implementations over clever abstractions.
- Match existing project structure, naming, formatting, and dependency patterns.
- Do not introduce new libraries unless the project already uses them or there is a clear need.
- Keep changes focused on the requested task; avoid unrelated refactors.
- Treat untracked files as user-owned work and never delete or overwrite them without explicit permission.

## Code Quality

- Write clear, maintainable code with small functions and explicit data flow.
- Add comments only when they explain non-obvious intent or constraints.
- Preserve type safety and avoid suppressing errors unless justified.
- Handle failures explicitly and avoid swallowing exceptions silently.
- Do not log secrets, credentials, tokens, personal data, or sensitive business data.

## Testing and Validation

- Before finishing code changes, run the relevant validators available in the repo.
- Prefer fast scoped checks during iteration, then run the required final checks before handoff.
- Do not report work as complete while tests, linting, type checks, or required builds are failing.
- If validators are unavailable, document what was checked manually.

## Git and Delivery

- Review diffs before committing or handing off changes.
- Use clear, conventional commit messages when committing.
- Do not push, clean, or perform destructive git operations unless explicitly requested.
