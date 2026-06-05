# Data Ingestion Config Rules

## What Config Means

Config is the single source of truth for stage order, stage args, module definitions, schema,
paths, hosts, collection names, and model names. Python code reads config; it does not
hardcode environment-specific values.

## Required Files

```text
config/manage.py
config/pipeline.yaml
config/module_config.yaml
```

## Config I/O

Input:

- yaml files under `config/`
- environment variables referenced with `@env VAR|default`

Output:

- resolved config dicts for pipeline stages, modules, and schemas
- no secrets printed or persisted

## Rules

- `manage.py` wraps `src.libs.configs` and `src.libs.configs.env_interp`.
- `pipeline.yaml` defines stage order, `enabled`, and per-stage args.
- `module_config.yaml` defines reusable modules and schemas.
- Dependencies are define-once/reference-by-name: modules are defined in
  `module_config.yaml` and referenced by `pipeline.yaml`.
- `schemas.<name>` maps columns to logical types; do not duplicate the same schema in code.
- Use `@env VAR|default` for paths, service hosts, ports, proxy URLs, and model names that
  differ between local and Docker runs.
- Never hardcode secrets, API keys, absolute user-machine paths, or production endpoints.

## Required Config Shape

```yaml
pipeline:
  stages:
    - name: loader
      enabled: true
      args:
        provider: <source_provider>
        path: "@env INGEST_INPUT_PATH|data/input.csv"

modules:
  <module_name>:
    provider: <provider_name>
    args:
      <setting>: "@env SETTING_NAME|default"

schemas:
  <record_schema>:
    fields:
      <field_name>:
        type: <logical_type>
        required: true|false
```

## Must Not

- Do not make stage order implicit in Python.
- Do not store column schemas in `types.py` or `entities.py`.
- Do not read environment variables directly inside stage business logic.
- Do not put secrets in yaml, tests, logs, or sample config.
