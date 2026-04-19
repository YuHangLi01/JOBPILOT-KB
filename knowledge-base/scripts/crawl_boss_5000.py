"""
Boss直聘 5000-JD crawl script.

Usage:
    uv run python scripts/crawl_boss_5000.py [--headless] [--resume]

Output:
    data/raw/boss_raw.jsonl          — append-mode checkpoint file
    data/raw/boss_visited.txt        — visited URLs (enables resume)
    logs/boss_crawl.log              — structured log file

The script prints a progress summary every 50 records.
Ctrl-C is safe: visited URLs and checkpoint data are flushed on exit.

After the crawl, run:
    uv run kb-build clean --input data/raw/boss_raw.jsonl --output data/clean/jd_clean.jsonl
"""

import argparse
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

# ---- project root on sys.path ----
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

import structlog

from kb_builder.crawlers.base import AntiCrawlDetected, CrawlerError
from kb_builder.crawlers.boss_crawler import BossCrawler, CITY_CODES

# -----------------------------------------------------------------------
# Paths
# -----------------------------------------------------------------------
RAW_OUTPUT = PROJECT_ROOT / "data" / "raw" / "boss_raw.jsonl"
VISITED_FILE = PROJECT_ROOT / "data" / "raw" / "boss_visited.txt"
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / f"boss_crawl_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"


def setup_logging(log_file: Path) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # File handler for structured logs
    file_handler = logging.FileHandler(str(log_file), encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)

    logging.basicConfig(
        level=logging.DEBUG,
        handlers=[file_handler, console_handler],
        format="%(asctime)s %(levelname)s %(message)s",
    )

    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="%H:%M:%S"),
            structlog.dev.ConsoleRenderer(),
        ]
    )

    print(f"[LOG] Writing detailed logs to: {log_file}")


def count_existing(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def main():
    parser = argparse.ArgumentParser(description="Boss直聘 5000-JD crawler")
    parser.add_argument(
        "--headless",
        action="store_true",
        default=True,
        help="Run browser headless (default: True)",
    )
    parser.add_argument(
        "--no-headless",
        dest="headless",
        action="store_false",
        help="Show browser window (useful for manual CAPTCHA solving)",
    )
    parser.add_argument(
        "--target",
        type=int,
        default=5000,
        help="Target raw JD count (default: 5000)",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=10,
        help="Max result pages to scrape per keyword-city pair",
    )
    parser.add_argument(
        "--cities",
        type=str,
        default="",
        help="Comma-separated city codes (default: top-5)",
    )
    parser.add_argument(
        "--rate-limit",
        type=float,
        default=3.5,
        help="Minimum seconds between requests (default: 3.5)",
    )
    args = parser.parse_args()

    setup_logging(LOG_FILE)
    log = structlog.get_logger("crawl_boss_5000")

    # How many records already exist (for resume display)
    existing = count_existing(RAW_OUTPUT)
    target = args.target
    need = max(0, target - existing)

    print()
    print("=" * 60)
    print(f"  Boss直聘 JD Crawler — target: {target}")
    print(f"  Output : {RAW_OUTPUT}")
    print(f"  Log    : {LOG_FILE}")
    print(f"  Already collected: {existing} records")
    print(f"  Still need: {need} more records")
    print(f"  Headless: {args.headless}")
    print(f"  Rate limit: {args.rate_limit}s")
    print("=" * 60)
    print()

    if need <= 0:
        print(f"[OK] Target already met ({existing} >= {target}). Nothing to do.")
        print("     To re-crawl, delete or rename data/raw/boss_raw.jsonl")
        return

    cities = (
        [c.strip() for c in args.cities.split(",") if c.strip()]
        if args.cities
        else CITY_CODES[:5]
    )

    crawler = BossCrawler(
        checkpoint_path=RAW_OUTPUT,
        rate_limit_seconds=args.rate_limit,
        headless=args.headless,
        max_pages_per_kw=args.max_pages,
        cities=cities,
        visited_urls_path=VISITED_FILE,
    )

    start_time = time.monotonic()
    collected = 0
    print(f"[INFO] Starting crawl at {datetime.now().strftime('%H:%M:%S')} ...")
    print("[INFO] Press Ctrl-C to stop (progress will be saved)")
    print()

    try:
        for jd in crawler.crawl(need):
            collected += 1
            total_now = existing + collected
            if collected % 10 == 0:
                elapsed = time.monotonic() - start_time
                rate = collected / elapsed if elapsed > 0 else 0
                eta_s = (need - collected) / rate if rate > 0 else 0
                eta_m = eta_s / 60
                print(
                    f"  [{datetime.now().strftime('%H:%M:%S')}] "
                    f"collected={total_now}/{target}  "
                    f"rate={rate:.1f}/s  "
                    f"ETA~{eta_m:.0f}min  "
                    f"last: {jd.company} | {jd.job_title}"
                )

    except AntiCrawlDetected as exc:
        print()
        print(f"[WARN] Anti-crawl detected: {exc}")
        print(f"       Collected {existing + collected} raw records so far.")
        print()
        print("Options:")
        print("  1. Wait 30-60 min and re-run (visited URLs are saved, will resume)")
        print("  2. Run with --no-headless to solve CAPTCHA manually")
        print("  3. Switch to Kaggle fallback:")
        print("       uv run kb-build crawl --source kaggle --path <file.csv>")
        sys.exit(2)

    except KeyboardInterrupt:
        print()
        print(f"[INFO] Interrupted. Saved {existing + collected} raw records.")
    except CrawlerError as exc:
        print(f"[FAIL] Crawler error: {exc}")
        sys.exit(1)

    elapsed = time.monotonic() - start_time
    total_now = existing + collected
    print()
    print("=" * 60)
    print(f"  Crawl finished!")
    print(f"  New records   : {collected}")
    print(f"  Total raw     : {total_now}")
    print(f"  Elapsed       : {elapsed/60:.1f} min")
    print(f"  Output file   : {RAW_OUTPUT}")
    print("=" * 60)
    print()

    if total_now >= target:
        print("[OK] Target met! Next step:")
        print(f"     uv run kb-build clean --input data/raw/boss_raw.jsonl \\")
        print(f"         --output data/clean/jd_clean.jsonl --target-count 5000")
    else:
        print(f"[WARN] Only {total_now}/{target} raw records.")
        print("       Re-run to continue (visited URLs are saved for resume).")


if __name__ == "__main__":
    main()
