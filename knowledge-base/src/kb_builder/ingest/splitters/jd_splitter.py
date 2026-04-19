"""
JD section-aware splitter.

Strategy:
  1. Detect structural headings (岗位职责 / 任职要求 / 加分项 / etc.) via regex.
  2. Split into 3-5 semantically coherent chunks labelled with chunk_type.
  3. Fallback: if no headings found, slide a 400-char window with 50-char overlap,
     labelling all chunks chunk_type="full".

Output: list[JDChunk] — each chunk ready to embed and insert into jd_kb.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from kb_builder.labeling.schema import LabeledJD

# ---------------------------------------------------------------------------
# Section header regex patterns
# ---------------------------------------------------------------------------

SECTION_PATTERNS: dict[str, str] = {
    "responsibilities": (
        r"(?:岗位职责|工作内容|职位描述|工作职责|主要职责"
        r"|Responsibilities|Job\s+Description|Job\s+Duties|Key\s+Responsibilities)[:：]?"
    ),
    "requirements": (
        r"(?:任职要求|岗位要求|职位要求|基本要求|候选人要求"
        r"|Requirements|Qualifications|What\s+We\s+Need|You\s+Should\s+Have)[:：]?"
    ),
    "perks": (
        r"(?:加分项|优先考虑|优先条件|Nice\s+to\s+have|Preferred|Plus|Bonus\s+Points"
        r"|额外加分)[:：]?"
    ),
    "benefits": (
        r"(?:薪资福利|员工福利|薪酬福利|我们提供|公司福利|Benefits|What\s+We\s+Offer"
        r"|Compensation|Perks)[:：]?"
    ),
}

_COMPILED_PATTERNS: dict[str, re.Pattern] = {
    key: re.compile(pat, re.IGNORECASE)
    for key, pat in SECTION_PATTERNS.items()
}

# Fallback chunking constants
_FALLBACK_CHUNK_SIZE = 400
_FALLBACK_OVERLAP = 50
_MIN_CHUNK_LEN = 10


@dataclass
class JDChunk:
    doc_id: str
    text: str
    source_id: str
    chunk_index: int
    chunk_type: str          # responsibilities | requirements | perks | benefits | full

    # Metadata from the parent LabeledJD
    company: str = ""
    position: str = ""
    location: str = ""
    level: str = ""
    job_type: str = ""
    sub_type: str = ""
    locale: str = ""
    channel: str = ""


def _find_section_boundaries(text: str) -> list[tuple[int, str]]:
    """
    Scan text for section headers and return list of (char_pos, chunk_type)
    sorted by position.
    """
    hits: list[tuple[int, str]] = []
    for chunk_type, pattern in _COMPILED_PATTERNS.items():
        for m in pattern.finditer(text):
            hits.append((m.start(), chunk_type))
    # Sort by position
    hits.sort(key=lambda x: x[0])
    return hits


def _fallback_chunks(text: str, source_id: str) -> list[tuple[str, str]]:
    """Slide a fixed-size window over text, yielding (text_slice, 'full')."""
    chunks: list[tuple[str, str]] = []
    start = 0
    while start < len(text):
        end = start + _FALLBACK_CHUNK_SIZE
        chunk = text[start:end].strip()
        if len(chunk) >= _MIN_CHUNK_LEN:
            chunks.append((chunk, "full"))
        start += _FALLBACK_CHUNK_SIZE - _FALLBACK_OVERLAP
    return chunks if chunks else [(text.strip(), "full")]


def split_jd(jd: LabeledJD) -> list[JDChunk]:
    """
    Split a LabeledJD into semantically coherent JDChunk objects.

    Falls back to fixed-size chunking if no section headers are found.
    Always produces at least one chunk (the whole text as chunk_type='full').
    """
    text = jd.jd_text.strip()
    boundaries = _find_section_boundaries(text)

    # Extract label metadata
    labels = jd.labels
    meta = dict(
        source_id=jd.jd_id,
        company="",          # LabeledJD doesn't carry company; enriched from CleanJD elsewhere
        position="",
        location="",
        level=labels.level,
        job_type=labels.job_type,
        sub_type=labels.sub_type,
        locale=labels.locale,
        channel=labels.channel,
    )

    raw_pairs: list[tuple[str, str]]  # (text, chunk_type)

    if len(boundaries) >= 2:
        # Section-aware split
        raw_pairs = []
        for i, (pos, chunk_type) in enumerate(boundaries):
            next_pos = boundaries[i + 1][0] if i + 1 < len(boundaries) else len(text)
            chunk_text = text[pos:next_pos].strip()
            # Strip the heading line itself to avoid repeating it in the chunk text
            first_newline = chunk_text.find("\n")
            if first_newline > 0:
                chunk_text = chunk_text[first_newline:].strip()
            if len(chunk_text) >= _MIN_CHUNK_LEN:
                raw_pairs.append((chunk_text, chunk_type))

        # If section bodies are too long, sub-split them at _FALLBACK_CHUNK_SIZE
        expanded: list[tuple[str, str]] = []
        for chunk_text, chunk_type in raw_pairs:
            if len(chunk_text) > _FALLBACK_CHUNK_SIZE * 2:
                sub = _fallback_chunks(chunk_text, jd.jd_id)
                expanded.extend([(t, chunk_type) for t, _ in sub])
            else:
                expanded.append((chunk_text, chunk_type))
        raw_pairs = expanded

        # Prepend any text before the first section as a "responsibilities" chunk
        preamble = text[: boundaries[0][0]].strip()
        if len(preamble) >= _MIN_CHUNK_LEN:
            raw_pairs.insert(0, (preamble, "responsibilities"))
    else:
        raw_pairs = _fallback_chunks(text, jd.jd_id)

    chunks: list[JDChunk] = []
    for idx, (chunk_text, chunk_type) in enumerate(raw_pairs):
        if not chunk_text:
            continue
        chunks.append(
            JDChunk(
                doc_id=f"jd-{jd.jd_id}-{idx}",
                text=chunk_text,
                chunk_index=idx,
                chunk_type=chunk_type,
                **meta,
            )
        )
    return chunks
