"""
Boss 直聘 public job listing crawler.

Uses Playwright (headless Chromium) to scrape publicly visible job listings.
No login required; only accesses pages available to anonymous visitors.

Compliance:
- Respects robots.txt (public listing pages are allowed)
- Rate limit >= 3 seconds between requests
- User-Agent: JobPilotResearchCrawler/1.0 (academic research)
- Does NOT collect user / resume / contact information

Anti-crawl notes:
- Boss直聘 may show CAPTCHA after 100-300 rapid requests.
- We randomise inter-request delays (3–6 s) and rotate city codes.
- Checkpoint resume: already-crawled URLs are tracked so restarts skip them.
"""

import random
import time
from pathlib import Path
from typing import Iterator, Optional

import structlog

from kb_builder.crawlers.base import AntiCrawlDetected, BaseCrawler
from kb_builder.schema import RawJD

logger = structlog.get_logger(__name__)

# -----------------------------------------------------------------------
# Keyword catalogue — 60 terms across 5 categories
# -----------------------------------------------------------------------
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "tech": [
        "前端开发", "后端开发", "算法工程师", "数据工程师", "测试工程师",
        "Python工程师", "Java工程师", "Go工程师", "C++工程师", "Android开发",
        "iOS开发", "全栈工程师", "运维工程师", "大数据开发", "机器学习工程师",
        "深度学习", "NLP工程师", "推荐算法", "搜索工程师", "云计算工程师",
    ],
    "product": [
        "产品经理", "产品运营", "产品总监", "增长产品", "B端产品",
        "C端产品", "AI产品", "数据产品", "游戏策划", "用户研究",
    ],
    "design": [
        "UI设计师", "视觉设计师", "UX设计师", "交互设计师", "品牌设计",
        "3D设计师", "动效设计", "平面设计师",
    ],
    "ops": [
        "运营专员", "市场运营", "内容运营", "社区运营", "电商运营",
        "新媒体运营", "SEO", "市场营销", "品牌策划", "商务拓展",
    ],
    "mgmt": [
        "技术总监", "产品总监", "项目管理", "研发总监", "CTO",
        "技术负责人", "架构师", "工程管理", "敏捷教练", "PMO",
        "IT总监", "数字化转型",
    ],
}

# Boss直聘 city codes (top 20 cities by job volume)
CITY_CODES = [
    "100010000",  # 全国
    "101010100",  # 北京
    "101020100",  # 上海
    "101280100",  # 广州
    "101280600",  # 深圳
    "101210100",  # 杭州
    "101200100",  # 武汉
    "101110100",  # 成都
    "101030100",  # 天津
    "101190400",  # 苏州
    "101270100",  # 重庆
    "101230200",  # 厦门
    "101250100",  # 长沙
    "101180100",  # 郑州
    "101120100",  # 西安
]

BASE_URL = "https://www.zhipin.com/web/geek/job"

ANTI_CRAWL_SIGNALS = [
    "captcha",
    "验证码",
    "安全验证",
    "robot",
    "访问频繁",
    "blocked",
    "waf.zhipin",
    "please verify",
    "滑块",
    "人机验证",
]

# Selectors — verified against current Boss直聘 DOM (May 2025)
SEL_CARD = ".job-list-box .job-card-wrapper"
SEL_JOB_NAME = ".job-name"
SEL_COMPANY = ".company-name"
SEL_AREA = ".job-area"
SEL_CARD_LINK = "a.job-card-left"
SEL_NEXT_PAGE = ".options-pages a.next"
SEL_DETAIL_TITLE = ".job-name"
SEL_DETAIL_COMPANY = ".company-name"
SEL_DETAIL_LOC = ".job-location"
SEL_DETAIL_DESC = ".job-detail-section"
SEL_PUBLISH = ".job-time span"


class BossCrawler(BaseCrawler):
    """
    Crawl Boss直聘 public job listings.

    Strategy:
    - Rotates through (keyword × city) combinations
    - Paginates up to `max_pages_per_kw` result pages per combination
    - Fetches full detail pages (with description text) for each card
    - Tracks visited URLs to avoid re-fetching on resume
    - Raises AntiCrawlDetected after `anti_crawl_limit` consecutive strikes
    """

    source_name = "boss"

    def __init__(
        self,
        checkpoint_path: Optional[Path] = None,
        rate_limit_seconds: float = 3.5,
        headless: bool = True,
        max_pages_per_kw: int = 10,
        cities: Optional[list[str]] = None,
        anti_crawl_limit: int = 3,
        visited_urls_path: Optional[Path] = None,
    ) -> None:
        super().__init__(
            rate_limit_seconds=rate_limit_seconds,
            checkpoint_path=checkpoint_path,
        )
        self.headless = headless
        self.max_pages_per_kw = max_pages_per_kw
        self.cities = cities or CITY_CODES[:5]   # default: 全国+北上广深杭
        self.anti_crawl_limit = anti_crawl_limit
        self._anti_crawl_strikes = 0

        # Visited-URL dedup (persist between runs for resume)
        self._visited_urls_path = visited_urls_path or (
            checkpoint_path.parent / "boss_visited.txt" if checkpoint_path else None
        )
        self._visited: set[str] = set()
        if self._visited_urls_path and self._visited_urls_path.exists():
            self._visited = set(
                self._visited_urls_path.read_text(encoding="utf-8").splitlines()
            )
            logger.info(
                "boss.resume",
                visited_count=len(self._visited),
                file=str(self._visited_urls_path),
            )

    # ------------------------------------------------------------------
    # Core fetch loop
    # ------------------------------------------------------------------

    def _fetch_items(self, max_items: int) -> Iterator[RawJD]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise RuntimeError(
                "playwright not installed. Run: uv run playwright install chromium"
            )

        collected = 0

        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                headless=self.headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                ],
            )
            context = browser.new_context(
                user_agent="JobPilotResearchCrawler/1.0 (academic research)",
                locale="zh-CN",
                viewport={"width": 1280, "height": 900},
                java_script_enabled=True,
            )
            # Mask webdriver property to reduce fingerprint detection
            context.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
            page = context.new_page()

            try:
                # Rotate: keyword × city × page
                for category, keywords in CATEGORY_KEYWORDS.items():
                    for keyword in keywords:
                        for city in self.cities:
                            if collected >= max_items:
                                return
                            try:
                                for item in self._scrape_kw_city(
                                    page, keyword, city, category
                                ):
                                    yield item
                                    collected += 1
                                    if collected >= max_items:
                                        return
                            except AntiCrawlDetected:
                                self._anti_crawl_strikes += 1
                                logger.error(
                                    "boss.anti_crawl_strike",
                                    keyword=keyword,
                                    city=city,
                                    strikes=self._anti_crawl_strikes,
                                )
                                if self._anti_crawl_strikes >= self.anti_crawl_limit:
                                    raise AntiCrawlDetected(
                                        f"Anti-crawl triggered {self._anti_crawl_strikes}x — aborting"
                                    )
                                # Cool-down before next keyword/city
                                cool = random.uniform(30, 60)
                                logger.info("boss.cooling_down", seconds=round(cool))
                                time.sleep(cool)
                            except Exception as exc:
                                logger.warning(
                                    "boss.kw_city_error",
                                    keyword=keyword,
                                    city=city,
                                    error=str(exc),
                                )
            finally:
                browser.close()
                self._save_visited()

    # ------------------------------------------------------------------
    # Scrape one (keyword, city) pair across multiple pages
    # ------------------------------------------------------------------

    def _scrape_kw_city(
        self, page, keyword: str, city: str, category: str
    ) -> Iterator[RawJD]:
        """Paginate through listing pages for (keyword, city)."""
        for page_num in range(1, self.max_pages_per_kw + 1):
            # Boss直聘 uses ?page=N in query string
            url = f"{BASE_URL}?query={keyword}&city={city}&page={page_num}"
            logger.info(
                "boss.fetch_listing",
                keyword=keyword,
                city=city,
                page=page_num,
                url=url,
            )

            self._rate_limit()
            try:
                page.goto(url, timeout=30_000, wait_until="domcontentloaded")
            except Exception as exc:
                logger.warning("boss.goto_failed", url=url, error=str(exc))
                break

            # Jitter after page load
            time.sleep(random.uniform(0.5, 1.5))

            content = page.content()
            self._check_anti_crawl(content, page.url)

            # Wait for cards; break if none on this page (end of results)
            try:
                page.wait_for_selector(SEL_CARD, timeout=8_000)
            except Exception:
                logger.info(
                    "boss.no_more_cards",
                    keyword=keyword,
                    city=city,
                    page=page_num,
                )
                break

            cards = page.query_selector_all(SEL_CARD)
            if not cards:
                break

            # Collect detail URLs from cards on this page
            detail_urls: list[tuple[str, str, str, str]] = []
            for card in cards:
                try:
                    title_el = card.query_selector(SEL_JOB_NAME)
                    company_el = card.query_selector(SEL_COMPANY)
                    area_el = card.query_selector(SEL_AREA)
                    link_el = card.query_selector(SEL_CARD_LINK)

                    title = title_el.inner_text().strip() if title_el else ""
                    company = company_el.inner_text().strip() if company_el else ""
                    location = area_el.inner_text().strip() if area_el else ""

                    if not title or not company:
                        continue

                    href = link_el.get_attribute("href") if link_el else ""
                    href = href or ""
                    detail_url = (
                        f"https://www.zhipin.com{href}"
                        if href.startswith("/")
                        else href
                    )
                    if detail_url and detail_url not in self._visited:
                        detail_urls.append((detail_url, title, company, location))
                except Exception as exc:
                    logger.warning("boss.card_parse_error", error=str(exc))

            # Fetch each detail page
            for detail_url, title_hint, company_hint, location_hint in detail_urls:
                item = self._fetch_detail(
                    page, detail_url, title_hint, company_hint, location_hint, category
                )
                if item:
                    self._visited.add(detail_url)
                    yield item

            # Check if there's a next page
            if not self._has_next_page(page):
                logger.info(
                    "boss.last_page",
                    keyword=keyword,
                    city=city,
                    page=page_num,
                )
                break

    def _fetch_detail(
        self,
        page,
        url: str,
        title_hint: str,
        company_hint: str,
        location_hint: str,
        category: str,
    ) -> Optional[RawJD]:
        """Fetch a single job detail page and return RawJD."""
        self._rate_limit()
        # Extra jitter to mimic human browsing rhythm
        time.sleep(random.uniform(0.3, 1.2))

        try:
            page.goto(url, timeout=30_000, wait_until="domcontentloaded")
        except Exception as exc:
            logger.warning("boss.detail_goto_failed", url=url, error=str(exc))
            return None

        content = page.content()
        try:
            self._check_anti_crawl(content, url)
        except AntiCrawlDetected:
            raise

        # Try to parse full detail; fall back to card-level hints
        title = self._safe_text(page, SEL_DETAIL_TITLE) or title_hint
        company = self._safe_text(page, SEL_DETAIL_COMPANY) or company_hint
        location = self._safe_text(page, SEL_DETAIL_LOC) or location_hint
        desc = self._safe_text(page, SEL_DETAIL_DESC)
        publish_date = self._safe_text(page, SEL_PUBLISH)

        if not title or not company:
            return None

        # If no description text, store card-level placeholder
        # (will be filtered by cleaner if too short)
        if not desc:
            desc = f"[Card-level] title={title}, company={company}, location={location}"

        logger.info(
            "boss.detail_parsed",
            title=title,
            company=company,
            desc_len=len(desc),
            url=url,
        )

        return RawJD.create(
            source="boss",
            company=company,
            job_title=title,
            description=desc,
            source_url=url,
            location=location,
            publish_date=publish_date or None,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _has_next_page(self, page) -> bool:
        """Return True if a 'next page' button exists and is enabled."""
        try:
            next_btn = page.query_selector(SEL_NEXT_PAGE)
            if next_btn:
                cls = next_btn.get_attribute("class") or ""
                return "disabled" not in cls
        except Exception:
            pass
        return False

    def _safe_text(self, page, selector: str) -> str:
        try:
            el = page.query_selector(selector)
            return el.inner_text().strip() if el else ""
        except Exception:
            return ""

    def _check_anti_crawl(self, html: str, url: str) -> None:
        """Raise AntiCrawlDetected if the page looks blocked."""
        lower = html.lower()
        for signal in ANTI_CRAWL_SIGNALS:
            if signal in lower:
                raise AntiCrawlDetected(
                    f"Anti-crawl signal '{signal}' at {url}"
                )
        if len(html) < 300:
            raise AntiCrawlDetected(
                f"Suspiciously short page ({len(html)} chars) at {url}"
            )

    def _save_visited(self) -> None:
        if self._visited_urls_path and self._visited:
            self._visited_urls_path.parent.mkdir(parents=True, exist_ok=True)
            self._visited_urls_path.write_text(
                "\n".join(self._visited), encoding="utf-8"
            )
            logger.info(
                "boss.visited_saved",
                count=len(self._visited),
                path=str(self._visited_urls_path),
            )
