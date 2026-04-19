#!/usr/bin/env bash
# run_clean.sh — Clean raw JSONL data into jd_clean.jsonl
# Usage: bash scripts/run_clean.sh [target_count]

set -euo pipefail
cd "$(dirname "$0")/.."

TARGET="${1:-500}"

echo "==> Cleaning raw data (target: $TARGET records)..."
uv run kb-build clean \
  --input data/raw/ \
  --output data/clean/jd_clean.jsonl \
  --target-count "$TARGET"

COUNT=$(wc -l < data/clean/jd_clean.jsonl 2>/dev/null || echo 0)
echo "==> Clean complete. Records in jd_clean.jsonl: $COUNT"

if [ "$COUNT" -lt "$TARGET" ]; then
  echo "WARNING: Only $COUNT records — below target of $TARGET."
  echo "         Consider adding more raw data sources."
  exit 1
fi
