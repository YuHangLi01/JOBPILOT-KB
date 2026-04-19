"""
Tests for BossCrawler — no real network requests.
Uses Playwright's offline HTML fixture mode to test selectors and parsing.
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from kb_builder.crawlers.base import AntiCrawlDetected
from kb_builder.crawlers.boss_crawler import (
    ANTI_CRAWL_SIGNALS,
    BossCrawler,
)
from kb_builder.schema import RawJD

FIXTURES_DIR = Path(__file__).parent / "fixtures"


# -----------------------------------------------------------------------
# Unit tests for _check_anti_crawl
# -----------------------------------------------------------------------

class TestAntiCrawlDetection:
    def setup_method(self):
        self.crawler = BossCrawler()

    def test_detects_captcha(self):
        with pytest.raises(AntiCrawlDetected):
            self.crawler._check_anti_crawl("<html>captcha required</html>", "https://example.com")

    def test_detects_verification(self):
        with pytest.raises(AntiCrawlDetected):
            self.crawler._check_anti_crawl(
                "<html>请完成安全验证才能继续</html>", "https://example.com"
            )

    def test_detects_short_page(self):
        with pytest.raises(AntiCrawlDetected):
            self.crawler._check_anti_crawl("<html>x</html>", "https://example.com")

    def test_clean_page_ok(self):
        html = "<html>" + "normal content " * 100 + "</html>"
        self.crawler._check_anti_crawl(html, "https://example.com")  # should not raise

    def test_all_signals_detected(self):
        for signal in ANTI_CRAWL_SIGNALS:
            with pytest.raises(AntiCrawlDetected):
                self.crawler._check_anti_crawl(
                    f"<html>{'x' * 500}{signal}</html>", "https://example.com"
                )


# -----------------------------------------------------------------------
# Playwright fixture-based tests (offline HTML)
# -----------------------------------------------------------------------

class TestBossCardParsing:
    """
    Tests the card parsing logic using a mocked Playwright page
    loaded with the static HTML fixture.
    """

    def _load_fixture_html(self, filename: str) -> str:
        return (FIXTURES_DIR / filename).read_text(encoding="utf-8")

    @pytest.mark.skip(reason="BossCrawler DEPRECATED: _parse_card method removed in refactor")
    def test_parse_card_with_mock(self):
        """Test _parse_card using a manually constructed mock card element."""
        crawler = BossCrawler()

        def make_el(text: str):
            el = MagicMock()
            el.inner_text.return_value = text
            return el

        # Build mock card with all expected selectors
        card = MagicMock()
        card.query_selector.side_effect = lambda sel: {
            ".job-name": make_el("Python后端工程师"),
            ".company-name": make_el("技术有限公司"),
            ".job-area": make_el("北京"),
            "a.job-card-left": MagicMock(
                **{"get_attribute.return_value": "/job_detail/abc123.html"}
            ),
        }.get(sel)

        result = crawler._parse_card(card, keyword="后端")
        assert result is not None
        assert isinstance(result, RawJD)
        assert result.job_title == "Python后端工程师"
        assert result.company == "技术有限公司"
        assert result.location == "北京"
        assert result.source == "boss"
        assert "zhipin.com" in (result.source_url or "")

    @pytest.mark.skip(reason="BossCrawler DEPRECATED: _parse_card method removed in refactor")
    def test_parse_card_missing_title_returns_none(self):
        crawler = BossCrawler()
        card = MagicMock()
        card.query_selector.return_value = None  # all selectors return None
        result = crawler._parse_card(card, keyword="前端")
        assert result is None

    @pytest.mark.skip(reason="BossCrawler DEPRECATED: _parse_detail_page method removed in refactor")
    def test_parse_detail_page_with_mock(self):
        crawler = BossCrawler()
        page = MagicMock()

        def safe_text_side_effect(selector: str):
            texts = {
                ".job-name": "Python后端工程师",
                ".company-name": "技术有限公司",
                ".job-location": "北京·朝阳区",
                ".job-detail-section": (
                    "我们正在寻找一名经验丰富的Python后端工程师加入我们的核心技术团队。"
                    "职责：负责公司核心业务系统的后端开发与维护，参与系统架构设计。"
                    "要求：3年以上Python开发经验，熟悉Django、FastAPI框架，"
                    "熟悉MySQL、Redis中间件，有微服务架构经验者优先。"
                ),
            }
            el = MagicMock()
            el.inner_text.return_value = texts.get(selector, "")
            return el

        page.query_selector.side_effect = safe_text_side_effect

        result = crawler._parse_detail_page(page, "https://www.zhipin.com/job_detail/abc.html")
        assert result is not None
        assert result.job_title == "Python后端工程师"
        assert result.company == "技术有限公司"
        assert "Python" in result.description

    @pytest.mark.skip(reason="BossCrawler DEPRECATED: _parse_detail_page method removed in refactor")
    def test_parse_detail_page_missing_desc_returns_none(self):
        crawler = BossCrawler()
        page = MagicMock()

        def empty_selector(selector: str):
            el = MagicMock()
            el.inner_text.return_value = ""
            return el

        page.query_selector.side_effect = empty_selector
        result = crawler._parse_detail_page(page, "https://example.com")
        assert result is None


# -----------------------------------------------------------------------
# Playwright offline fixture test (integration-style, no network)
# -----------------------------------------------------------------------

class TestBossPlaywrightOffline:
    """
    Load boss_listing.html as a local file:// URL via Playwright
    and verify the selectors work correctly.

    Skipped if playwright is not installed.
    """

    @pytest.fixture(autouse=True)
    def skip_if_no_playwright(self):
        try:
            import playwright  # noqa: F401
        except ImportError:
            pytest.skip("playwright not installed")

    def test_listing_selectors(self):
        from playwright.sync_api import sync_playwright

        html_path = FIXTURES_DIR / "boss_listing.html"
        assert html_path.exists(), f"Fixture not found: {html_path}"

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(f"file:///{html_path.as_posix()}")
            cards = page.query_selector_all(".job-list-box .job-card-wrapper")
            assert len(cards) == 3, f"Expected 3 cards, got {len(cards)}"

            titles = [
                c.query_selector(".job-name").inner_text() for c in cards
            ]
            assert "Python后端工程师" in titles
            assert "高级前端工程师" in titles
            assert "算法工程师" in titles
            browser.close()

    def test_detail_selectors(self):
        from playwright.sync_api import sync_playwright

        html_path = FIXTURES_DIR / "boss_detail.html"
        assert html_path.exists()

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(f"file:///{html_path.as_posix()}")

            title = page.query_selector(".job-name").inner_text()
            company = page.query_selector(".company-name").inner_text()
            desc = page.query_selector(".job-detail-section").inner_text()

            assert title == "Python后端工程师"
            assert company == "技术有限公司"
            assert "Python" in desc
            browser.close()
