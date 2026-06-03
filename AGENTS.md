# xponential-test-2026

<!-- work-management-skill:start -->
## Work Management

Use personal Droid skills for mhok work:

- `work-management-skill` — route/init/doctor.
- `work-planning-skill` — plans, tasks, Human Work Surface catch-up, LLM Execution Surface autonomy, issues, research, improvements, and reflections.
- `work-clickup-skill` — ClickUp Work Layer, workspace/list resolution, two-surface body format, metadata mirror.
- `mhok-research-layer` — source-backed repo reading, large-doc task splitting, evidence packs, and cross-repo handoffs.
- `mhok-knowledge-layer` — validated LLM memory, source maps, contracts, freshness, confidence, and reflection.
- `mhok-documentation-layer` — human-readable docs/wiki/onboarding/runbooks generated from Knowledge Layer records.
- `work-knowledge-skill` — Factory Wiki Knowledge Layer and durable knowledge promotion.
- `work-governance-skill` — requirement, research/ADR, rules, memory, and subagent gates.
- `subagent-orchestration` — scoped subagent role planning for broad analysis or validation.
- `work-sync-skill` — `.mhok` cache, exports, backups, sync, and doctor checks.
- `background-worker` — dispatch long-running work-* tasks as non-blocking `droid exec` jobs.

Workspace: `mhok-personal-doing`
Project: `xponential-test-2026`

Mandatory prior-context lookup before source reading, implementation, or rule creation:

1. Check existing Knowledge Layer records in `~/mhok-kn/knowledge/mhok-personal-doing/xponential-test-2026/`.
2. Check existing Research Layer reports in `~/mhok-kn/research/mhok-personal-doing/xponential-test-2026/`.
3. Read `manifest.yaml`, `source-map.md`, `contracts.md`, `freshness.md`, and relevant records/reports first.
4. Use fresh existing knowledge when available; only reread source repos or create new research when knowledge is missing, stale, or has explicit gaps.
5. If broad source reading is needed, load `mhok-research-layer` before reading source; promote stable findings through `mhok-knowledge-layer`.

Mandatory gate before implementing code, tests, or docs:

1. Capture the business requirement first: goal, scope, non-goals, constraints, success criteria, and affected systems.
2. Create or update relevant repo-local rules under `rules/` before implementation.
3. For code, check `rules/coding/**`; for tests, check `rules/testing/**`; for docs/wiki, check documentation/wiki rules before writing.
4. Do not start implementation until the requirement and applicable rules are explicit, unless the user explicitly approves skipping the gate.

Do not copy full skill content into this file. Load the focused skill when the task matches its responsibility.

These are skills: activate with the `Skill` tool or `/<skill-name>`. Never call a skill as a `Task` subagent — only configured droids under `.factory/droids/` or `~/.factory/droids/` are valid `subagent_type` values.
<!-- work-management-skill:end -->
