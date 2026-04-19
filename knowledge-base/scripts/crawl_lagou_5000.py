"""
拉勾网 5000-JD crawl script.

IMPORTANT — First run:
  The script opens a VISIBLE browser window (non-headless).
  You will see a "滑动验证" (drag-slider) popup from Lagou's WAF.
  Drag the slider RIGHT to complete verification.
  The crawler will then run automatically.

  Session cookies are saved to data/raw/lagou_cookies.json.
  On subsequent runs these cookies are reused (headless mode works
  for ~2-4 hours until cookies expire).

Usage:
    # First run — browser window opens for you to solve slider:
    uv run python scripts/crawl_lagou_5000.py

    # Resume (cookies already saved, browser hidden):
    uv run python scripts/crawl_lagou_5000.py --headless

Output:
    data/raw/lagou_raw.jsonl     — checkpoint file (append-mode)
    data/raw/lagou_cookies.json  — WAF session cookies
    data/raw/lagou_visited.txt   — visited URLs for resume
    logs/lagou_crawl_<ts>.log    — detailed log

After crawl:
    uv run kb-build clean --input data/raw/lagou_raw.jsonl \\
        --output data/clean/jd_clean.jsonl --target-count 5000
"""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

import structlog
import logging

from kb_builder.crawlers.base import AntiCrawlDetected, CrawlerError
from kb_builder.crawlers.lagou_crawler import LagouCrawler

RAW_OUTPUT    = PROJECT_ROOT / "data" / "raw" / "lagou_raw.jsonl"
COOKIE_FILE   = PROJECT_ROOT / "data" / "raw" / "lagou_cookies.json"
VISITED_FILE  = PROJECT_ROOT / "data" / "raw" / "lagou_visited.txt"
LOG_DIR       = PROJECT_ROOT / "logs"


def setup_logging(log_file: Path) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(str(log_file), encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    logging.basicConfig(level=logging.DEBUG, handlers=[file_handler, console_handler],
                        format="%(asctime)s %(levelname)s %(message)s")
    structlog.configure(processors=[
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="%H:%M:%S"),
        structlog.dev.ConsoleRenderer(),
    ])


def count_existing(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def main():
    parser = argparse.ArgumentParser(description="Lagou 5000-JD crawler")
    parser.add_argument("--headless", action="store_true", default=False,
                        help="Run headless (use after cookies are saved)")
    parser.add_argument("--target", type=int, default=5000)
    parser.add_argument("--max-pages", type=int, default=8)
    parser.add_argument("--rate-limit", type=float, default=4.0)
    args = parser.parse_args()

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = LOG_DIR / f"lagou_crawl_{ts}.log"
    setup_logging(log_file)

    existing = count_existing(RAW_OUTPUT)
    need = max(0, args.target - existing)
    cookies_exist = COOKIE_FILE.exists()

    print()
    print("=" * 62)
    print("  Lagou JD Crawler")
    print(f"  Target  : {args.target} raw JDs")
    print(f"  Have    : {existing} already")
    print(f"  Need    : {need} more")
    print(f"  Headless: {args.headless}")
    print(f"  Cookies : {'found (will reuse)' if cookies_exist else 'none (browser will open)'}")
    print(f"  Log     : {log_file}")
    print("=" * 62)

    if need <= 0:
        print(f"[OK] Target already met ({existing} >= {args.target}).")
        return

    if not args.headless and not cookies_exist:
        print()
        print(">>> BROWSER WILL OPEN — drag the slider to verify, then wait <<<")
        print()

    crawler = LagouCrawler(
        checkpoint_path=RAW_OUTPUT,
        rate_limit_seconds=args.rate_limit,
        headless=args.headless,
        max_pages_per_kw=args.max_pages,
        cookie_path=COOKIE_FILE,
        visited_urls_path=VISITED_FILE,
    )

    start = time.monotonic()
    collected = 0
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Crawl started ...")
    print("[INFO] Press Ctrl-C to stop safely (progress saved)")
    print()

    try:
        for jd in crawler.crawl(need):
            collected += 1
            total = existing + collected
            if collected % 10 == 0:
                elapsed = time.monotonic() - start
                rate = collected / elapsed if elapsed > 0 else 0
                eta_m = (need - collected) / rate / 60 if rate > 0 else 0
                print(
                    f"  [{datetime.now().strftime('%H:%M:%S')}] "
                    f"total={total}/{args.target}  "
                    f"rate={rate:.1f}/s  "
                    f"ETA~{eta_m:.0f}min  "
                    f"| {jd.company[:20]} | {jd.job_title[:30]}"
                )

    except AntiCrawlDetected as exc:
        print()
        print(f"[WARN] Anti-crawl triggered: {exc}")
        print(f"       Saved {existing + collected} raw records total.")
        print()
        print("Next steps:")
        print("  Wait 30-60 min, then resume:")
        print("    uv run python scripts/crawl_lagou_5000.py")
        print("  Or use Kaggle fallback:")
        print("    uv run kb-build crawl --source kaggle --path <file.csv>")
        sys.exit(2)

    except KeyboardInterrupt:
        print(f"\n[INFO] Stopped. {existing + collected} records saved.")

    except CrawlerError as exc:
        print(f"[FAIL] {exc}")
        sys.exit(1)

    elapsed = time.monotonic() - start
    total = existing + collected
    print()
    print("=" * 62)
    print(f"  Done! New: {collected}  |  Total raw: {total}")
    print(f"  Elapsed: {elapsed/60:.1f} min  |  Output: {RAW_OUTPUT}")
    print("=" * 62)

    if total >= args.target:
        print()
        print("[OK] Target met. Clean the data:")
        print(f"  uv run kb-build clean --input {RAW_OUTPUT} \\")
        print(f"      --output data/clean/jd_clean.jsonl --target-count {args.target}")
    else:
        print(f"[WARN] {total}/{args.target} — re-run to continue.")


if __name__ == "__main__":
    main()
