"""
Consistency analyzer for LLM vs human annotation comparison.

Operates on jd_labeled.jsonl — restricts analysis to records with
annotator="llm+human_reviewed" (the 150-record review set).

Computes:
  - Per-field accuracy  (job_type, sub_type, level, locale, channel)
  - Overall correction rate  (= 1 - avg accuracy across fields)
  - Confusion matrices for job_type and level
  - Raises a warning if correction rate > 20%

Outputs:
  - consistency_report.md
  - confusion_job_type.png
  - confusion_level.png
"""

from __future__ import annotations

import json
import logging
import warnings
from collections import Counter
from pathlib import Path

import structlog

log = structlog.get_logger(__name__)

_REVIEW_FIELDS = ("job_type", "sub_type", "level", "locale", "channel")
_MATRIX_FIELDS = ("job_type", "level")

_JOB_TYPE_LABELS = ["tech", "product", "design", "ops", "mgmt"]
_LEVEL_LABELS = ["junior", "middle", "senior", "lead"]


def _load_labeled(path: Path) -> list[dict]:
    records = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return records


def _get_llm_label(record: dict, field: str) -> str:
    """Get the LLM's original label for a field from llm_raw_output."""
    raw = record.get("llm_raw_output", {})
    return raw.get(field, "")


def _get_final_label(record: dict, field: str) -> str:
    labels = record.get("labels", {})
    return labels.get(field, "")


def analyze_consistency(
    labeled_path: Path,
    output_dir: Path,
) -> dict:
    """
    Compare LLM vs human labels for reviewed records.

    Args:
        labeled_path: Path to jd_labeled.jsonl.
        output_dir: Directory for outputs.

    Returns:
        Dict with per_field_accuracy, correction_rate, reviewed_count.
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    all_records = _load_labeled(labeled_path)
    reviewed = [r for r in all_records if r.get("annotator") == "llm+human_reviewed"]

    if not reviewed:
        log.warning("consistency.no_reviewed_records", path=str(labeled_path))
        return {"reviewed_count": 0, "per_field_accuracy": {}, "correction_rate": 0.0}

    # Per-field accuracy
    field_matches: dict[str, int] = {f: 0 for f in _REVIEW_FIELDS}
    for record in reviewed:
        for field in _REVIEW_FIELDS:
            llm_val = _get_llm_label(record, field)
            final_val = _get_final_label(record, field)
            if llm_val == final_val:
                field_matches[field] += 1

    n = len(reviewed)
    per_field_accuracy = {f: round(field_matches[f] / n, 4) for f in _REVIEW_FIELDS}
    overall_accuracy = round(sum(per_field_accuracy.values()) / len(_REVIEW_FIELDS), 4)
    correction_rate = round(1.0 - overall_accuracy, 4)

    if correction_rate > 0.20:
        warnings.warn(
            f"LLM correction rate is {correction_rate:.1%} (>20%). "
            "Consider re-evaluating the prompt or the LLM model.",
            UserWarning,
            stacklevel=2,
        )
        log.warning("consistency.high_correction_rate", rate=correction_rate)

    # Confusion matrices
    _plot_confusion(reviewed, "job_type", _JOB_TYPE_LABELS, output_dir / "confusion_job_type.png")
    _plot_confusion(reviewed, "level", _LEVEL_LABELS, output_dir / "confusion_level.png")

    # Markdown report
    report_path = output_dir / "consistency_report.md"
    _write_report(report_path, reviewed, per_field_accuracy, correction_rate)

    log.info(
        "consistency.done",
        reviewed=n,
        correction_rate=correction_rate,
        report=str(report_path),
    )

    return {
        "reviewed_count": n,
        "per_field_accuracy": per_field_accuracy,
        "correction_rate": correction_rate,
    }


def _plot_confusion(
    records: list[dict],
    field: str,
    labels: list[str],
    output_path: Path,
) -> None:
    try:
        import matplotlib  # noqa: PLC0415
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt  # noqa: PLC0415
        import numpy as np  # noqa: PLC0415
    except ImportError:
        log.warning("confusion_plot.missing_deps", field=field)
        return

    n = len(labels)
    matrix = np.zeros((n, n), dtype=int)
    label_idx = {label: i for i, label in enumerate(labels)}

    for record in records:
        llm_val = _get_llm_label(record, field)
        final_val = _get_final_label(record, field)
        i = label_idx.get(final_val, -1)
        j = label_idx.get(llm_val, -1)
        if i >= 0 and j >= 0:
            matrix[i, j] += 1

    fig, ax = plt.subplots(figsize=(max(4, n * 1.2), max(4, n * 1.0)))
    im = ax.imshow(matrix, interpolation="nearest", cmap="Blues")
    fig.colorbar(im)

    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=9)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlabel("LLM label", fontsize=10)
    ax.set_ylabel("Human (final) label", fontsize=10)
    ax.set_title(f"Confusion matrix — {field}", fontsize=11)

    for i in range(n):
        for j in range(n):
            val = matrix[i, j]
            if val > 0:
                ax.text(j, i, str(val), ha="center", va="center",
                        color="white" if val > matrix.max() * 0.6 else "black",
                        fontsize=8)

    fig.tight_layout()
    fig.savefig(output_path, dpi=120)
    plt.close(fig)
    log.info("confusion_plot.saved", field=field, path=str(output_path))


def _write_report(
    path: Path,
    reviewed: list[dict],
    per_field_accuracy: dict[str, float],
    correction_rate: float,
) -> None:
    n = len(reviewed)
    lines = [
        "# LLM vs Human Annotation Consistency Report",
        "",
        f"- **Reviewed records**: {n}",
        f"- **Overall correction rate**: {correction_rate:.1%}",
        "",
        "## Per-field Accuracy (LLM vs Human final)",
        "",
        "| Field | Accuracy |",
        "|-------|----------|",
    ]
    for field, acc in per_field_accuracy.items():
        lines.append(f"| {field} | {acc:.1%} |")

    lines += [
        "",
        "## Notes",
        "",
        "- Accuracy = fraction of reviewed records where LLM label matched human-corrected final label.",
        "- Correction rate = 1 − mean(per_field_accuracy).",
        "- Confusion matrices saved as `confusion_job_type.png` and `confusion_level.png`.",
    ]

    if correction_rate > 0.20:
        lines += [
            "",
            "> **Warning**: correction rate > 20%. Review prompt quality and model choice.",
        ]

    path.write_text("\n".join(lines), encoding="utf-8")
