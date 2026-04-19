"""
Stratified sampling of structured interviews for human review.

Samples 30 records from the filtered dataset, stratified by source type
so no single source dominates the review batch.

Exports a Markdown file with raw_text / structured comparison and a
human_judgment column (✅ / ⚠️ / ❌).
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path

import structlog

from kb_builder.schema import RawInterview, StructuredInterview

log = structlog.get_logger()


def stratified_sample(
    records: list[StructuredInterview],
    n: int = 30,
    seed: int = 42,
) -> list[StructuredInterview]:
    """
    Return n records stratified by source type.

    Each source gets floor(n * source_fraction) records.
    Remainder slots filled from the largest source.
    """
    by_source: dict[str, list[StructuredInterview]] = defaultdict(list)
    for rec in records:
        by_source[rec.source].append(rec)

    total = len(records)
    rng = random.Random(seed)
    selected: list[StructuredInterview] = []

    for source, recs in by_source.items():
        quota = max(1, int(n * len(recs) / total))
        rng.shuffle(recs)
        selected.extend(recs[:quota])

    # Fill up to n if under quota
    if len(selected) < n:
        remaining = [r for r in records if r not in selected]
        rng.shuffle(remaining)
        selected.extend(remaining[:n - len(selected)])

    return selected[:n]


def export_review_markdown(
    samples: list[StructuredInterview],
    raw_lookup: dict[str, RawInterview],
    output_path: Path,
) -> None:
    """
    Write a Markdown review document.

    Each record shows:
      - Metadata (company, position, source, quality_score)
      - raw_text
      - Structured turns
      - human_judgment placeholder
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Interview Dataset — Human Review Sample\n",
        f"**Sample size:** {len(samples)}  |  **Instructions:** Mark each record "
        "as ✅ (correct), ⚠️ (minor issues), or ❌ (reject)\n",
        "---\n",
    ]

    for i, rec in enumerate(samples, start=1):
        raw = raw_lookup.get(rec.interview_id)
        raw_text = raw.raw_text if raw else "(raw text not available)"

        lines.append(f"\n## Record {i} — `{rec.interview_id}`\n")
        lines.append(
            f"| Field | Value |\n|-------|-------|\n"
            f"| Company | {rec.company} |\n"
            f"| Position | {rec.position} |\n"
            f"| Source | {rec.source} |\n"
            f"| Quality Score | {rec.quality_score:.2f} |\n"
            f"| Outcome | {rec.outcome} |\n"
            f"| Turns | {len(rec.turns)} |\n"
        )
        lines.append("\n**Human Judgment:** `[ ✅ / ⚠️ / ❌ ]`  _(fill in)_\n")
        lines.append("\n### Raw Text\n```\n" + raw_text[:1500] + "\n```\n")
        lines.append("\n### Structured Turns\n")
        for turn in rec.turns:
            role_label = "🎙 Interviewer" if turn.role == "interviewer" else "👤 Candidate"
            lines.append(f"**[{turn.stage}]** {role_label}: {turn.content}\n\n")
        lines.append("---\n")

    output_path.write_text("".join(lines), encoding="utf-8")
    log.info("human_sampling.exported", path=str(output_path), count=len(samples))


def import_audit_results(
    audit_md_path: Path,
) -> dict[str, str]:
    """
    Parse a filled-in review Markdown and return {interview_id: judgment}.
    Judgment is one of: 'pass', 'warning', 'fail'.
    """
    text = audit_md_path.read_text(encoding="utf-8")
    results: dict[str, str] = {}
    import re

    # Find records
    blocks = re.split(r"\n## Record \d+ — `([^`]+)`", text)
    # blocks[0] = header, then pairs (id, content)
    for i in range(1, len(blocks), 2):
        interview_id = blocks[i]
        block_text = blocks[i + 1] if i + 1 < len(blocks) else ""
        m = re.search(r"Human Judgment.*?`([✅⚠️❌]).*?`", block_text)
        if m:
            symbol = m.group(1)
            mapping = {"✅": "pass", "⚠️": "warning", "❌": "fail"}
            results[interview_id] = mapping.get(symbol, "unknown")

    return results


def compute_audit_score(results: dict[str, str]) -> tuple[float, dict[str, int]]:
    """
    Return (pass_rate, counts) where pass_rate = (pass + warning) / total.
    """
    counts: dict[str, int] = {"pass": 0, "warning": 0, "fail": 0, "unknown": 0}
    for judgment in results.values():
        counts[judgment] = counts.get(judgment, 0) + 1
    total = sum(counts.values())
    pass_rate = (counts["pass"] + counts["warning"]) / max(total, 1)
    return pass_rate, counts
