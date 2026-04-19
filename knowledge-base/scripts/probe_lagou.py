"""
Quick probe: visit one Lagou search page and dump page title, URL,
first 3000 chars of HTML, and any detected selectors.
Helps diagnose the current DOM structure before running the full crawler.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from playwright.sync_api import sync_playwright
import time, json, random

PROBE_URL = "https://www.lagou.com/wn/zhaopin?kd=Python&city=%E5%85%A8%E5%9B%BD"

CANDIDATE_SELECTORS = [
    # list containers
    ".position-list", ".list-content", ".job-list", "[data-testid='job-list']",
    ".search-job-result", ".jobs-list", ".joblist",
    # cards
    ".position-list-item", ".job-item", ".job-card", "[data-testid='job-item']",
    "li.item", ".list-item", ".card",
    # title
    ".position-name", ".job-title", "h3.name", ".name a", "[class*='title']",
    # company
    ".company-name", ".cname", "[class*='company']",
    # description snippet
    ".position-info", ".info", "[class*='desc']", "[class*='info']",
]

def probe():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        )
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            locale="zh-CN",
            viewport={"width": 1280, "height": 900},
        )
        ctx.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        page = ctx.new_page()

        print(f"\n[PROBE] Navigating to: {PROBE_URL}")
        try:
            page.goto(PROBE_URL, timeout=30_000, wait_until="domcontentloaded")
        except Exception as e:
            print(f"[WARN] goto error: {e}")

        time.sleep(3)  # let JS render

        final_url = page.url
        title = page.title()
        html = page.content()

        print(f"[PROBE] Final URL  : {final_url}")
        print(f"[PROBE] Page title : {title}")
        print(f"[PROBE] HTML length: {len(html)} chars")
        print(f"[PROBE] HTML head  :\n{html[:2000]}\n")

        # Anti-crawl check
        lower = html.lower()
        for signal in ["captcha", "验证码", "robot", "verify", "blocked", "滑块"]:
            if signal in lower:
                print(f"[WARN] Anti-crawl signal found: '{signal}'")

        # Selector probe
        print("\n[PROBE] Selector hits:")
        hits = {}
        for sel in CANDIDATE_SELECTORS:
            try:
                els = page.query_selector_all(sel)
                if els:
                    sample = els[0].inner_text().strip()[:80].replace("\n", " ")
                    hits[sel] = (len(els), sample)
                    print(f"  FOUND  {sel:40s}  count={len(els):3d}  sample='{sample}'")
            except Exception:
                pass

        if not hits:
            print("  (no selectors matched — page may need scroll or is behind auth)")

        # Save full HTML for manual inspection
        out = Path(__file__).parent.parent / "data" / "raw" / "lagou_probe.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
        print(f"\n[PROBE] Full HTML saved to: {out}")

        browser.close()


if __name__ == "__main__":
    probe()
