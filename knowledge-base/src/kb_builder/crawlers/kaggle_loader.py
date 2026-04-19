"""
Kaggle dataset fallback loader.

Loads pre-downloaded Kaggle CSV files and maps them to RawJD schema.
This is the recommended path when live crawlers are blocked.

Supported datasets:
  - arashnic/jobs-data-set        → jobs.csv
  - gauravduttakiit/it-job-dataset → it_jobs.csv
  - kaustubhdhote/linkedin-jobs-dataset → linkedin_jobs.csv

Field mapping documentation:
  arashnic/jobs-data-set:
    Title        → job_title
    Company      → company
    Location     → location
    Job Description → description
    (no URL field → source_url = None)

  gauravduttakiit/it-job-dataset:
    Job Title    → job_title
    Company Name → company
    Location     → location
    Job Description → description

  kaustubhdhote/linkedin-jobs-dataset:
    title        → job_title
    company_name → company
    location     → location
    description  → description
    job_posting_url → source_url

Usage:
    loader = KaggleLoader()
    for jd in loader.load_from_csv("~/Downloads/jobs.csv", source_tag="kaggle"):
        process(jd)
"""

import csv
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Iterator, Optional

import structlog

from kb_builder.crawlers.base import BaseCrawler
from kb_builder.schema import RawJD

logger = structlog.get_logger(__name__)

# Each entry: (csv_field, required)
FIELD_MAPS: dict[str, dict[str, tuple[str, bool]]] = {
    "arashnic": {
        "job_title": ("Title", True),
        "company": ("Company", True),
        "location": ("Location", False),
        "description": ("Job Description", True),
        "source_url": ("", False),
    },
    "gauravduttakiit": {
        "job_title": ("Job Title", True),
        "company": ("Company Name", True),
        "location": ("Location", False),
        "description": ("Job Description", True),
        "source_url": ("", False),
    },
    "linkedin": {
        "job_title": ("title", True),
        "company": ("company_name", True),
        "location": ("location", False),
        "description": ("description", True),
        "source_url": ("job_posting_url", False),
    },
    # Generic fallback: tries common column names automatically
    "generic": {
        "job_title": ("", True),
        "company": ("", True),
        "location": ("", False),
        "description": ("", True),
        "source_url": ("", False),
    },
}

GENERIC_TITLE_COLS = ["title", "job_title", "position", "job title", "Title"]
GENERIC_COMPANY_COLS = ["company", "company_name", "employer", "Company", "Company Name"]
GENERIC_DESC_COLS = [
    "description",
    "job_description",
    "Job Description",
    "job description",
    "summary",
    "details",
]
GENERIC_LOC_COLS = ["location", "city", "Location", "City"]
GENERIC_URL_COLS = ["url", "job_url", "link", "job_posting_url", "source_url"]


def _detect_map(headers: list[str]) -> dict[str, str]:
    """Auto-detect column mapping from header names."""
    lower_map = {h.lower(): h for h in headers}

    def find(candidates: list[str]) -> str:
        for c in candidates:
            if c in headers:
                return c
            if c.lower() in lower_map:
                return lower_map[c.lower()]
        return ""

    return {
        "job_title": find(GENERIC_TITLE_COLS),
        "company": find(GENERIC_COMPANY_COLS),
        "description": find(GENERIC_DESC_COLS),
        "location": find(GENERIC_LOC_COLS),
        "source_url": find(GENERIC_URL_COLS),
    }


class KaggleLoader(BaseCrawler):
    """Load RawJD records from a local Kaggle CSV file."""

    source_name = "kaggle"

    def __init__(self, checkpoint_path: Optional[Path] = None) -> None:
        super().__init__(
            rate_limit_seconds=0,  # no network requests
            checkpoint_path=checkpoint_path,
        )
        self._csv_path: Optional[Path] = None
        self._dataset_hint: str = "generic"

    def configure(self, csv_path: str, dataset_hint: str = "generic") -> "KaggleLoader":
        self._csv_path = Path(csv_path).expanduser()
        self._dataset_hint = dataset_hint
        return self

    def _fetch_items(self, max_items: int) -> Iterator[RawJD]:
        if self._csv_path is None:
            raise ValueError("Call configure(csv_path) before crawl()")
        yield from self.load_from_csv(
            str(self._csv_path), self._dataset_hint, max_items
        )

    def load_from_csv(
        self,
        path: str,
        source_tag: str = "kaggle",
        max_items: int = 10_000,
    ) -> Iterator[RawJD]:
        """
        Load RawJD records from a CSV file.

        Args:
            path: Path to the CSV file (local).
            source_tag: Tag used in RawJD.source field (always 'kaggle').
            max_items: Maximum number of records to yield.
        """
        csv_path = Path(path).expanduser()
        if not csv_path.exists():
            raise FileNotFoundError(f"CSV not found: {csv_path}")

        logger.info("kaggle.load_start", path=str(csv_path))
        now = datetime.now(UTC)
        count = 0

        with csv_path.open(encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                raise ValueError("CSV has no headers")

            headers = list(reader.fieldnames)
            col_map = _detect_map(headers)

            logger.info(
                "kaggle.columns_detected",
                mapping=col_map,
                all_headers=headers[:10],
            )

            for row in reader:
                if count >= max_items:
                    break
                try:
                    item = self._row_to_raw_jd(row, col_map, now)
                    if item:
                        yield item
                        count += 1
                        logger.info(
                            "kaggle.item",
                            jd_id=item.jd_id,
                            title=item.job_title,
                            n=count,
                        )
                except Exception as exc:
                    logger.warning("kaggle.row_error", error=str(exc))

        logger.info("kaggle.load_done", total=count, path=str(csv_path))

    def _row_to_raw_jd(
        self,
        row: dict,
        col_map: dict[str, str],
        crawled_at: datetime,
    ) -> Optional[RawJD]:
        def get(field: str) -> str:
            col = col_map.get(field, "")
            return str(row.get(col, "") or "").strip()

        title = get("job_title")
        company = get("company")
        description = get("description")

        if not title or not company or not description:
            return None

        if len(description) < 50:
            return None

        return RawJD.create(
            source="kaggle",
            company=company,
            job_title=title,
            description=description,
            source_url=get("source_url") or None,
            location=get("location") or None,
            crawled_at=crawled_at,
        )
