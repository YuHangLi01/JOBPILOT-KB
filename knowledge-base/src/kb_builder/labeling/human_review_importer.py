"""
Human review importer.

Reads:
  - jd_llm_labeled.jsonl    (LLM-only annotations, 500 records)
  - *_filled.csv             (human corrections for the 150-record review set)

For each row in the CSV where any `human_*` label column is non-empty,
the importer overwrites the corresponding label fields, re-derives skills,
and sets annotator="llm+human_reviewed".

Rows in the JSONL that have no corresponding CSV row keep their LLM labels.

Outputs jd_labeled.jsonl (final, 500 records).
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Optional

import structlog

from kb_builder.labeling.schema import LabeledJD, Labels
from kb_builder.labeling.skill_deriver import derive_skills_from_labels

log = structlog.get_logger(__name__)

_LABEL_FIELDS = ("job_type", "sub_type", "level", "locale", "channel")


def _load_llm_labeled(path: Path) -> dict[str, LabeledJD]:
    """Load jd_llm_labeled.jsonl → {jd_id: LabeledJD}."""
    records: dict[str, LabeledJD] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    r = LabeledJD.model_validate_json(line)
                    records[r.jd_id] = r
                except Exception as exc:
                    log.warning("import.parse_error", error=str(exc))
    return records


def _load_filled_csv(path: Path) -> dict[str, dict]:
    """
    Load a filled review CSV → {jd_id: row_dict}.

    A row is counted as "reviewed" if:
      - At least one human_* label column is non-empty (a label was corrected), OR
      - human_notes is non-empty (reviewer confirmed the record with no changes needed)
    Both cases result in annotator="llm+human_reviewed".
    """
    corrections: dict[str, dict] = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            jd_id = row.get("jd_id", "").strip()
            if not jd_id:
                continue
            has_label_correction = any(
                row.get(f"human_{field}", "").strip()
                for field in _LABEL_FIELDS
            )
            has_notes = bool(row.get("human_notes", "").strip())
            if has_label_correction or has_notes:
                corrections[jd_id] = dict(row)
    return corrections


def _apply_correction(record: LabeledJD, csv_row: dict) -> LabeledJD:
    """
    Overwrite label fields from the CSV row where human values are non-empty,
    re-derive skills, and flip annotator flag.
    """
    old_labels = record.labels.model_dump()
    new_label_dict = dict(old_labels)

    for field in _LABEL_FIELDS:
        human_val = csv_row.get(f"human_{field}", "").strip()
        if human_val:
            new_label_dict[field] = human_val

    try:
        new_labels = Labels(**new_label_dict)
    except Exception as exc:
        log.warning(
            "import.label_validation_error",
            jd_id=record.jd_id,
            error=str(exc),
        )
        new_labels = record.labels  # keep original on validation failure

    expected, forbidden = derive_skills_from_labels(new_labels)
    review_notes = csv_row.get("human_notes", "").strip() or csv_row.get("human_reasoning", "").strip() or None

    return record.model_copy(update={
        "labels": new_labels,
        "expected_skills": expected,
        "forbidden_skills": forbidden,
        "annotator": "llm+human_reviewed",
        "review_notes": review_notes,
    })


def import_review(
    llm_labeled_path: Path,
    filled_csv_path: Path,
    output_path: Path,
) -> tuple[int, int]:
    """
    Merge LLM annotations with human corrections.

    Args:
        llm_labeled_path: Path to jd_llm_labeled.jsonl.
        filled_csv_path: Path to the filled CSV (human_review_queue_v1_filled.csv).
        output_path: Destination path for jd_labeled.jsonl.

    Returns:
        (total_records, corrected_count)
    """
    records = _load_llm_labeled(llm_labeled_path)
    corrections = _load_filled_csv(filled_csv_path)

    corrected = 0
    final: list[LabeledJD] = []
    for jd_id, record in records.items():
        if jd_id in corrections:
            record = _apply_correction(record, corrections[jd_id])
            corrected += 1
        final.append(record)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        for r in final:
            f.write(r.model_dump_json() + "\n")

    log.info(
        "import_review.done",
        total=len(final),
        corrected=corrected,
        output=str(output_path),
    )
    return len(final), corrected
