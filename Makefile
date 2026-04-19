# Root Makefile — JobPilot monorepo
# Requires: make, uv (Python), npm (Node.js), bash (Git Bash / WSL on Windows)

.PHONY: contracts test-py test-node test-kb test-all lint-py lint-node \
        kb-ingest-jd kb-ingest-interviews kb-ingest-users kb-rebuild-all kb-stats \
        smoke-test help

help:
	@echo "Available targets:"
	@echo "  contracts          — Regenerate OpenAPI spec + TypeScript types from python-agent"
	@echo "  test-py            — Run python-agent pytest suite"
	@echo "  test-node          — Run nodejs-gateway Jest suite"
	@echo "  test-kb            — Run knowledge-base pytest suite (includes smoke tests)"
	@echo "  test-all           — Run all test suites"
	@echo "  smoke-test         — Run retrieval smoke tests only"
	@echo "  lint-py            — ruff + mypy on python-agent"
	@echo "  lint-node          — eslint on nodejs-gateway"
	@echo ""
	@echo "Knowledge-base ingestion (requires Milvus running):"
	@echo "  kb-ingest-jd       — Ingest JD records into jd_kb"
	@echo "  kb-ingest-ivs      — Ingest interview records into interview_kb"
	@echo "  kb-ingest-users    — Ingest user resumes into user_kb"
	@echo "  kb-rebuild-all     — Drop + rebuild all three Milvus collections"
	@echo "  kb-stats           — Print entity counts for all collections"
	@echo ""
	@echo "Docker-based ingestion:"
	@echo "  docker-ingest      — Run kb-ingester via docker-compose (ingest profile)"

contracts:
	cd contracts && bash scripts/sync.sh

test-py:
	cd python-agent && uv run pytest

test-node:
	cd nodejs-gateway && npm test

test-kb:
	cd knowledge-base && uv run pytest

test-all: test-py test-node test-kb

lint-py:
	cd python-agent && uv run ruff check app tests && uv run mypy app

lint-node:
	cd nodejs-gateway && npm run lint

# ---------------------------------------------------------------------------
# Smoke tests
# ---------------------------------------------------------------------------

smoke-test:
	cd knowledge-base && uv run pytest tests/retrieval_smoke_test.py -v

# ---------------------------------------------------------------------------
# Knowledge-base ingestion (requires Milvus at MILVUS_URI)
# ---------------------------------------------------------------------------

MILVUS_URI ?= http://localhost:19530
KB_JD_PATH ?= knowledge-base/data/labeled/jd_labeled.jsonl
KB_IV_PATH  ?= knowledge-base/data/clean/interview_structured_filtered.jsonl
KB_USER_DIR ?= knowledge-base/data/user_samples

kb-ingest-jd:
	cd knowledge-base && uv run --extra ingest kb-ingest ingest-jd \
	  --jd-path $(KB_JD_PATH) --milvus-uri $(MILVUS_URI)

kb-ingest-ivs:
	cd knowledge-base && uv run --extra ingest kb-ingest ingest-interviews \
	  --interview-path $(KB_IV_PATH) --milvus-uri $(MILVUS_URI)

kb-ingest-users:
	cd knowledge-base && uv run --extra ingest kb-ingest ingest-users \
	  --user-dir $(KB_USER_DIR) --milvus-uri $(MILVUS_URI)

kb-rebuild-all:
	cd knowledge-base && uv run --extra ingest kb-ingest rebuild-all \
	  --jd-path $(KB_JD_PATH) --interview-path $(KB_IV_PATH) --user-dir $(KB_USER_DIR) \
	  --milvus-uri $(MILVUS_URI)

kb-stats:
	cd knowledge-base && uv run --extra ingest kb-ingest stats --milvus-uri $(MILVUS_URI)

# ---------------------------------------------------------------------------
# Docker-based ingestion
# ---------------------------------------------------------------------------

docker-ingest:
	docker-compose --profile ingest up kb-ingester
