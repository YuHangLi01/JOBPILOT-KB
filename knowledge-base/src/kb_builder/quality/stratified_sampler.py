"""
Stratified sampler for the JD dataset.

3-Phase algorithm
─────────────────
Phase A — source floor
    Draw min(per_source_min, available) records per source, spread across
    all categories.  Ensures no source is starved.

Phase B — category fill
    For each category, draw up to per_category_max records from the remaining
    (unselected) pool, prioritising sources with surplus.

Phase C — trim
    If total > target, uniformly downsample while preserving source/category
    ratios as closely as possible.

Outputs
───────
  jd_clean.jsonl          — sampled records
  sampling_report.json    — detailed stats saved alongside output file
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any

import structlog
import yaml

log = structlog.get_logger(__name__)

_CATEGORIES = ["tech", "product", "design", "ops", "mgmt"]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def run_sampling(
    input_path: Path,
    output_path: Path,
    config_path: Path,
) -> dict[str, Any]:
    """
    Load *input_path*, sample, write *output_path*, return report dict.

    The report is also saved as ``<output_path.stem>_sampling_report.json``
    alongside the output file.
    """
    cfg = _load_sampling_cfg(config_path)
    total_target: int = cfg.get("total", 500)
    per_cat_min: int = cfg.get("per_category_min", 80)
    per_cat_max: int = cfg.get("per_category_max", 120)
    per_src_min: int = cfg.get("per_source_min", 50)
    seed: int = cfg.get("random_seed", 42)

    rng = random.Random(seed)

    records = _load_records(input_path)
    input_count = len(records)
    log.info("sampler_loaded", input=input_count)

    if input_count == 0:
        return {
            "input_count": 0,
            "output_count": 0,
            "per_category": {},
            "per_source": {},
            "underfilled_categories": _CATEGORIES,
        }

    # Group by (source, category)
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    uncategorised: list[dict] = []
    for rec in records:
        cat = rec.get("category")
        src = rec.get("source", "unknown")
        if cat in _CATEGORIES:
            groups[(src, cat)].append(rec)
        else:
            uncategorised.append(rec)

    log.info(
        "sampler_groups",
        group_count=len(groups),
        uncategorised=len(uncategorised),
    )

    all_sources = sorted({k[0] for k in groups})

    selected: list[dict] = []
    selected_ids: set[str] = set()

    def _add(rec: dict) -> bool:
        rid = rec.get("jd_id", id(rec))
        if rid in selected_ids:
            return False
        selected.append(rec)
        selected_ids.add(rid)
        return True

    # --- Phase A: source floor ---
    for src in all_sources:
        src_pool: list[dict] = []
        for cat in _CATEGORIES:
            src_pool.extend(groups.get((src, cat), []))

        rng.shuffle(src_pool)
        drawn = 0
        for rec in src_pool:
            if drawn >= per_src_min:
                break
            if _add(rec):
                drawn += 1

    log.info("phase_a_done", selected=len(selected))

    # --- Phase B: category fill ---
    for cat in _CATEGORIES:
        # Count already selected for this category
        current_cat_count = sum(
            1 for r in selected if r.get("category") == cat
        )
        need = per_cat_max - current_cat_count
        if need <= 0:
            continue

        # Build pool of unselected records for this category
        cat_pool: list[dict] = []
        for src in all_sources:
            for rec in groups.get((src, cat), []):
                if rec.get("jd_id", id(rec)) not in selected_ids:
                    cat_pool.append(rec)

        rng.shuffle(cat_pool)
        for rec in cat_pool[:need]:
            _add(rec)

    log.info("phase_b_done", selected=len(selected))

    # --- Phase C: trim to target ---
    if len(selected) > total_target:
        rng.shuffle(selected)
        selected = selected[:total_target]

    log.info("phase_c_done", selected=len(selected))

    # --- Write output ---
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        for rec in selected:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # --- Build report ---
    per_cat: dict[str, int] = defaultdict(int)
    per_src: dict[str, int] = defaultdict(int)
    for rec in selected:
        per_cat[rec.get("category", "none")] += 1
        per_src[rec.get("source", "unknown")] += 1

    underfilled = [c for c in _CATEGORIES if per_cat.get(c, 0) < per_cat_min]

    report: dict[str, Any] = {
        "input_count": input_count,
        "output_count": len(selected),
        "per_category": dict(per_cat),
        "per_source": dict(per_src),
        "underfilled_categories": underfilled,
        "config": {
            "total_target": total_target,
            "per_category_min": per_cat_min,
            "per_category_max": per_cat_max,
            "per_source_min": per_src_min,
            "random_seed": seed,
        },
    }

    report_path = output_path.parent / (output_path.stem + "_sampling_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    log.info(
        "sampling_done",
        output_count=report["output_count"],
        underfilled=underfilled,
        report=str(report_path),
    )
    return report


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _load_records(path: Path) -> list[dict]:
    records = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


def _load_sampling_cfg(config_path: Path) -> dict[str, Any]:
    if not config_path.exists():
        return {}
    with open(config_path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    return cfg.get("sampling", {})
