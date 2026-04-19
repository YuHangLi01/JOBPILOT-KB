#!/usr/bin/env bash
# run_crawl.sh — Crawl JD data from Boss直聘 or Kaggle
# Usage:
#   bash scripts/run_crawl.sh boss   [max_items]
#   bash scripts/run_crawl.sh kaggle [path/to/file.csv]

set -euo pipefail
cd "$(dirname "$0")/.."

SOURCE="${1:-boss}"
MAX_ITEMS="${2:-750}"

case "$SOURCE" in
  boss)
    echo "==> Crawling Boss直聘 (max=$MAX_ITEMS)..."
    uv run kb-build crawl \
      --source boss \
      --max-items "$MAX_ITEMS" \
      --output data/raw/boss.jsonl
    ;;
  lagou)
    echo "==> Crawling 拉勾 (max=$MAX_ITEMS)..."
    uv run kb-build crawl \
      --source lagou \
      --max-items "$MAX_ITEMS" \
      --output data/raw/lagou.jsonl
    ;;
  kaggle)
    CSV_PATH="${2:-}"
    if [ -z "$CSV_PATH" ]; then
      echo "ERROR: Provide CSV path as second argument"
      echo "Usage: bash scripts/run_crawl.sh kaggle ~/Downloads/jobs.csv"
      exit 1
    fi
    echo "==> Loading Kaggle CSV: $CSV_PATH"
    uv run kb-build crawl \
      --source kaggle \
      --path "$CSV_PATH" \
      --max-items 1000 \
      --output data/raw/kaggle.jsonl
    ;;
  *)
    echo "Unknown source: $SOURCE. Use: boss | lagou | kaggle"
    exit 1
    ;;
esac

echo "==> Crawl complete. Check data/raw/ for output."
