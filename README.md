# JobPilot — AI-powered job matching monorepo

[![Repository](https://img.shields.io/badge/GitHub-JOBPILOT--KB-blue)](https://github.com/YuHangLi01/JOBPILOT-KB)

End-to-end pipeline from **JD / interview dataset construction** (crawl → clean → LLM annotation → quality gates) to **vector knowledge bases** (Milvus) and **agent-facing APIs** (FastAPI + Express gateway). The remote repository is named `JOBPILOT-KB` for historical reasons; **this repo contains the full stack**, not only the knowledge-base package.

> **Non-commercial research use only.** Legal statement, source attribution, and dataset reproduction steps: [knowledge-base/DATASETS.md](knowledge-base/DATASETS.md).

---

## Table of contents

1. [Repository layout](#repository-layout)
2. [Architecture](#architecture)
3. [Components](#components)
4. [Data sources](#data-sources)
5. [Measured metrics](#measured-metrics)
6. [Quick start](#quick-start)
7. [CLIs and Make targets](#clis-and-make-targets)
8. [Milvus, ingestion, and retrieval](#milvus-ingestion-and-retrieval)
9. [Git LFS](#git-lfs)
10. [Development and pre-push checks](#development-and-pre-push-checks)
11. [Environment variables](#environment-variables)

---

## Repository layout

```
spider/   (clone as JOBPILOT-KB on GitHub)
├── knowledge-base/      # JD + interview pipelines; kb-ingest → Milvus
├── python-agent/        # FastAPI backend + hybrid retrieval (BGE-M3 + Milvus)
├── nodejs-gateway/      # Express gateway (e.g. Feishu webhooks → python-agent)
├── contracts/           # OpenAPI spec + TypeScript codegen + CI drift check
├── docker-compose.yml   # Milvus 2.4 + etcd + MinIO + optional kb-ingester profile
├── Makefile             # test / lint / ingest shortcuts
├── .gitattributes         # Git LFS pointer rules for large JSONL/PNGs
└── README.md            # This file (canonical project overview)
```

| Path | Role |
|------|------|
| [knowledge-base/](knowledge-base/) | Data engineering: crawl/clean, JD LLM labeling, interview structurization, `kb-ingest` into Milvus |
| [python-agent/](python-agent/) | Runtime API: JD label, resume analyze, routing; `app/retrieval/` hybrid search |
| [nodejs-gateway/](nodejs-gateway/) | Edge gateway, feature flags, HTTP client to python-agent |
| [contracts/](contracts/) | Single source of truth for API shapes; [sync.sh](contracts/scripts/sync.sh) |
| [.github/workflows/](.github/workflows/) | CI (e.g. contract drift) |

---

## Architecture

```mermaid
flowchart LR
  subgraph edge [Edge]
    Feishu[Feishu_Webhook]
    GW[nodejs_gateway_Express]
  end
  subgraph core [Core]
    PA[python_agent_FastAPI]
    RET[retrieval_HybridRetriever]
  end
  subgraph data [Data_plane]
    KB[knowledge_base_pipelines]
    MV[Milvus_standalone]
    ING[kb_ingester_Docker]
  end
  Feishu --> GW
  GW --> PA
  PA --> RET
  RET --> MV
  KB --> ING
  ING --> MV
```

- **Control plane:** Gateway forwards structured requests to FastAPI.
- **Data plane:** `knowledge-base` builds JSONL artifacts; `kb-ingest` (CLI or Docker `kb-ingester`) embeds and upserts into Milvus collections `jd_kb`, `interview_kb`, `user_kb`.

---

## Components

| Component | Stack | Main entry points | What it does |
|-----------|-------|-------------------|--------------|
| **knowledge-base** | Python 3.11+, Typer, Pydantic v2, Playwright (optional crawl), uv | `kb-build`, `kb-label`, `kb-interview`, `kb-ingest` ([pyproject scripts](knowledge-base/pyproject.toml)) | JD pipeline: raw → `CleanJD` → LLM labels + human CSV review → `jd_labeled.jsonl`. Interview pipeline: multi-source ingest → LLM structurize → quality filter → `interview_structured_filtered.jsonl`. Ingest: splitters + BGE-M3 + Milvus upsert. |
| **python-agent** | FastAPI, Uvicorn, optional `retrieval` extra (pymilvus, FlagEmbedding) | `uvicorn app.main:app` | HTTP APIs for labeling, resume analysis, routing; `search_jd_kb` / `search_interview_kb` / `search_user_kb` in [app/retrieval/](python-agent/app/retrieval/). |
| **nodejs-gateway** | Node 20+, Express, Jest | `npm start`, `npm test` | Webhook ingress, proxy to python-agent, tests with coverage. |
| **contracts** | OpenAPI 3, openapi-typescript | [contracts/scripts/sync.sh](contracts/scripts/sync.sh) | Regenerate TS types from python-agent OpenAPI; drift workflow in `.github/workflows`. |
| **Infrastructure** | Docker Compose | `docker-compose up` | [docker-compose.yml](docker-compose.yml): `etcd`, `minio`, `milvus` (19530), optional `kb-ingester` with `--profile ingest`. |

---

## Data sources

### Job descriptions (JD)

Primary **clean** dataset: [knowledge-base/data/clean/jd_clean.jsonl](knowledge-base/data/clean/jd_clean.jsonl) (500 rows). Per [knowledge-base/data/clean/jd_distribution_report.md](knowledge-base/data/clean/jd_distribution_report.md):

| Source | Rows (clean) | Notes |
|--------|--------------|--------|
| `itjobs` | 184 | Mixed zh/en in rows |
| `zhilian_2024` | 207 | Chinese |
| `zhilian_2025` | 57 | Chinese |
| `kaggle` | 52 | English job text |

Quality pipeline (high level): SimHash near-dedup (Hamming ≤ 3), length 200–2000 chars, PII stripping, category balance across `tech` / `product` / `design` / `ops` / `mgmt`. Details: [DATASETS.md](knowledge-base/DATASETS.md).

### Interviews (面经 P2.1-R)

- **Config:** [knowledge-base/configs/interview_sources.yaml](knowledge-base/configs/interview_sources.yaml) (GitHub Markdown repos, HuggingFace / Kaggle-style paths, synthetic caps).
- **Filtered structured output:** `knowledge-base/data/clean/interview_structured_filtered.jsonl` (one JSON object per line, schema `StructuredInterview` in [schema.py](knowledge-base/src/kb_builder/schema.py)).

### User resume samples (ingestion)

- **Path:** [knowledge-base/data/user_samples/](knowledge-base/data/user_samples/) — Markdown resumes for `user_kb` smoke content (fictional / redacted).

---

## Measured metrics

Figures below were **verified from workspace artifacts** (JSONL line counts + Python aggregation). Re-run after regenerating data.

### JD labeled dataset (P1.3)

| Metric | Value | Acceptance note |
|--------|-------|-----------------|
| Labeled rows | 500 | `jd_labeled.jsonl` line count |
| Human-reviewed | 293 | Per acceptance / DATASETS |
| Correction rate | 14.7% | Target under 20% |
| `campus` channel rows | 54 | Target ≥ 50 |
| `en` locale rows | 61 | Target ≥ 50 |
| junior + middle share | 76.8% | Target ≥ 30% |
| Each `job_type` count | all ≥ 92 | Target ≥ 60 |

### Interview structured (filtered)

| Metric | Value | How to verify |
|--------|-------|----------------|
| Records | **643** | Line count of `interview_structured_filtered.jsonl` |
| Distinct `company` values | **39** | Aggregation on `company` field |
| Mean turns per interview | **12.9** | `mean(len(turns))` |
| Mean `quality_score` | **0.695** | Mean of `quality_score` |
| Source split | `hf_qa` **496**, `github_md` **147** | Count by `source` |
| Stage coverage (`intro` + `project_deep_dive` + `tech_qa` in `stage_labels`) | **643 / 643 (100%)** | Schema validation |

Distribution charts and tables: [interview_distribution_report.md](knowledge-base/data/clean/interview_distribution_report.md).

### Automated tests (local `pytest` / Jest)

| Suite | Count | Command |
|-------|-------|---------|
| knowledge-base | **258** | `cd knowledge-base && uv run pytest --collect-only -q` |
| python-agent | **30** | `cd python-agent && uv run pytest --collect-only -q` |
| nodejs-gateway | **32** | `npm test` (Jest) |
| Retrieval smoke (no Milvus) | **20** (subset of kb count above) | `make smoke-test` |

**Aggregate:** 258 + 30 + 32 = **320** automated tests across three packages (the 20 retrieval smoke tests are included in the 258 knowledge-base tests).

### Vector chunks (approximate)

Chunk counts **depend on splitter settings and current JSONL**. Order-of-magnitude expectations documented in [DATASETS.md](knowledge-base/DATASETS.md) (P2.3): JD section-aware split (~1.5k chunks for 500 JDs), interviews ~1 header + merged turn groups per record (roughly **O(records × turns)**), user samples a few dozen chunks. After `kb-ingest rebuild-all`, inspect Milvus with `kb-ingest stats` or `make kb-stats`.

---

## Quick start

### Prerequisites

- Python **3.11+** and [uv](https://github.com/astral-sh/uv)
- Node.js **20+** and npm
- Docker / Docker Compose (for Milvus and optional ingester)
- [Git LFS](https://git-lfs.com/) (for cloning LFS-tracked JSONL/PNGs)

### Clone

```bash
git clone https://github.com/YuHangLi01/JOBPILOT-KB.git
cd JOBPILOT-KB
git lfs pull
```

---

## CLIs and Make targets

### Makefile ([Makefile](Makefile))

| Target | Purpose |
|--------|---------|
| `make test-all` | All Python + Node + KB tests |
| `make test-kb` / `test-py` / `test-node` | Per package |
| `make smoke-test` | Retrieval smoke tests only |
| `make contracts` | Regenerate OpenAPI → TS types |
| `make kb-rebuild-all` | Full Milvus rebuild (needs Milvus URI, see Makefile vars) |
| `make kb-stats` | Row counts per collection |
| `make docker-ingest` | `docker-compose --profile ingest up kb-ingester` |

### knowledge-base CLIs

```bash
cd knowledge-base
uv sync --extra dev --extra label --extra interview   # full dev + labeling + HF
uv sync --extra ingest                                 # + Milvus + FlagEmbedding + splitters

kb-build clean --input data/raw/ --output data/clean/jd_clean.jsonl --target-count 500
kb-label --help
kb-interview --help
kb-ingest rebuild-all --help
```

### python-agent

```bash
cd python-agent
uv sync --extra dev --extra retrieval
uv run uvicorn app.main:app --reload --port 8000
```

### nodejs-gateway

```bash
cd nodejs-gateway
npm install
npm test
```

---

## Milvus, ingestion, and retrieval

| Collection | Source artifact | Embedding | Notes |
|------------|-----------------|------------|-------|
| `jd_kb` | `data/labeled/jd_labeled.jsonl` | BAAI/bge-m3 dense (1024) + sparse | Section-aware JD split |
| `interview_kb` | `data/clean/interview_structured_filtered.jsonl` | same | Per-turn (+ header) chunks |
| `user_kb` | `data/user_samples/*.md` | same | Markdown header split |

- **Vector DB:** Milvus **2.4.6** standalone in Compose; port **19530**.
- **Hybrid search:** Dense ANN + sparse BM25-style vector, `RRFRanker(k=60)` or weighted ranker; dense-only fallback on hybrid failure — see [python-agent/app/retrieval/retriever.py](python-agent/app/retrieval/retriever.py).
- **Env:** `MILVUS_URI` (default `http://localhost:19530`), model `EMBED_MODEL` / `BAAI/bge-m3`.

---

## Git LFS

[.gitattributes](.gitattributes) tracks large artifacts under `knowledge-base/data/clean/*.jsonl`, `*.png`, and `knowledge-base/data/labeled/*.jsonl`. After clone:

```bash
git lfs install
git lfs pull
```

---

## Development and pre-push checks

```bash
make test-all
make lint-py    # optional: ruff + mypy on python-agent
make lint-node  # optional: eslint on gateway
```

Before pushing, confirm **no** `.env` or API keys are staged: `git status`, `git diff --cached`.

---

## Environment variables

Copy examples per service:

```bash
cp nodejs-gateway/.env.example nodejs-gateway/.env
cp python-agent/.env.example   python-agent/.env
cp knowledge-base/.env.example knowledge-base/.env
```

| Area | Typical variables |
|------|---------------------|
| LLM (label / structurize) | `LLM_API_KEY`, `LLM_BASE_URL` / `LLM_API_BASE_URL`, `LLM_MODEL` |
| Milvus / ingest | `MILVUS_URI`, `MILVUS_TOKEN` (if any) |
| Embeddings | `EMBED_MODEL` |

See each `.env.example` for authoritative names.

---

## License and attribution

Research prototype. Dataset sources and restrictions are documented in [knowledge-base/DATASETS.md](knowledge-base/DATASETS.md). Do not redistribute raw third-party data in violation of original licenses.

---

## Upstream

- **GitHub:** [https://github.com/YuHangLi01/JOBPILOT-KB](https://github.com/YuHangLi01/JOBPILOT-KB)
