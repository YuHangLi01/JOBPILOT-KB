"""
Markdown parser for interview corpora.

Handles two forms found in GitHub aggregated repos:

  Form A — Narrative interview (面经叙事型):
    Contains a story about one or more interview rounds; keywords like
    "面经", "面试", "interview", "一面", "二面" in heading or body,
    long paragraphs (>500 chars).

  Form B — QA bank (题库型):
    Sequential H2 sections each containing a short Q/A pair.
    Groups of QA_MERGE_WINDOW pairs are merged into one RawInterview.

Outputs RawInterview objects with source="github_md".
"""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Iterator

import structlog
from markdown_it import MarkdownIt

from kb_builder.schema import RawInterview

log = structlog.get_logger()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

QA_MERGE_MIN = 8
QA_MERGE_MAX = 12

# Narrative keywords that signal this section is an interview account
_NARRATIVE_KW = re.compile(
    r"(面经|面试经历|interview\s+experience|一面|二面|三面|hr面|终面"
    r"|初面|电话面|视频面|现场面|笔试|实习面|校招面)",
    re.IGNORECASE,
)

# Patterns for extracting company, year, position from headings / file paths
_COMPANY_PATTERNS = [
    r"(字节|bytedance|tiktok|抖音|飞书)",
    r"(阿里|alibaba|淘宝|支付宝|钉钉|蚂蚁)",
    r"(腾讯|tencent|微信|wechat)",
    r"(百度|baidu)",
    r"(美团|meituan)",
    r"(京东|jd\.com)",
    r"(网易|netease)",
    r"(小米|xiaomi)",
    r"(华为|huawei)",
    r"(谷歌|google)",
    r"(meta|facebook)",
    r"(微软|microsoft)",
    r"(拼多多|pinduoduo)",
    r"(快手|kuaishou)",
    r"(滴滴|didi)",
]
_COMPANY_RE = re.compile("|".join(_COMPANY_PATTERNS), re.IGNORECASE)

_YEAR_RE = re.compile(r"(20\d{2})")
_POSITION_RE = re.compile(
    r"(前端|后端|算法|数据|测试|产品|设计|运维|全栈|java|python|c\+\+|go|ios|android"
    r"|backend|frontend|engineer|developer|ml|cv|nlp|llm|deep.?learning)",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Privacy / author scrubbing rules
# ---------------------------------------------------------------------------

_CLEANING_RULES: list[tuple[str, str]] = [
    # Email must come BEFORE the generic @-symbol author rule
    (r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", "[email_redacted]"),
    (r"(作者|投稿者|整理者|by)[:：\s]+[^\s\n]{2,20}", "[author_redacted]"),
    (r"微信[:：\s]*[a-zA-Z0-9_\-]{5,20}", "[wechat_redacted]"),
    (r"wx[:：\s]*[a-zA-Z0-9_\-]{5,20}", "[wechat_redacted]"),
    (r"(关注公众号|扫码关注|加入知识星球|加微信)[^\n]{0,50}", ""),
    (r"1[3-9]\d{9}", "[phone_redacted]"),
    (r"!\[.*?\]\(.*?\)", ""),   # remove Markdown images
    (r"\n{3,}", "\n\n"),        # collapse excess blank lines
]


def clean_text(text: str) -> str:
    """Apply all scrubbing rules in sequence."""
    for pattern, replacement in _CLEANING_RULES:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text.strip()


# ---------------------------------------------------------------------------
# Markdown AST helpers using markdown-it-py
# ---------------------------------------------------------------------------

_md = MarkdownIt()


def _render_tokens_to_text(tokens: list) -> str:  # type: ignore[type-arg]
    """Convert a slice of markdown-it tokens back to plain text."""
    parts: list[str] = []
    for tok in tokens:
        if tok.type in ("inline", "fence", "code_block"):
            content = tok.content if tok.content else ""
            parts.append(content)
        elif tok.type == "html_block":
            # strip HTML tags
            clean = re.sub(r"<[^>]+>", "", tok.content)
            parts.append(clean)
    return "\n".join(parts).strip()


def _split_by_headings(tokens: list) -> list[dict]:  # type: ignore[type-arg]
    """
    Split token stream into sections keyed by their heading level and text.
    Returns list of {"level": int, "heading": str, "tokens": list}
    """
    sections: list[dict] = []  # type: ignore[type-arg]
    current: dict = {"level": 0, "heading": "", "tokens": []}  # type: ignore[type-arg]

    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.type == "heading_open":
            level = int(tok.tag[1])  # h1 → 1, h2 → 2, etc.
            heading_text = ""
            if i + 1 < len(tokens) and tokens[i + 1].type == "inline":
                heading_text = tokens[i + 1].content
            if current["tokens"] or current["heading"]:
                sections.append(current)
            current = {"level": level, "heading": heading_text, "tokens": []}
            i += 3  # skip heading_open, inline, heading_close
            continue
        current["tokens"].append(tok)
        i += 1

    if current["tokens"] or current["heading"]:
        sections.append(current)
    return sections


# ---------------------------------------------------------------------------
# Form detection
# ---------------------------------------------------------------------------

def _is_narrative_section(heading: str, body: str) -> bool:
    """True if this section looks like an interview narrative."""
    combined = heading + " " + body[:300]
    return bool(_NARRATIVE_KW.search(combined)) and len(body) > 150


def _is_qa_section(heading: str, body: str) -> bool:
    """
    True if this section looks like a Q&A bank.
    Heuristic: multiple (Q:, A:) or (问:, 答:) pairs, or numbered questions.
    """
    qa_pattern = re.compile(
        r"(^|\n)\s*(q\s*\d*[:：]|question\s*\d*[:：]|问\s*\d*[:：]|答\s*[:：]|a\s*\d*[:：]|answer\s*[:：]|\d+[\.、]\s+\S)",
        re.IGNORECASE,
    )
    return bool(qa_pattern.search(body)) and len(body) > 50


# ---------------------------------------------------------------------------
# Extraction helpers
# ---------------------------------------------------------------------------

def _extract_company(text: str, file_path: Path) -> str | None:
    combined = text + " " + str(file_path)
    m = _COMPANY_RE.search(combined)
    if m:
        matched = m.group(0).lower()
        # Normalise to canonical name
        for pattern in _COMPANY_PATTERNS:
            if re.search(pattern, matched, re.IGNORECASE):
                # Return the first word of the pattern as hint
                first = pattern.split("|")[0].strip("()")
                return first
    return None


def _extract_year(text: str, file_path: Path) -> int | None:
    combined = text + " " + str(file_path)
    m = _YEAR_RE.search(combined)
    if m:
        year = int(m.group(1))
        if 2015 <= year <= 2030:
            return year
    return None


def _extract_position(text: str, file_path: Path) -> str | None:
    combined = text[:200] + " " + str(file_path)
    m = _POSITION_RE.search(combined)
    return m.group(0) if m else None


def _make_interview_id(source_repo: str, file_path: Path, heading: str, idx: int) -> str:
    raw = f"github_md|{source_repo}|{file_path}|{heading}|{idx}"
    return hashlib.sha256(raw.encode()).hexdigest()[:12]


# ---------------------------------------------------------------------------
# Form A: narrative
# ---------------------------------------------------------------------------

def _parse_narrative_section(
    heading: str,
    body: str,
    file_path: Path,
    source_repo: str,
    commit_hash: str,
    idx: int,
) -> RawInterview | None:
    cleaned = clean_text(body)
    if len(cleaned) < 100:
        return None
    return RawInterview(
        interview_id=_make_interview_id(source_repo, file_path, heading, idx),
        source="github_md",
        source_url=f"https://github.com/{source_repo}/blob/{commit_hash}/{file_path.name}",
        source_repo=source_repo,
        source_commit=commit_hash,
        crawled_at=datetime.now(UTC),
        title=heading,
        company_hint=_extract_company(heading + " " + cleaned[:300], file_path),
        position_hint=_extract_position(heading + " " + cleaned[:200], file_path),
        raw_text=cleaned,
        post_year=_extract_year(heading + " " + cleaned[:200], file_path),
    )


# ---------------------------------------------------------------------------
# Form B: QA bank — collect pairs then merge into windows
# ---------------------------------------------------------------------------

_QA_PAIR_RE = re.compile(
    r"(?:q\s*\d*[:：]|question\s*\d*[:：]|问\s*\d*[:：]|\d+[\.、]\s*)(.+?)(?=(?:q\s*\d*[:：]|question\s*\d*[:：]|问\s*\d*[:：]|\d+[\.、]\s*|\Z))",
    re.IGNORECASE | re.DOTALL,
)
_ANSWER_RE = re.compile(
    r"(?:a\s*\d*[:：]|answer\s*\d*[:：]|答\s*\d*[:：])(.+?)(?=(?:a\s*\d*[:：]|answer\s*\d*[:：]|答\s*\d*[:：]|\Z))",
    re.IGNORECASE | re.DOTALL,
)


def _extract_qa_pairs(body: str) -> list[tuple[str, str]]:
    """
    Extract (question, answer) pairs from a Q&A body.
    Simple heuristic: split on Q/A markers.
    """
    pairs: list[tuple[str, str]] = []

    # Strategy: split on lines starting with Q/问/数字 as questions,
    # lines starting with A/答 as answers
    lines = body.split("\n")
    current_q: str | None = None
    current_a_lines: list[str] = []

    q_marker = re.compile(r"^\s*(q\s*\d*[:：]|问\s*\d*[:：]|\d+[\.、]\s+\S)", re.IGNORECASE)
    a_marker = re.compile(r"^\s*(a\s*\d*[:：]|答\s*\d*[:：]|answer\s*[:：])", re.IGNORECASE)

    for line in lines:
        if q_marker.match(line):
            if current_q and current_a_lines:
                pairs.append((current_q.strip(), " ".join(current_a_lines).strip()))
            current_q = re.sub(q_marker, "", line).strip()
            current_a_lines = []
        elif a_marker.match(line):
            current_a_lines = [re.sub(a_marker, "", line).strip()]
        elif current_a_lines is not None and line.strip():
            if current_q and not current_a_lines:
                current_q += " " + line.strip()
            else:
                current_a_lines.append(line.strip())

    if current_q and current_a_lines:
        pairs.append((current_q.strip(), " ".join(current_a_lines).strip()))

    # Fallback: even-numbered heading H2 pairs within the section
    if not pairs:
        # Try to find ## Question / Answer patterns in subsections
        sub_sections = re.split(r"\n#{2,3}\s+", body)
        chunks = [s.strip() for s in sub_sections if s.strip()]
        for i in range(0, len(chunks) - 1, 2):
            q = chunks[i]
            a = chunks[i + 1] if i + 1 < len(chunks) else ""
            if q and a:
                pairs.append((q, a))

    return [(q, a) for q, a in pairs if len(q) >= 5 and len(a) >= 5]


def _merge_qa_pairs_to_raw(
    pairs: list[tuple[str, str]],
    heading: str,
    file_path: Path,
    source_repo: str,
    commit_hash: str,
    window_idx: int,
    merge_window: int = QA_MERGE_MIN,
) -> RawInterview | None:
    if not pairs:
        return None

    lines = [f"面试题集锦（来自 {source_repo}，{heading} 专题）\n"]
    for n, (q, a) in enumerate(pairs, start=1):
        lines.append(f"Q{n}: {q}")
        lines.append(f"A{n}: {a}\n")
    raw_text = clean_text("\n".join(lines))

    if len(raw_text) < 100:
        return None

    return RawInterview(
        interview_id=_make_interview_id(source_repo, file_path, heading, window_idx),
        source="github_md",
        source_url=f"https://github.com/{source_repo}/blob/{commit_hash}/{file_path.name}",
        source_repo=source_repo,
        source_commit=commit_hash,
        crawled_at=datetime.now(UTC),
        title=heading,
        company_hint=_extract_company(heading + " " + raw_text[:200], file_path),
        position_hint=_extract_position(heading + " " + raw_text[:200], file_path),
        raw_text=raw_text,
        post_year=_extract_year(heading, file_path),
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_markdown_file(
    file_path: Path,
    source_repo: str,
    commit_hash: str,
    qa_merge_window: int = QA_MERGE_MIN,
) -> Iterator[RawInterview]:
    """
    Parse a .md file and yield RawInterview objects.

    Form A sections (narrative) yield one RawInterview each.
    Form B sections (QA bank) yield one RawInterview per QA window.
    """
    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
    except Exception as exc:
        log.warning("markdown_parser.read_error", file=str(file_path), error=str(exc))
        return

    tokens = _md.parse(content)
    sections = _split_by_headings(tokens)

    idx = 0
    for section in sections:
        heading: str = section["heading"]
        body = _render_tokens_to_text(section["tokens"])
        if not body.strip():
            continue

        if _is_narrative_section(heading, body):
            record = _parse_narrative_section(
                heading, body, file_path, source_repo, commit_hash, idx
            )
            if record:
                yield record
                idx += 1

        elif _is_qa_section(heading, body):
            pairs = _extract_qa_pairs(body)
            if not pairs:
                continue
            # Slide a window of size qa_merge_window over the pairs
            window = max(QA_MERGE_MIN, min(QA_MERGE_MAX, qa_merge_window))
            for w_start in range(0, len(pairs), window):
                chunk = pairs[w_start: w_start + window]
                if len(chunk) < 3:  # too few pairs
                    continue
                record = _merge_qa_pairs_to_raw(
                    chunk, heading, file_path, source_repo, commit_hash, idx, window
                )
                if record:
                    yield record
                    idx += 1
