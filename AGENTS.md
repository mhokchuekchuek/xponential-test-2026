# xponential-test-2026

<!-- work-management-skill:start -->
## Work Management

Use personal Droid skills for mhok work:

- `work-management-skill` — route/init/doctor.
- `work-planning-skill` — plans, tasks, Human Work Surface catch-up, LLM Execution Surface autonomy, issues, research, improvements, and reflections.
- `work-clickup-skill` — ClickUp Work Layer, workspace/list resolution, two-surface body format, metadata mirror.
- Obsidian vault knowledge — read-only legacy prior context in `~/Documents/my-second-brain/my-work-workspace/mhokchuekchuek/{workspace}/{project}/knowledge/**`; read this first before other context sources.
- `mhok-research-layer` — source-backed repo reading, large-doc task splitting, evidence packs, cross-repo handoffs, and durable reports in `~/mhok-kn/research/{workspace}/{project}/`.
- `mhok-knowledge-layer` — validated LLM memory, source maps, contracts, freshness, confidence, reflection, and durable records in `~/mhok-kn/knowledge/{workspace}/{project}/`.
- `mhok-documentation-layer` — human-readable docs/wiki/onboarding/runbooks generated from Knowledge Layer records.
- `work-knowledge-skill` — Factory Wiki / standalone-KB output governance and publishing.
- `work-governance-skill` — requirement, research/ADR, rules, memory, and subagent gates.
- `subagent-orchestration` — scoped subagent role planning for broad analysis or validation.
- `work-sync-skill` — `.mhok` cache, exports, backups, sync, and doctor checks.
- `background-worker` — dispatch long-running work-* tasks as non-blocking `droid exec` jobs.

Workspace: `mhok-personal-doing`
Project: `xponential-test-2026`

Requirements Layer:

1. Read repo-local `requirements/` before implementation; it is the local snapshot of business requirements.
2. Treat ClickUp as the source of truth for business requirements and refresh local requirements when missing, stale, or materially changed.
3. If work refines or changes business requirements, update ClickUp first, then mirror the accepted requirement change in `requirements/`.
4. Do not repeatedly query ClickUp when a fresh local requirements snapshot already covers the task.

Artifact Layer Boundaries:

1. Requirements = task/business snapshots: goal, scope, constraints, and success criteria.
2. Knowledge/ADR = durable LLM-readable source of truth for accepted decisions and reusable facts.
3. Docs = human-readable synthesis from Knowledge/ADR for onboarding, architecture, and reference.
4. Rules = operational checklists and implementation constraints only; they may link to docs/ADR but must not duplicate requirements, data contracts, architecture rationale, or task logs.
5. For new/initial work, create only minimal code/test guardrails before implementation; after code/tests pass, summarize what was proven, then update Knowledge/ADR (if reusable), docs, and rules.
6. For mature repo areas, read and follow existing docs/rules before implementation; update them only when validation proves a reusable change.
7. Before creating or updating any artifact, classify the target layer. If the layer is unclear, stop and ask.

Mandatory prior-context lookup before source reading, implementation, or rule creation:

1. Check Obsidian vault knowledge in `~/Documents/my-second-brain/my-work-workspace/mhokchuekchuek/mhok-personal-doing/xponential-test-2026/knowledge/**` first, especially `readme.md`, `knowledge/research/**`, and `knowledge/docs/**`.
2. Check `.mhok` cache / ClickUp Work Layer context for active tasks, plans, attempts, and reflections.
3. Check existing Knowledge Layer records in `~/mhok-kn/knowledge/mhok-personal-doing/xponential-test-2026/`.
4. Check existing Research Layer reports in `~/mhok-kn/research/mhok-personal-doing/xponential-test-2026/`.
5. Read `manifest.yaml`, `source-map.md`, `contracts.md`, `freshness.md`, and relevant records/reports before source rereads.
6. Use fresh existing knowledge when available; only reread source repos or create new research when knowledge is missing, stale, or has explicit gaps.
7. If broad source reading is needed, load `mhok-research-layer` before reading source; promote stable findings through `mhok-knowledge-layer`.

Mandatory planning phase before implementation or task execution:

1. Load `work-planning-skill` for non-trivial plans/tasks before implementation, task spawning, research retrieval, subagent dispatch, or background-worker dispatch.
2. Run its Planning Intelligence Pass first and record `## Planning Intelligence` in the LLM Execution Surface.
3. Planning Intelligence must estimate scope, prior research to retrieve, research retrieval budget, task graph summary, subagent estimate, background-worker estimate, execution mode, and validation gates.
4. Build a task dependency graph/DAG before implementation; execute dependency-free leaf tasks first and never execute parent tasks directly.
5. If the graph shows broad parallel work, load `subagent-orchestration`; if it shows slow non-interactive work, load `background-worker`; if it shows requirement/ADR/rules gates, load `work-governance-skill`.
6. Do not start implementation until the planning phase is complete, unless the user explicitly approves skipping it.

Mandatory business usecase fitness before using a reference repo or judging existing implementation:

1. Business use cases are the primary decision anchor: capture persona/user, workflow, outcome, success criteria, constraints, and non-goals before deciding architecture, stack, agent design, docs, or deck claims.
2. Reference repos and existing implementation are evidence sources only; do not treat "repo X does this" or "this was already built" as sufficient rationale.
3. When the user says to follow another repo or asks whether the current repo is reasonable, load `mhok-research-layer` and produce a neutral fit matrix before implementation:
   `Item | Business need | Target evidence | Reference evidence | Use/Adapt/Do not use/Gap | Why | Risk | Validation`.
4. Do not inherit dependencies, infrastructure, models, frameworks, or agent architecture from a reference repo unless the business use case needs it, the target repo already declares it, an ADR/plan justifies it, or the user explicitly approves it.
5. Include the strongest known reason against the recommendation and mark missing evidence as `Gap/Ask`, not a guess.
6. For docs/deck claims such as "aligned with <repo>", keep a source-backed link to the fit matrix.

Mandatory gate before implementing code, tests, or docs:

1. Capture the business requirement first: goal, scope, non-goals, constraints, success criteria, and affected systems.
2. Classify the target area as mature or new/initial.
3. Mature area: read existing `docs/` and `rules/` before implementation.
4. New/initial area: create only minimal code/test guardrails before implementation; defer full docs/rules until after code/tests pass.
5. For code, check `rules/coding/**`; for tests, check `rules/testing/**`; for docs/wiki, check documentation/wiki rules before writing.
6. Do not start implementation until the planning phase, requirement, validation plan, and required guardrails/rules are explicit, unless the user explicitly approves skipping the gate.

Mandatory completion write-back after task execution:

1. Update the Work Layer task with validation evidence, attempt log, and reflection before marking work complete.
2. Write Research Layer evidence/reports when the task performed new source-backed investigation or resolved a knowledge gap.
3. Promote reusable, validated findings to the Knowledge Layer with source-map/freshness updates when they should help future agents.
4. Do not duplicate one-off execution logs into Knowledge Layer; keep episodic details in the Work Layer.

Do not copy full skill content into this file. Load the focused skill when the task matches its responsibility.

These are skills: activate with the `Skill` tool or `/<skill-name>`. Never call a skill as a `Task` subagent — only configured droids under `.factory/droids/` or `~/.factory/droids/` are valid `subagent_type` values.
<!-- work-management-skill:end -->
