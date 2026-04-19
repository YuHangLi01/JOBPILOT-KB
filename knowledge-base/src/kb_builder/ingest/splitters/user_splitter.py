"""
User resume Markdown-header splitter.

Strategy:
  1. Use langchain_text_splitters.MarkdownHeaderTextSplitter to cut the resume
     at H1/H2/H3 boundaries, preserving the section header as metadata.
  2. If a section is still too long (> MAX_SECTION_LEN chars), apply a secondary
     sliding-window split with SECONDARY_CHUNK_SIZE / overlap.
  3. Always produce at least one chunk (whole text) if headers aren't found.

Output: list[UserChunk] — each chunk ready to embed and insert into user_kb.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

try:
    from langchain_text_splitters import MarkdownHeaderTextSplitter
    _HAS_LANGCHAIN = True
except ImportError:
    _HAS_LANGCHAIN = False

MAX_SECTION_LEN = 600
SECONDARY_CHUNK_SIZE = 500
SECONDARY_OVERLAP = 60
MIN_CHUNK_LEN = 20

_HEADERS_TO_SPLIT_ON = [
    ("#", "h1"),
    ("##", "h2"),
    ("###", "h3"),
]


@dataclass
class UserChunk:
    doc_id: str
    text: str
    source_id: str        # user file stem, e.g. "resume_zhang_wei"
    chunk_index: int
    section: str          # h2/h3 header text, or "full" if no structure found

    # Metadata extracted from the resume or provided by caller
    user_id: str = ""
    position_target: str = ""
    years_exp: int = 0


def _sliding_chunks(text: str, size: int = SECONDARY_CHUNK_SIZE, overlap: int = SECONDARY_OVERLAP) -> list[str]:
    chunks: list[str] = []
    start = 0
    while start < len(text):
        chunk = text[start: start + size].strip()
        if len(chunk) >= MIN_CHUNK_LEN:
            chunks.append(chunk)
        start += size - overlap
    return chunks or [text.strip()]


def _extract_user_meta(markdown_text: str) -> dict:
    """
    Best-effort extraction of user_id, position_target, and years_exp from
    resume header lines.  Returns defaults if nothing is found.
    """
    meta: dict = {"user_id": "", "position_target": "", "years_exp": 0}

    # Look for lines like:  目标岗位：后端工程师 / Target: Backend Engineer
    pos_match = re.search(
        r"(?:目标岗位|求职意向|Target|Position)[：:]\W*(.+)",
        markdown_text,
        re.IGNORECASE,
    )
    if pos_match:
        meta["position_target"] = pos_match.group(1).strip()

    # Look for years of experience:  工作经验：3年 / Experience: 3 years
    exp_match = re.search(
        r"(?:工作经验|经验|Years?\s+of\s+Experience)[：:]\W*(\d+)",
        markdown_text,
        re.IGNORECASE,
    )
    if exp_match:
        try:
            meta["years_exp"] = int(exp_match.group(1))
        except ValueError:
            pass

    return meta


def split_user_resume(
    markdown_text: str,
    file_path: str | Path,
    user_id: str = "",
) -> list[UserChunk]:
    """
    Split a Markdown resume into UserChunk objects.

    Parameters
    ----------
    markdown_text : str
        Full text of the resume Markdown file.
    file_path : str or Path
        Path used to derive the source_id (file stem).
    user_id : str, optional
        If provided, overrides meta-extraction for user_id.
    """
    source_id = Path(file_path).stem
    user_meta = _extract_user_meta(markdown_text)
    if user_id:
        user_meta["user_id"] = user_id
    else:
        user_meta["user_id"] = user_meta["user_id"] or source_id

    chunks: list[UserChunk] = []

    if _HAS_LANGCHAIN:
        splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=_HEADERS_TO_SPLIT_ON,
            strip_headers=False,
        )
        docs = splitter.split_text(markdown_text)

        for idx, doc in enumerate(docs):
            section_header = (
                doc.metadata.get("h3")
                or doc.metadata.get("h2")
                or doc.metadata.get("h1")
                or "full"
            )
            text = doc.page_content.strip()
            if not text or len(text) < MIN_CHUNK_LEN:
                continue

            if len(text) > MAX_SECTION_LEN:
                # Sub-split long sections
                sub_texts = _sliding_chunks(text)
                for sub_idx, sub_text in enumerate(sub_texts):
                    chunks.append(
                        UserChunk(
                            doc_id=f"user-{source_id}-{idx}-{sub_idx}",
                            text=sub_text,
                            source_id=source_id,
                            chunk_index=len(chunks),
                            section=section_header,
                            **user_meta,
                        )
                    )
            else:
                chunks.append(
                    UserChunk(
                        doc_id=f"user-{source_id}-{idx}",
                        text=text,
                        source_id=source_id,
                        chunk_index=len(chunks),
                        section=section_header,
                        **user_meta,
                    )
                )
    else:
        # Minimal fallback: split on Markdown H2/H3 lines via regex
        parts = re.split(r"(?m)^#{1,3} .+", markdown_text)
        headers = re.findall(r"(?m)^#{1,3} (.+)", markdown_text)

        for idx, part in enumerate(parts):
            text = part.strip()
            if not text or len(text) < MIN_CHUNK_LEN:
                continue
            section = headers[idx - 1] if idx > 0 and idx - 1 < len(headers) else "full"
            sub_texts = _sliding_chunks(text) if len(text) > MAX_SECTION_LEN else [text]
            for sub_idx, sub_text in enumerate(sub_texts):
                chunks.append(
                    UserChunk(
                        doc_id=f"user-{source_id}-{idx}-{sub_idx}",
                        text=sub_text,
                        source_id=source_id,
                        chunk_index=len(chunks),
                        section=section,
                        **user_meta,
                    )
                )

    # Guaranteed minimum
    if not chunks:
        chunks.append(
            UserChunk(
                doc_id=f"user-{source_id}-0",
                text=markdown_text.strip(),
                source_id=source_id,
                chunk_index=0,
                section="full",
                **user_meta,
            )
        )

    return chunks
