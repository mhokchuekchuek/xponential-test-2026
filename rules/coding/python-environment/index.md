# Python Environment Coding Rules

## Environment Tooling

- Prefer `uv venv` for new project Python virtual environments; if the repo already
  provides a checked-in Makefile target that creates `.venv`, use that target for
  consistency.
- Use the project-local virtual environment for all Python commands.
- Do not rely on a globally installed Python package when the project needs that dependency.

## Dependency File

- Use `requirements.txt` as the dependency source for this project.
- Pin every dependency to a specific version, for example `package==1.2.3`.
- Avoid broad ranges such as `package>=1.0.0` unless there is an explicit compatibility reason.
- Keep runtime and development dependencies explicit in `requirements.txt` until the project adopts a separate dependency file.

## Installation

Use:

```bash
uv venv
uv pip install -r requirements.txt
```

Or use the repo-provided setup target when present:

```bash
make setup
```

## Update Rules

- When adding a Python dependency, add it to `requirements.txt` with a specific version.
- When changing a dependency version, verify tests and validators before handoff.
- Do not commit virtual environment directories.
