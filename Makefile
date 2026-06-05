# Makefile for xponential-test-2026 (Retail RAG / data ingestion)
#
# Targets wrap the real entrypoints in this repo:
#   - scripts/ingest.py        -> ingestion pipeline
#   - scripts/run_eval.py      -> evaluation harness
#   - src.mall_chatbot.api.app -> FastAPI app
#   - docker-compose.yml       -> qdrant + litellm + app
#
# Default test run is hermetic (no containers/network/keys). The live
# integration test is opt-in and needs `make up` first.

# ── config ───────────────────────────────────────────────────────────
PY ?= .venv/bin/python
PIP ?= $(PY) -m pip
COMPOSE ?= docker compose

SHOPS_CSV ?= data/shops.csv
APP_HOST ?= 0.0.0.0
APP_PORT ?= 8000
UI_HOST ?= 0.0.0.0
UI_PORT ?= 8501
MALL_CHATBOT_API_URL ?= http://localhost:$(APP_PORT)

# Live integration env (override on the CLI as needed).
QDRANT_HOST ?= localhost
QDRANT_PORT ?= 6333
LITELLM_PROXY_URL ?= http://localhost:4000

.DEFAULT_GOAL := help

# ── help ─────────────────────────────────────────────────────────────
.PHONY: help
help: ## Show this help
	@grep -hE '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'

# ── setup ────────────────────────────────────────────────────────────
.PHONY: venv
venv: ## Create the .venv virtualenv if missing
	@test -x $(PY) || python3 -m venv .venv
	@echo "venv ready: $(PY)"

.PHONY: install
install: venv ## Install Python dependencies into .venv
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

.PHONY: env
env: ## Create .env from .env.example if missing
	@test -f .env || (cp .env.example .env && echo "Created .env from .env.example — fill in OPENAI_API_KEY")
	@test -f .env && echo ".env present"

# ── run ──────────────────────────────────────────────────────────────
.PHONY: ingest
ingest: ## Run the ingestion pipeline (SHOPS_CSV overridable)
	SHOPS_CSV=$(SHOPS_CSV) $(PY) -m scripts.ingest

.PHONY: serve
serve: ## Run the FastAPI app locally
	$(PY) -m uvicorn src.mall_chatbot.api.app:app --host $(APP_HOST) --port $(APP_PORT) --reload

.PHONY: ui
ui: ## Run the Streamlit chat UI (needs `make serve` for the API)
	MALL_CHATBOT_API_URL=$(MALL_CHATBOT_API_URL) \
		$(PY) -m streamlit run src/mall_chatbot/ui/app.py \
		--server.address $(UI_HOST) --server.port $(UI_PORT)

.PHONY: eval
eval: ## Run the mall_chatbot evaluation harness (external API mode)
	$(PY) scripts/run_eval.py mall_chatbot

.PHONY: eval-live
eval-live: ## Run evaluation in in-process live mode (real LLM + in-memory Qdrant)
	$(PY) scripts/run_eval.py mall_chatbot --in-process-live

# ── test ─────────────────────────────────────────────────────────────
.PHONY: test
test: ## Run the default suite (hermetic; no containers/network/keys)
	$(PY) -m pytest tests

.PHONY: test-unit
test-unit: ## Run only pure unit tests (tests/unit)
	$(PY) -m pytest tests/unit

.PHONY: test-integration
test-integration: ## Run hermetic integration tests (tests/integration; live tests skip without env flag)
	$(PY) -m pytest tests/integration

.PHONY: test-live
test-live: ## Run the opt-in live ingestion integration (needs `make up`)
	RUN_INGESTOR_LIVE_INTEGRATION=1 \
		QDRANT_HOST=$(QDRANT_HOST) QDRANT_PORT=$(QDRANT_PORT) \
		LITELLM_PROXY_URL=$(LITELLM_PROXY_URL) \
		$(PY) -m pytest tests/integration/ingestor/test_pipeline_live.py -v

.PHONY: test-mall-chatbot-live
test-mall-chatbot-live: ## Run the opt-in live mall chatbot integration (needs API key)
	RUN_MALL_CHATBOT_LIVE_INTEGRATION=1 \
		QDRANT_HOST=$(QDRANT_HOST) QDRANT_PORT=$(QDRANT_PORT) \
		LITELLM_PROXY_URL=$(LITELLM_PROXY_URL) \
		$(PY) -m pytest tests/integration/mall_chatbot/test_api.py -v

# ── docker ───────────────────────────────────────────────────────────
.PHONY: up
up: ## Start qdrant + litellm containers (detached)
	$(COMPOSE) up -d qdrant litellm

.PHONY: up-all
up-all: ## Start the full stack (qdrant + litellm + app)
	$(COMPOSE) up -d

.PHONY: down
down: ## Stop and remove containers
	$(COMPOSE) down

.PHONY: ps
ps: ## Show compose container status
	$(COMPOSE) ps

.PHONY: logs
logs: ## Tail logs for all compose services
	$(COMPOSE) logs -f

# ── housekeeping ─────────────────────────────────────────────────────
.PHONY: clean
clean: ## Remove Python and pytest caches
	find . -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache
	@echo "cleaned caches"
