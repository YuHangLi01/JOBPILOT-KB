#!/usr/bin/env bash
# run_analyze.sh — Analyze cleaned JD dataset
# Usage: bash scripts/run_analyze.sh

set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Analyzing data/clean/jd_clean.jsonl..."
uv run kb-build analyze \
  --input data/clean/jd_clean.jsonl

echo ""
echo "==> Analysis artifacts:"
echo "    data/clean/jd_distribution_report.md"
echo "    data/clean/jd_distribution.png"
