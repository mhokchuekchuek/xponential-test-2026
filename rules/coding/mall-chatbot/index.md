# Mall Chatbot Coding Rules

## Scope

Use these rules for `src/mall_chatbot/**`, mall-chatbot prompt files, API wiring,
workflow orchestration, and runtime tool code.

## Runtime Boundaries

- Runtime code must retrieve shop context through injected `BaseVectorStore` providers;
  it must not read `data/shops.csv` or evaluation fixtures at request time.
- Agent and tool code must use `BaseLLM`, `BaseVectorStore`, prompt manager, config, and
  logger abstractions through dependency injection.
- Provider SDK calls belong in reusable `src/libs/**` providers, not in mall-chatbot
  agents, workflows, or tools.
- Request, user, and thread state must be passed through request/workflow context; do not
  store mutable request state on singleton agents or tools.

## Planning, Prompts, and Tools

- Natural-language filter planning must stay in deterministic application code or a
  validated fixed slot schema; prompts must not contain raw Qdrant API/filter syntax.
- Prompt templates belong under `src/mall_chatbot/prompts/` and should be loaded through
  the configured prompt manager when prompt management is enabled.
- Count and single-source attribute answers should use deterministic tool/source metadata
  when practical instead of relying on the LLM to invent counts or attributes.
- No-answer branches must return an explicit unavailable/no-data response when retrieved
  context is empty or insufficient.

## API and Memory

- Keep `/chat` request/response contracts in `src/mall_chatbot/api/schemas/` and route
  behavior in `src/mall_chatbot/api/routes/`.
- Preserve optional source/step observability for validation; do not move evaluation
  scoring into runtime code.
- Checkpointer providers must be selected through the repository/dependency layer. Do not
  assume process-local memory when runtime config selects a durable provider.

## Verification Checklist

- [ ] No request-time CSV or evaluation fixture reads in `src/mall_chatbot/**`.
- [ ] No provider SDK imports in agents, workflows, or tools.
- [ ] Prompts contain grounding instructions, not vector-store API syntax.
- [ ] Runtime code does not import `evaluation/**`.
- [ ] Thread/request state is scoped through workflow inputs or checkpointer context.
