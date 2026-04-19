# knowledge-base

**Monorepo overview (components, metrics, Milvus, Make targets):** [../README.md](../README.md)

JD Dataset Builder for the **JobPilot Agent** — JD routing evaluation pipeline.

> ⚠️ Non-commercial research use only. See [DATASETS.md](DATASETS.md) for full legal statement.

## Goal

Collect and clean **500+ high-quality Job Descriptions** across 5 categories:
`tech · product · design · ops · mgmt`

## Quickstart

```bash
# Install (requires Python 3.11+)
cd knowledge-base
pip install uv
uv sync
uv run playwright install chromium

# Option A: Try live crawl (Boss 直聘)
uv run kb-build crawl --source boss --max-items 750 --output data/raw/boss.jsonl

# Option B: Kaggle fallback (recommended for CI/offline)
uv run kb-build crawl --source kaggle --path ~/Downloads/jobs.csv --output data/raw/kaggle.jsonl

# Clean
uv run kb-build clean --input data/raw/ --output data/clean/jd_clean.jsonl --target-count 500

# Analyze
uv run kb-build analyze --input data/clean/jd_clean.jsonl

# Or run full pipeline at once
bash scripts/run_full_pipeline.sh
```

## Project Structure

```
knowledge-base/
├── pyproject.toml
├── README.md
├── DATASETS.md              # Dataset description + legal statement
├── src/
│   └── kb_builder/
│       ├── schema.py            # Shared Pydantic models (RawJD, CleanJD)
│       ├── cli.py               # Typer CLI entry point
│       ├── crawlers/
│       │   ├── base.py          # Abstract crawler (rate-limit, retry, checkpoint)
│       │   ├── boss_crawler.py  # Boss 直聘 (Playwright)
│       │   ├── lagou_crawler.py # 拉勾 (Playwright)
│       │   └── kaggle_loader.py # Kaggle CSV fallback
│       ├── cleaners/
│       │   └── jd_cleaner.py    # RawJD → CleanJD pipeline
│       └── quality/
│           └── jd_analyzer.py   # Distribution report + dedup stats
├── data/
│   ├── raw/        (.gitignored)
│   ├── clean/      (Git LFS)
│   └── labeled/    (Git LFS)
├── scripts/
│   ├── run_crawl.sh
│   ├── run_clean.sh
│   ├── run_analyze.sh
│   └── run_full_pipeline.sh
└── tests/
```

## Crawl Strategy & Fallback

1. **Primary**: Boss 直聘 / 拉勾 public job listings (Playwright, no login)
2. **Fallback**: Kaggle open datasets (triggered automatically after 3 failures or 60-min timeout)

Switch is controlled via `--source` flag or automatically by `run_full_pipeline.sh`.

## Compliance

- Respects `robots.txt` on all sources
- Request interval ≥ 3 seconds
- User-Agent: `JobPilotResearchCrawler/1.0 (academic research)`
- No user/resume/contact data collected
- `raw_html` never committed to Git
