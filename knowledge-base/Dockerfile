FROM python:3.11-slim

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

# Copy dependency files first for layer caching
COPY pyproject.toml uv.lock* ./
COPY src/ ./src/

# Install all extras needed for ingest (including FlagEmbedding/torch)
RUN uv sync --extra label --extra interview --extra ingest --no-dev

# Copy data directory structure (actual data mounted at runtime via volume)
RUN mkdir -p data/labeled data/clean data/user_samples

# Ensure kb-ingest CLI is on PATH
ENV PATH="/app/.venv/bin:$PATH"

# Default command — override with docker-compose command field
CMD ["kb-ingest", "rebuild-all"]
