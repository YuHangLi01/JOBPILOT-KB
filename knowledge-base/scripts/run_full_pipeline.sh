#!/usr/bin/env bash
# run_full_pipeline.sh — Full JD dataset build pipeline
#
# Strategy:
#   1. Try Boss直聘 crawl (timeout 60min, fail on 3 anti-crawl strikes)
#   2. On failure, automatically load Kaggle CSV fallback
#   3. Clean the collected raw data
#   4. Analyze distribution and generate report
#
# Usage:
#   bash scripts/run_full_pipeline.sh                          # Boss crawl + auto-fallback
#   KAGGLE_CSV=~/Downloads/jobs.csv bash scripts/run_full_pipeline.sh  # Force Kaggle

set -euo pipefail
cd "$(dirname "$0")/.."

TARGET_COUNT=500
MAX_BOSS_ITEMS=750
CRAWL_TIMEOUT=3600  # 60 minutes

BOSS_OUTPUT="data/raw/boss.jsonl"
KAGGLE_OUTPUT="data/raw/kaggle.jsonl"
CLEAN_OUTPUT="data/clean/jd_clean.jsonl"

echo "================================================================"
echo " JobPilot JD Dataset Build Pipeline"
echo " Target: $TARGET_COUNT clean records"
echo "================================================================"
echo ""

# ----------------------------------------------------------------
# Step 1: Crawl
# ----------------------------------------------------------------

KAGGLE_CSV="${KAGGLE_CSV:-}"
CRAWL_SUCCESS=false

if [ -z "$KAGGLE_CSV" ]; then
  echo "[Step 1/4] Attempting Boss直聘 crawl (timeout=${CRAWL_TIMEOUT}s)..."

  # Run with timeout; exit code 2 = anti-crawl detected
  set +e
  timeout "$CRAWL_TIMEOUT" uv run kb-build crawl \
    --source boss \
    --max-items "$MAX_BOSS_ITEMS" \
    --output "$BOSS_OUTPUT"
  BOSS_EXIT=$?
  set -e

  if [ "$BOSS_EXIT" -eq 0 ]; then
    echo "  ✓ Boss crawl succeeded."
    CRAWL_SUCCESS=true
  else
    echo "  ✗ Boss crawl failed or timed out (exit=$BOSS_EXIT)."
    echo "    Switching to Kaggle fallback..."
  fi
else
  echo "[Step 1/4] KAGGLE_CSV set — skipping live crawl, loading CSV directly."
fi

# ----------------------------------------------------------------
# Step 2: Kaggle fallback (if needed)
# ----------------------------------------------------------------

if [ "$CRAWL_SUCCESS" = false ]; then
  if [ -z "$KAGGLE_CSV" ]; then
    echo ""
    echo "ERROR: Boss crawl failed and no KAGGLE_CSV path is set."
    echo ""
    echo "To use Kaggle fallback, download one of these datasets:"
    echo "  kaggle datasets download arashnic/jobs-data-set"
    echo "  kaggle datasets download gauravduttakiit/it-job-dataset"
    echo "  kaggle datasets download kaustubhdhote/linkedin-jobs-dataset"
    echo ""
    echo "Then re-run:"
    echo "  KAGGLE_CSV=~/Downloads/jobs.csv bash scripts/run_full_pipeline.sh"
    exit 1
  fi

  echo "[Step 2/4] Loading Kaggle CSV: $KAGGLE_CSV"
  uv run kb-build crawl \
    --source kaggle \
    --path "$KAGGLE_CSV" \
    --max-items 1200 \
    --output "$KAGGLE_OUTPUT"
  echo "  ✓ Kaggle load complete."
else
  echo "[Step 2/4] Skipped (Boss crawl succeeded)."
fi

# ----------------------------------------------------------------
# Step 3: Clean
# ----------------------------------------------------------------

echo ""
echo "[Step 3/4] Cleaning raw data → $CLEAN_OUTPUT"
uv run kb-build clean \
  --input data/raw/ \
  --output "$CLEAN_OUTPUT" \
  --target-count "$TARGET_COUNT"

CLEAN_COUNT=$(wc -l < "$CLEAN_OUTPUT" 2>/dev/null || echo 0)
echo "  Clean record count: $CLEAN_COUNT"

if [ "$CLEAN_COUNT" -lt "$TARGET_COUNT" ]; then
  echo "  ⚠ Warning: $CLEAN_COUNT < target $TARGET_COUNT"
else
  echo "  ✓ Target met: $CLEAN_COUNT >= $TARGET_COUNT"
fi

# ----------------------------------------------------------------
# Step 4: Analyze
# ----------------------------------------------------------------

echo ""
echo "[Step 4/4] Running distribution analysis..."
uv run kb-build analyze --input "$CLEAN_OUTPUT"

# ----------------------------------------------------------------
# Final report
# ----------------------------------------------------------------

echo ""
echo "================================================================"
echo " Pipeline Complete!"
echo "================================================================"
echo ""
echo "Artifacts:"
echo "  $CLEAN_OUTPUT  ($CLEAN_COUNT records)"
echo "  data/clean/jd_distribution_report.md"
echo "  data/clean/jd_distribution.png"
echo ""

if [ "$CLEAN_COUNT" -ge "$TARGET_COUNT" ]; then
  echo "✓ PASS: Dataset ready for annotation."
  exit 0
else
  echo "✗ FAIL: Insufficient records ($CLEAN_COUNT < $TARGET_COUNT)."
  echo "  Add more raw data and re-run step 3."
  exit 1
fi
