"""
JD Cleaner: RawJD → CleanJD

Cleaning pipeline:
1. Merge description + requirements fields
2. Strip HTML tags, full-width spaces, excessive newlines
3. Remove contact info (email, phone, salary numbers)
4. Language detection (zh / en / mixed)
5. Length filter: 200 ≤ len ≤ 2000
6. Exact dedup: (company, job_title) key hash
7. Near-dedup: SimHash with Hamming distance ≤ 3
8. Output CleanJD to JSONL
"""

import json
import re
import unicodedata
from pathlib import Path
from typing import Iterator, Optional

import structlog
from bs4 import BeautifulSoup

from kb_builder.schema import CleanJD, RawJD

logger = structlog.get_logger(__name__)

# -----------------------------------------------------------------------
# Compiled regex patterns
# -----------------------------------------------------------------------
RE_EMAIL = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
RE_PHONE_CN = re.compile(r"1[3-9]\d{9}")
RE_PHONE_INTL = re.compile(r"\+?\d[\d\s\-().]{7,}\d")
RE_SALARY = re.compile(r"\d+[kKwW万千百][-~到至]\d+[kKwW万千百]?")
RE_MULTI_NEWLINE = re.compile(r"\n{3,}")
RE_FULL_WIDTH_SPACE = re.compile(r"[\u3000\u00a0\u2002\u2003\u2009]")
RE_URL = re.compile(r"https?://\S+")

# SimHash import (graceful fallback if not installed)
try:
    from simhash import Simhash

    SIMHASH_AVAILABLE = True
except ImportError:
    SIMHASH_AVAILABLE = False
    logger.warning("simhash not installed — near-dedup disabled")


# -----------------------------------------------------------------------
# Language detection
# -----------------------------------------------------------------------

def detect_language(text: str) -> str:
    """
    Simple rule-based language detection.
    Returns 'zh', 'en', or 'mixed'.
    """
    if not text:
        return "mixed"
    total = len(text)
    zh_chars = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    en_chars = sum(1 for c in text if c.isascii() and c.isalpha())
    zh_ratio = zh_chars / total
    en_ratio = en_chars / total
    if zh_ratio > 0.3:
        return "zh"
    if en_ratio > 0.5:
        return "en"
    return "mixed"


# -----------------------------------------------------------------------
# Text normalization helpers
# -----------------------------------------------------------------------

def strip_html(text: str) -> str:
    soup = BeautifulSoup(text, "lxml")
    return soup.get_text(separator="\n")


def normalize_whitespace(text: str) -> str:
    text = RE_FULL_WIDTH_SPACE.sub(" ", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = RE_MULTI_NEWLINE.sub("\n\n", text)
    lines = [l.strip() for l in text.splitlines()]
    return "\n".join(l for l in lines if l)


def remove_pii(text: str) -> str:
    """Remove emails, phone numbers, salary ranges, and URLs."""
    text = RE_EMAIL.sub("", text)
    text = RE_PHONE_CN.sub("", text)
    text = RE_PHONE_INTL.sub("", text)
    text = RE_SALARY.sub("", text)
    text = RE_URL.sub("", text)
    return text


def clean_text(raw: str) -> str:
    text = strip_html(raw)
    text = normalize_whitespace(text)
    text = remove_pii(text)
    # Normalize unicode (NFC)
    text = unicodedata.normalize("NFC", text)
    return text.strip()


# -----------------------------------------------------------------------
# Dedup helpers
# -----------------------------------------------------------------------

def exact_key(jd: RawJD) -> str:
    return f"{jd.company.lower().strip()}|{jd.job_title.lower().strip()}"


def _simhash_value(text: str) -> Optional[int]:
    if not SIMHASH_AVAILABLE:
        return None
    try:
        return Simhash(text).value
    except (OverflowError, Exception):
        # SimHash can fail on texts with very few unique tokens; skip near-dedup
        return None


def hamming_distance(a: int, b: int) -> int:
    x = a ^ b
    count = 0
    while x:
        count += x & 1
        x >>= 1
    return count


# -----------------------------------------------------------------------
# Main cleaner class
# -----------------------------------------------------------------------

class JDCleaner:
    """
    Transform an iterable of RawJD into cleaned, deduplicated CleanJD records.

    Usage:
        cleaner = JDCleaner()
        clean_items = list(cleaner.clean(raw_items))
        cleaner.write_jsonl(clean_items, Path("data/clean/jd_clean.jsonl"))
    """

    def __init__(
        self,
        min_len: int = 200,
        max_len: int = 2000,
        simhash_threshold: int = 3,
    ) -> None:
        self.min_len = min_len
        self.max_len = max_len
        self.simhash_threshold = simhash_threshold

        self._exact_seen: set[str] = set()
        self._simhash_seen: list[tuple[int, str]] = []  # (hash_val, jd_id)

        self.stats = {
            "total_input": 0,
            "passed": 0,
            "dropped_too_short": 0,
            "dropped_too_long": 0,
            "dropped_exact_dup": 0,
            "dropped_near_dup": 0,
        }

    def reset(self) -> None:
        self._exact_seen.clear()
        self._simhash_seen.clear()
        for k in self.stats:
            self.stats[k] = 0

    def clean(self, items: Iterator[RawJD]) -> Iterator[CleanJD]:
        """Yield CleanJD records after applying the full cleaning pipeline."""
        for raw in items:
            self.stats["total_input"] += 1
            result = self._process_one(raw)
            if result is not None:
                self.stats["passed"] += 1
                yield result

        dup_rate = (
            (self.stats["dropped_exact_dup"] + self.stats["dropped_near_dup"])
            / max(1, self.stats["total_input"])
        )
        logger.info(
            "cleaner.done",
            **self.stats,
            dup_rate_pct=round(dup_rate * 100, 2),
        )

    def _process_one(self, raw: RawJD) -> Optional[CleanJD]:
        # 1. Merge description + requirements
        parts = [raw.description or ""]
        if raw.requirements:
            parts.append(raw.requirements)
        merged = "\n\n".join(p for p in parts if p.strip())

        # 2–3. Strip HTML, normalize, remove PII
        text = clean_text(merged)

        # 4. Language detection
        language = detect_language(text)

        # 5. Length filter
        if len(text) < self.min_len:
            self.stats["dropped_too_short"] += 1
            logger.debug("cleaner.drop.too_short", jd_id=raw.jd_id, len=len(text))
            return None
        if len(text) > self.max_len:
            # Truncate instead of discard, then re-check
            text = text[: self.max_len]

        # 6. Exact dedup
        key = exact_key(raw)
        if key in self._exact_seen:
            self.stats["dropped_exact_dup"] += 1
            logger.debug("cleaner.drop.exact_dup", jd_id=raw.jd_id, key=key)
            return None
        self._exact_seen.add(key)

        # 7. Near-dedup via SimHash
        sh_val = _simhash_value(text)
        if sh_val is not None:
            for existing_val, existing_id in self._simhash_seen:
                if hamming_distance(sh_val, existing_val) <= self.simhash_threshold:
                    self.stats["dropped_near_dup"] += 1
                    logger.debug(
                        "cleaner.drop.near_dup",
                        jd_id=raw.jd_id,
                        similar_to=existing_id,
                    )
                    return None
            self._simhash_seen.append((sh_val, raw.jd_id))

        # Propagate category: prefer pre-assigned _category attr (from local_loader),
        # then fall back to the classifier on job_title.
        category = raw.__dict__.get("_category")
        if category is None:
            try:
                from kb_builder.cleaners.category_classifier import classify  # noqa: PLC0415
                category = classify(raw.job_title)
            except Exception:
                category = None

        return CleanJD(
            jd_id=raw.jd_id,
            source=raw.source,
            source_url=raw.source_url,
            crawled_at=raw.crawled_at,
            company=raw.company,
            job_title=raw.job_title,
            location=raw.location,
            jd_text=text,
            char_length=len(text),
            language=language,
            category=category,
        )

    # ------------------------------------------------------------------
    # I/O helpers
    # ------------------------------------------------------------------

    @staticmethod
    def load_raw_jsonl(path: Path) -> Iterator[RawJD]:
        """Load RawJD records from a JSONL file."""
        with path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        yield RawJD.model_validate_json(line)
                    except Exception as exc:
                        logger.warning("load_raw.parse_error", error=str(exc))

    @staticmethod
    def load_raw_dir(dir_path: Path) -> Iterator[RawJD]:
        """Load all *.jsonl files from a directory."""
        for p in sorted(dir_path.glob("*.jsonl")):
            logger.info("load_raw.file", path=str(p))
            yield from JDCleaner.load_raw_jsonl(p)

    @staticmethod
    def write_jsonl(items: list[CleanJD], output: Path) -> None:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", encoding="utf-8") as f:
            for item in items:
                f.write(item.model_dump_json() + "\n")
        logger.info("cleaner.write_done", path=str(output), count=len(items))
