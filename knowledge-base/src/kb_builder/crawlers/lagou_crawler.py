"""
拉勾网 public job listing crawler.

Uses Playwright (Chromium) to scrape publicly visible job listings.
No login required; only accesses pages available to anonymous visitors.

Anti-crawl situation (as of 2025):
- Lagou uses Alibaba Cloud WAF (cf-app-waf) with a slider CAPTCHA on first visit.
- Solution: run in non-headless mode, let the user solve the slider once,
  then save session cookies for subsequent requests (valid for several hours).
- Cookie file: data/raw/lagou_cookies.json  (auto-saved and auto-loaded)

Compliance:
- Respects robots.txt (public listing pages are allowed)
- Rate limit >= 4 seconds between requests
- User-Agent: realistic Chrome UA
- Does NOT collect user / resume / contact information
"""

import json
import random
import time
from pathlib import Path
from typing import Iterator, Optional

import structlog

from kb_builder.crawlers.base import AntiCrawlDetected, BaseCrawler
from kb_builder.schema import RawJD

logger = structlog.get_logger(__name__)

# -----------------------------------------------------------------------
# Keyword catalogue — 50 terms across 5 categories
# -----------------------------------------------------------------------
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "tech": [
        "Python", "Java", "前端开发", "后端开发", "算法工程师",
        "数据工程师", "测试工程师", "Go工程师", "Android", "iOS",
        "全栈工程师", "运维工程师", "大数据", "机器学习", "深度学习",
        "NLP工程师", "C++工程师", "架构师", "云计算", "DevOps",
    ],
    "product": [
        "产品经理", "产品运营", "增长产品", "B端产品", "数据产品",
        "AI产品经理", "用户研究", "产品策划", "游戏策划", "产品专家",
    ],
    "design": [
        "UI设计师", "视觉设计师", "UX设计师", "交互设计师",
        "品牌设计", "平面设计师", "动效设计", "3D设计",
    ],
    "ops": [
        "运营专员", "市场运营", "内容运营", "社区运营", "电商运营",
        "新媒体运营", "SEO", "品牌营销", "商务拓展", "销售运营",
    ],
    "mgmt": [
        "技术总监", "研发总监", "产品总监", "技术负责人",
        "项目经理", "工程管理", "PMO", "IT总监", "CTO", "数字化转型",
    ],
}

# Page URL template
SEARCH_URL = "https://www.lagou.com/wn/zhaopin?kd={keyword}&pn={page}"

# Realistic Chrome UA — reduces WAF fingerprint score
CHROME_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

ANTI_CRAWL_SIGNALS = [
    "滑动验证",
    "滑块",
    "captcha",
    "验证码",
    "robot",
    "blocked",
    "访问频繁",
    "cf-app-waf",
]

# DOM selectors (verified against current Lagou DOM — 2025)
# Lagou renders a React SPA; these are the rendered class names.
SEL_CARD_CANDIDATES = [
    "[class*='JobCard']",
    "[class*='position-list-item']",
    "[class*='job-item']",
    ".item__item--",            # hashed class prefix
    "li[data-index]",
    "[data-jobid]",
]
SEL_TITLE_CANDIDATES  = ["[class*='title']", "[class*='jobName']", "[class*='job-title']", "h3"]
SEL_COMPANY_CANDIDATES = ["[class*='company']", "[class*='cname']", "[class*='companyName']"]
SEL_LOC_CANDIDATES    = ["[class*='location']", "[class*='workAddress']", "[class*='city']"]
SEL_DESC_CANDIDATES   = ["[class*='desc']", "[class*='info']", "[class*='snippet']", "p"]

COOKIE_FILE = Path(__file__).parent.parent.parent.parent.parent / "data" / "raw" / "lagou_cookies.json"


class LagouCrawler(BaseCrawler):
    """
    Crawl 拉勾 public job listings.

    First run:  Opens a visible browser so the user can solve the WAF slider.
                After verification, session cookies are saved and reused.
    Later runs: Loads saved cookies and runs headlessly if possible.
    """

    source_name = "lagou"

    def __init__(
        self,
        checkpoint_path: Optional[Path] = None,
        rate_limit_seconds: float = 4.0,
        headless: bool = False,          # default False: show browser for CAPTCHA
        max_pages_per_kw: int = 8,
        cookie_path: Optional[Path] = None,
        visited_urls_path: Optional[Path] = None,
        anti_crawl_limit: int = 3,
    ) -> None:
        super().__init__(
            rate_limit_seconds=rate_limit_seconds,
            checkpoint_path=checkpoint_path,
        )
        self.headless = headless
        self.max_pages_per_kw = max_pages_per_kw
        self.anti_crawl_limit = anti_crawl_limit
        self._strikes = 0

        # Cookie persistence
        self._cookie_path = cookie_path or (
            checkpoint_path.parent / "lagou_cookies.json"
            if checkpoint_path
            else Path("data/raw/lagou_cookies.json")
        )

        # Visited-URL dedup
        self._visited_path = visited_urls_path or (
            checkpoint_path.parent / "lagou_visited.txt"
            if checkpoint_path
            else Path("data/raw/lagou_visited.txt")
        )
        self._visited: set[str] = set()
        if self._visited_path.exists():
            self._visited = set(self._visited_path.read_text(encoding="utf-8").splitlines())
            logger.info("lagou.resume", visited_count=len(self._visited))

    # ------------------------------------------------------------------
    # Core fetch loop
    # ------------------------------------------------------------------

    def _fetch_items(self, max_items: int) -> Iterator[RawJD]:
        from playwright.sync_api import sync_playwright

        collected = 0

        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                headless=self.headless,
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            )
            context = browser.new_context(
                user_agent=CHROME_UA,
                locale="zh-CN",
                viewport={"width": 1280, "height": 900},
                extra_http_headers={
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                },
            )
            context.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )

            # Restore saved cookies if available
            if self._cookie_path.exists():
                cookies = json.loads(self._cookie_path.read_text(encoding="utf-8"))
                context.add_cookies(cookies)
                logger.info("lagou.cookies_loaded", count=len(cookies))

            page = context.new_page()

            try:
                # ---- Step 1: warm-up visit + solve WAF if needed ----
                if not self._warm_up(page, context):
                    logger.error("lagou.warmup_failed")
                    browser.close()
                    return

                # After warmup, the page may have been redirected to a session URL or
                # a different tab may have opened. Create a fresh page to be safe.
                try:
                    page.close()
                except Exception:
                    pass
                page = context.new_page()
                self._save_cookies(context)

                # ---- Step 2: iterate keywords ----
                for category, keywords in CATEGORY_KEYWORDS.items():
                    for keyword in keywords:
                        if collected >= max_items:
                            return
                        try:
                            for item in self._scrape_keyword(page, keyword, category):
                                yield item
                                collected += 1
                                if collected >= max_items:
                                    return
                        except AntiCrawlDetected:
                            self._strikes += 1
                            logger.error(
                                "lagou.anti_crawl_strike",
                                keyword=keyword,
                                strikes=self._strikes,
                            )
                            if self._strikes >= self.anti_crawl_limit:
                                self._save_cookies(context)
                                self._save_visited()
                                raise AntiCrawlDetected(
                                    f"Lagou anti-crawl triggered {self._strikes}x"
                                )
                            cool = random.uniform(20, 45)
                            logger.info("lagou.cooling_down", seconds=round(cool))
                            time.sleep(cool)
                        except Exception as exc:
                            logger.warning(
                                "lagou.keyword_error",
                                keyword=keyword,
                                error=str(exc),
                            )
                            # If page died, open a new one and continue
                            if "closed" in str(exc).lower() or "detached" in str(exc).lower():
                                logger.info("lagou.page_respawn")
                                try:
                                    page.close()
                                except Exception:
                                    pass
                                page = context.new_page()
            finally:
                self._save_cookies(context)
                self._save_visited()
                try:
                    browser.close()
                except Exception:
                    pass

    # ------------------------------------------------------------------
    # Warm-up: handle WAF slider verification
    # ------------------------------------------------------------------

    def _warm_up(self, page, context) -> bool:
        """
        Visit Lagou homepage. If the WAF slider appears, wait for the
        user to solve it (or for it to auto-pass). Returns True on success.
        """
        logger.info("lagou.warmup_start")
        try:
            page.goto("https://www.lagou.com/", timeout=30_000, wait_until="domcontentloaded")
        except Exception as exc:
            logger.warning("lagou.warmup_goto_failed", error=str(exc))

        time.sleep(2)
        content = page.content()
        title = page.title()
        logger.info("lagou.warmup_page", title=title, html_len=len(content))

        # Check if WAF slider is present
        if self._is_waf_page(content):
            if self.headless:
                logger.error(
                    "lagou.waf_blocked_headless",
                    hint="Re-run with headless=False so you can solve the slider",
                )
                return False
            else:
                print("\n" + "=" * 60)
                print("  [ACTION REQUIRED]")
                print("  Lagou WAF verification detected.")
                print("  Please drag the slider in the browser window to verify.")
                print("  The crawler will continue automatically once verified.")
                print("=" * 60)
                # Wait up to 120 seconds for user to solve the slider
                try:
                    page.wait_for_function(
                        """() => !document.title.includes('验证') &&
                                  !document.title.includes('verify') &&
                                  document.title !== ''""",
                        timeout=120_000,
                    )
                    print("  [OK] Verification passed. Continuing crawl...\n")
                except Exception:
                    print("  [WARN] Verification timeout. Trying to continue anyway...\n")

        # Save fresh cookies after warm-up
        self._save_cookies(context)
        logger.info("lagou.warmup_done", url=page.url)
        return True

    # ------------------------------------------------------------------
    # Scrape one keyword across multiple pages
    # ------------------------------------------------------------------

    def _scrape_keyword(
        self, page, keyword: str, category: str
    ) -> Iterator[RawJD]:
        for page_num in range(1, self.max_pages_per_kw + 1):
            url = SEARCH_URL.format(keyword=keyword, page=page_num)
            logger.info("lagou.fetch_listing", keyword=keyword, page=page_num)

            self._rate_limit()
            time.sleep(random.uniform(0.5, 1.5))

            try:
                page.goto(url, timeout=30_000, wait_until="domcontentloaded")
            except Exception as exc:
                logger.warning("lagou.goto_failed", url=url, error=str(exc))
                break

            # Scroll to trigger lazy-load
            page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
            time.sleep(1.5)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(1.0)

            content = page.content()
            if self._is_waf_page(content):
                raise AntiCrawlDetected(f"WAF slider at {url}")

            # Try each candidate selector to find job cards
            cards = self._find_cards(page)
            if not cards:
                logger.info("lagou.no_cards", keyword=keyword, page=page_num)
                break

            logger.info("lagou.cards_found", count=len(cards), keyword=keyword, page=page_num)

            page_yielded = 0
            for card in cards:
                try:
                    item = self._parse_card(card, keyword, category, page)
                    if item and item.source_url not in self._visited:
                        self._visited.add(item.source_url or "")
                        yield item
                        page_yielded += 1
                except Exception as exc:
                    logger.warning("lagou.card_error", error=str(exc))

            if page_yielded == 0:
                # No new items on this page — likely end of results
                break

            # Check pagination: does page content suggest there are more pages?
            if not self._has_more_pages(page, page_num):
                break

    # ------------------------------------------------------------------
    # Card parsing — auto-discovers selectors
    # ------------------------------------------------------------------

    def _find_cards(self, page) -> list:
        """Try each candidate card selector and return the first that hits."""
        for sel in SEL_CARD_CANDIDATES:
            try:
                els = page.query_selector_all(sel)
                if els and len(els) >= 3:
                    return els
            except Exception:
                pass
        # Fallback: find all <li> elements that look like job cards
        try:
            all_li = page.query_selector_all("li")
            # Filter to those with at least 2 child elements (title + company)
            candidates = []
            for li in all_li:
                try:
                    children = li.query_selector_all("*")
                    if len(children) >= 3:
                        text = li.inner_text().strip()
                        if len(text) > 20:
                            candidates.append(li)
                except Exception:
                    pass
            if len(candidates) >= 3:
                return candidates
        except Exception:
            pass
        return []

    def _parse_card(self, card, keyword: str, category: str, page) -> Optional[RawJD]:
        """Extract fields from a job card, trying multiple selector strategies."""
        try:
            title = self._find_text(card, SEL_TITLE_CANDIDATES)
            company = self._find_text(card, SEL_COMPANY_CANDIDATES)
            location = self._find_text(card, SEL_LOC_CANDIDATES)
            desc = self._find_text(card, SEL_DESC_CANDIDATES)

            if not title or not company:
                return None

            # Extract URL
            url = ""
            try:
                link = card.query_selector("a")
                if link:
                    href = link.get_attribute("href") or ""
                    url = (
                        f"https://www.lagou.com{href}"
                        if href.startswith("/")
                        else href
                    )
            except Exception:
                pass

            if not desc:
                desc = f"[Card-level] category={category}, keyword={keyword}, location={location}"

            logger.info(
                "lagou.card_parsed",
                title=title[:40],
                company=company[:30],
                desc_len=len(desc),
            )

            return RawJD.create(
                source="lagou",
                company=company,
                job_title=title,
                description=desc,
                source_url=url or None,
                location=location or None,
            )
        except Exception as exc:
            logger.warning("lagou.parse_card_error", error=str(exc))
            return None

    def _find_text(self, element, selectors: list[str]) -> str:
        for sel in selectors:
            try:
                el = element.query_selector(sel)
                if el:
                    text = el.inner_text().strip()
                    if text:
                        return text
            except Exception:
                pass
        return ""

    # ------------------------------------------------------------------
    # Pagination
    # ------------------------------------------------------------------

    def _has_more_pages(self, page, current_page: int) -> bool:
        """Heuristic: look for a next-page button or page number > current."""
        try:
            html = page.content()
            # Common next-page indicators
            for indicator in ["下一页", "»", "next", f">{current_page + 1}<"]:
                if indicator in html:
                    return True
            # Look for pagination elements
            for sel in ["[class*='next']", ".pager-next", "a[aria-label='next']"]:
                el = page.query_selector(sel)
                if el:
                    cls = el.get_attribute("class") or ""
                    if "disabled" not in cls.lower():
                        return True
        except Exception:
            pass
        return False

    # ------------------------------------------------------------------
    # WAF detection
    # ------------------------------------------------------------------

    def _is_waf_page(self, html: str) -> bool:
        lower = html.lower()
        for signal in ANTI_CRAWL_SIGNALS:
            if signal in lower:
                return True
        return len(html) < 500

    # ------------------------------------------------------------------
    # Cookie & visited-URL persistence
    # ------------------------------------------------------------------

    def _save_cookies(self, context) -> None:
        try:
            cookies = context.cookies()
            if cookies:
                self._cookie_path.parent.mkdir(parents=True, exist_ok=True)
                self._cookie_path.write_text(
                    json.dumps(cookies, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                logger.info("lagou.cookies_saved", count=len(cookies))
        except Exception as exc:
            logger.warning("lagou.cookies_save_failed", error=str(exc))

    def _save_visited(self) -> None:
        if self._visited:
            self._visited_path.parent.mkdir(parents=True, exist_ok=True)
            self._visited_path.write_text(
                "\n".join(self._visited), encoding="utf-8"
            )
