# python-agent

**Monorepo overview (architecture, datasets, ingestion):** [../README.md](../README.md)

FastAPI AI backend for JobPilot — JD labelling, resume analysis, and skill-routing decisions.

## Stack

| Layer | Technology |
|-------|-----------|
| Runtime | Python 3.11 |
| Framework | FastAPI 0.111 |
| Validation | Pydantic v2 |
| Server | Uvicorn |
| Linter | Ruff |
| Type checker | mypy (strict) |
| Tests | pytest + httpx |

## Quick start

```bash
cd python-agent
cp .env.example .env
uv sync --extra dev
uv run uvicorn app.main:app --reload --port 8000
```

Open [http://localhost:8000/docs](http://localhost:8000/docs) for interactive API docs.

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `8000` | Uvicorn port |
| `LOG_LEVEL` | `info` | Log verbosity |

## API overview

### `GET /health`

```json
{ "status": "ok", "version": "0.1.0" }
```

### `/jd` — Job Description endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/jd/label` | Classify a JD into job_type / level / locale / channel |
| `POST` | `/jd/analyze` | Extract JD metadata (length, language, keywords) |

### `/resume` — Resume endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/resume/analyze` | Extract skills, experience, education from resume text |

### `/routing` — Routing decision engine

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/routing/decide` | Given JD (+ optional resume), return expected/forbidden skills |

## Testing

```bash
uv run pytest -v
```

## Linting & type checking

```bash
uv run ruff check app tests
uv run mypy app
```
