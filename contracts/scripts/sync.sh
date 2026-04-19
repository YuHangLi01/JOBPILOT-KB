#!/usr/bin/env bash
# contracts/scripts/sync.sh
#
# 1. Starts the Python Agent (or uses a running instance at $PYTHON_AGENT_URL)
# 2. Fetches the OpenAPI spec from /openapi.json
# 3. Dumps it to contracts/openapi.yaml
# 4. Runs openapi-typescript to regenerate nodejs-gateway/src/generated.ts
#
# Usage:
#   bash contracts/scripts/sync.sh
#   PYTHON_AGENT_URL=http://my-agent:8000 bash contracts/scripts/sync.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
CONTRACTS_DIR="$REPO_ROOT/contracts"
GATEWAY_DIR="$REPO_ROOT/nodejs-gateway"

PYTHON_AGENT_URL="${PYTHON_AGENT_URL:-http://localhost:8000}"
OPENAPI_YAML="$CONTRACTS_DIR/openapi.yaml"
GENERATED_TS="$GATEWAY_DIR/src/generated.ts"

# ---------------------------------------------------------------------------
# Step 1 – Optionally start Python Agent in background
# ---------------------------------------------------------------------------
AGENT_PID=""
if ! curl -sf "$PYTHON_AGENT_URL/health" > /dev/null 2>&1; then
  echo "Starting python-agent temporarily..."
  (cd "$REPO_ROOT/python-agent" && uv run uvicorn app.main:app --port 8000 --no-access-log) &
  AGENT_PID=$!
  sleep 3  # wait for startup
  trap 'kill "$AGENT_PID" 2>/dev/null || true' EXIT
fi

# ---------------------------------------------------------------------------
# Step 2 – Fetch spec and write openapi.yaml
# ---------------------------------------------------------------------------
echo "Fetching OpenAPI spec from $PYTHON_AGENT_URL/openapi.json ..."
SPEC_JSON=$(curl -sf "$PYTHON_AGENT_URL/openapi.json")

echo "Converting JSON → YAML ..."
cd "$REPO_ROOT/python-agent"
echo "$SPEC_JSON" | uv run python -c "
import sys, json, yaml
spec = json.load(sys.stdin)
with open('$OPENAPI_YAML', 'w', encoding='utf-8') as f:
    yaml.dump(spec, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
print('openapi.yaml written to $OPENAPI_YAML')
"

# ---------------------------------------------------------------------------
# Step 3 – Generate TypeScript types
# ---------------------------------------------------------------------------
echo "Generating TypeScript types from OpenAPI spec..."
cd "$GATEWAY_DIR"
npx openapi-typescript "$OPENAPI_YAML" -o "$GENERATED_TS"
echo "Generated: $GENERATED_TS"

echo "Sync complete."
