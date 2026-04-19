#!/usr/bin/env bash
# run_full_pipeline_local.sh
# Full local JD dataset pipeline (P1.2-R)
#
# Usage:
#   bash scripts/run_full_pipeline_local.sh [--dry-run]
#
# Steps:
#   1. Ingest all 3 local sources -> data/raw/*.jsonl
#   2. Clean raw JSONL -> data/clean/jd_clean_full.jsonl
#   3. Sample 500 stratified records -> data/clean/jd_clean.jsonl
#   4. Analyze -> jd_distribution_report.md + jd_distribution.png
#   5. Validate final count (500-600)

set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$(pwd)"

DRY_RUN=false
if [[ "${1:-}" == "--dry-run" ]]; then
    DRY_RUN=true
    echo "[DRY-RUN] Commands will be echoed but not executed."
fi

run() {
    if $DRY_RUN; then
        echo "[CMD] $*"
    else
        echo "[RUN] $*"
        "$@"
    fi
}

echo "============================================================"
echo " JobPilot JD Dataset — Local Pipeline"
echo " Working dir: $ROOT"
echo " Date: $(date)"
echo "============================================================"

# Step 1: Ingest
echo ""
echo "[STEP 1] Ingesting all local datasets..."
run uv run kb-build ingest --source all --output-dir data/raw

# Step 2: Clean
echo ""
echo "[STEP 2] Cleaning raw JSONL..."
run uv run kb-build clean \
    --input data/raw \
    --output data/clean/jd_clean_full.jsonl \
    --target-count 500

# Step 3: Sample
echo ""
echo "[STEP 3] Stratified sampling (target: 500 records)..."
run uv run kb-build sample \
    --input data/clean/jd_clean_full.jsonl \
    --output data/clean/jd_clean.jsonl \
    --config configs/field_mapping.yaml

# Step 4: Analyze
echo ""
echo "[STEP 4] Analyzing distribution..."
run uv run kb-build analyze --input data/clean/jd_clean.jsonl

# Step 5: Validate
echo ""
echo "[STEP 5] Validating final output..."
if $DRY_RUN; then
    echo "[DRY-RUN] Skipping validation."
else
    COUNT=$(uv run python -c "
import json
from pathlib import Path
lines = Path('data/clean/jd_clean.jsonl').read_text(encoding='utf-8').splitlines()
lines = [l for l in lines if l.strip()]
print(len(lines))
")
    echo "Final record count: $COUNT"
    if [ "$COUNT" -ge 500 ] && [ "$COUNT" -le 600 ]; then
        echo "[PASS] Record count $COUNT is within 500-600 target range."
    else
        echo "[FAIL] Record count $COUNT is outside 500-600 target range!" >&2
        exit 1
    fi

    echo ""
    echo "Output files:"
    ls -lh data/clean/jd_clean.jsonl \
            data/clean/jd_clean_full.jsonl \
            data/clean/jd_distribution_report.md \
            data/clean/jd_distribution.png 2>/dev/null || true
fi

echo ""
echo "============================================================"
echo " Pipeline complete."
echo "============================================================"
