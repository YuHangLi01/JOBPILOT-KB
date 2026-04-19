"""
Quality filter for structured interview records.

Applies rules in this order:
  1. Minimum turns count (≥ 4)
  2. Required stage coverage (intro + project_deep_dive + tech_qa)
  3. Minimum quality score (≥ 0.5 by default)
  4. Non-empty company
  5. Minimum turn content length (≥ 3 chars each)
  6. Deduplication by (company, position, first-200-char hash)
  7. Source proportion caps:
       synthetic ≤ 20%
       single github repo ≤ 30%

Deduplication and proportion caps are applied to the whole batch.
"""

from __future__ import annotations

import hashlib
import random
from collections import Counter
from dataclasses import dataclass, field

import structlog

from kb_builder.schema import StructuredInterview

log = structlog.get_logger()


@dataclass
class FilterStats:
    total_in: int = 0
    dropped_turns: int = 0
    dropped_stage: int = 0
    dropped_quality: int = 0
    dropped_company: int = 0
    dropped_content: int = 0
    dropped_dedup: int = 0
    dropped_source_cap: int = 0
    total_out: int = 0
    violations: list[str] = field(default_factory=list)


def _dedup_key(record: StructuredInterview) -> str:
    """
    Content-based dedup key using the substantive tech_qa / project_deep_dive turns
    rather than the first turn (which is a generated 'please introduce yourself' for
    QA-bank records and will always be identical).

    Strategy:
    - Take content of turns with role=candidate from stage tech_qa/project_deep_dive
    - Use first 300 chars of the combined candidate answers as fingerprint
    - Also include interview_id prefix so records from genuinely different source
      raw texts are never conflated even if their answers accidentally overlap
    """
    substantive_turns = [
        t.content[:100]
        for t in record.turns
        if t.role == "candidate" and t.stage in ("tech_qa", "project_deep_dive")
    ]
    if not substantive_turns:
        # Fallback: use all candidate turns
        substantive_turns = [t.content[:100] for t in record.turns if t.role == "candidate"]
    fingerprint = " ".join(substantive_turns)[:300]
    # Include first 6 chars of interview_id for extra separation
    raw = f"{record.company}|{record.position}|{record.interview_id[:6]}|{fingerprint}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def filter_interviews(
    records: list[StructuredInterview],
    min_turns: int = 4,
    min_quality: float = 0.5,
    synthetic_cap: float = 0.20,
    repo_cap: float = 0.30,
    random_seed: int = 42,
) -> tuple[list[StructuredInterview], FilterStats]:
    """
    Apply all quality filters.  Returns (filtered_list, stats).
    """
    stats = FilterStats(total_in=len(records))
    rng = random.Random(random_seed)
    passed: list[StructuredInterview] = []
    seen_keys: set[str] = set()

    for rec in records:
        # Rule 1: turns count
        if len(rec.turns) < min_turns:
            stats.dropped_turns += 1
            continue

        # Rule 2: stage coverage
        required = {"intro", "project_deep_dive", "tech_qa"}
        if not required.issubset(set(rec.stage_labels)):
            stats.dropped_stage += 1
            continue

        # Rule 3: quality score
        if rec.quality_score < min_quality:
            stats.dropped_quality += 1
            continue

        # Rule 4: non-empty company
        if not rec.company or not rec.company.strip():
            stats.dropped_company += 1
            continue

        # Rule 5: turn content length
        short_turn = any(len(t.content.strip()) < 3 for t in rec.turns)
        if short_turn:
            stats.dropped_content += 1
            continue

        # Rule 6: deduplication
        key = _dedup_key(rec)
        if key in seen_keys:
            stats.dropped_dedup += 1
            continue
        seen_keys.add(key)

        passed.append(rec)

    # Rule 7: source proportion caps
    passed = _apply_source_caps(passed, synthetic_cap, repo_cap, rng, stats)

    stats.total_out = len(passed)

    # Acceptance check
    if stats.total_out < 300:
        msg = (
            f"⚠  Only {stats.total_out} records passed quality filter (target ≥ 300). "
            "Suggestions:\n"
            "  • Add more GitHub repos to configs/interview_sources.yaml\n"
            "  • Check LLM few-shot examples if structurization failure rate is high\n"
            "  • Lower min_quality to 0.4 if quality scores are generally low\n"
            "  • Increase QA merge window in markdown_parser"
        )
        stats.violations.append(msg)
        log.warning("quality_filter.below_target", total_out=stats.total_out)

    return passed, stats


def _apply_source_caps(
    records: list[StructuredInterview],
    synthetic_cap: float,
    repo_cap: float,
    rng: random.Random,
    stats: FilterStats,
) -> list[StructuredInterview]:
    """
    Down-sample synthetic records and records from any single repo if needed.
    Records are shuffled first so down-sampling is uniformly random.
    """
    if not records:
        return records

    rng.shuffle(records)
    n = len(records)
    max_synthetic = max(1, int(n * synthetic_cap))
    max_per_repo = max(1, int(n * repo_cap))

    result: list[StructuredInterview] = []
    synthetic_count = 0
    repo_counts: Counter = Counter()
    removed = 0

    for rec in records:
        # Synthetic cap
        if rec.source == "synthetic":
            if synthetic_count >= max_synthetic:
                removed += 1
                continue
            synthetic_count += 1

        # Per-repo cap (for github_md source, use source_url as repo identifier)
        if rec.source == "github_md" and rec.source_url:
            # Extract repo from URL like https://github.com/owner/repo/...
            repo_id = "/".join((rec.source_url or "").split("/")[3:5])
            if repo_counts[repo_id] >= max_per_repo:
                removed += 1
                continue
            repo_counts[repo_id] += 1

        result.append(rec)

    stats.dropped_source_cap = removed
    return result
