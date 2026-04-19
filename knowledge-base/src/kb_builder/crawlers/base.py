"""
Abstract base crawler with rate-limiting, retry, and checkpoint support.

All concrete crawlers must implement `crawl(max_items) -> Iterator[RawJD]`.
"""

import json
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterator, Optional

import structlog
from tenacity import (
    RetryError,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from kb_builder.schema import RawJD

logger = structlog.get_logger(__name__)

CHECKPOINT_EVERY = 50  # flush to disk every N items


class AntiCrawlDetected(Exception):
    """Raised when anti-crawl measures are triggered (CAPTCHA, 403, etc.)."""


class CrawlerError(Exception):
    """Generic non-recoverable crawler error."""


class BaseCrawler(ABC):
    """
    Abstract base for all JD crawlers.

    Subclasses implement `_fetch_items` which is called by the public
    `crawl()` iterator. Rate-limiting and retry logic lives here.
    """

    source_name: str = "base"
    rate_limit_seconds: float = 3.0

    def __init__(
        self,
        rate_limit_seconds: float = 3.0,
        max_retries: int = 3,
        checkpoint_path: Optional[Path] = None,
    ) -> None:
        self.rate_limit_seconds = rate_limit_seconds
        self.max_retries = max_retries
        self.checkpoint_path = checkpoint_path
        self._last_request_time: float = 0.0
        self._buffer: list[RawJD] = []
        self._total_fetched: int = 0

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def crawl(self, max_items: int) -> Iterator[RawJD]:
        """
        Yield up to `max_items` RawJD records.

        Handles rate-limiting between requests and periodic checkpointing.
        Raises AntiCrawlDetected immediately so callers can switch sources.
        """
        logger.info("crawl.start", source=self.source_name, max_items=max_items)
        count = 0
        try:
            for item in self._fetch_items(max_items):
                self._rate_limit()
                yield item
                count += 1
                self._buffer.append(item)
                self._total_fetched += 1
                logger.info(
                    "crawl.item",
                    source=self.source_name,
                    jd_id=item.jd_id,
                    title=item.job_title,
                    n=count,
                )
                if len(self._buffer) >= CHECKPOINT_EVERY:
                    self._flush_checkpoint()
                if count >= max_items:
                    break
        except AntiCrawlDetected:
            logger.error(
                "crawl.anti_crawl_detected",
                source=self.source_name,
                fetched_so_far=count,
            )
            self._flush_checkpoint()
            raise
        except Exception as exc:
            logger.warning(
                "crawl.error",
                source=self.source_name,
                error=str(exc),
                fetched_so_far=count,
            )
            self._flush_checkpoint()
            raise CrawlerError(str(exc)) from exc
        finally:
            self._flush_checkpoint()
            logger.info("crawl.done", source=self.source_name, total=count)

    # ------------------------------------------------------------------
    # Abstract: subclasses implement this
    # ------------------------------------------------------------------

    @abstractmethod
    def _fetch_items(self, max_items: int) -> Iterator[RawJD]:
        """Yield raw JD items from the source. Must respect max_items."""

    # ------------------------------------------------------------------
    # Retry decorator helper (used by subclasses for individual page fetches)
    # ------------------------------------------------------------------

    def _make_retry(self):
        """Return a tenacity retry decorator appropriate for this crawler."""
        return retry(
            retry=retry_if_exception_type(Exception),
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=30),
            reraise=True,
        )

    # ------------------------------------------------------------------
    # Rate limiting
    # ------------------------------------------------------------------

    def _rate_limit(self) -> None:
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < self.rate_limit_seconds:
            time.sleep(self.rate_limit_seconds - elapsed)
        self._last_request_time = time.monotonic()

    # ------------------------------------------------------------------
    # Checkpoint
    # ------------------------------------------------------------------

    def _flush_checkpoint(self) -> None:
        if not self._buffer or self.checkpoint_path is None:
            self._buffer.clear()
            return
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        with self.checkpoint_path.open("a", encoding="utf-8") as f:
            for item in self._buffer:
                f.write(item.model_dump_json(exclude={"raw_html"}) + "\n")
        logger.info(
            "crawl.checkpoint",
            path=str(self.checkpoint_path),
            flushed=len(self._buffer),
        )
        self._buffer.clear()
