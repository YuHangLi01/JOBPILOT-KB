"""
Trim jd_labeled.jsonl back to exactly 500 records.

We currently have 520 = 500 original + 20 campus supplements.
To keep total=500 while preserving campus≥50, we remove 20 ops records
(ops=112, well above the 60 minimum). We pick ops records with the
lowest confidence (safest to remove) and llm_only annotator.

Also trims jd_clean.jsonl by the same 20 jd_ids.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parent.parent

LABELED  = ROOT / "data/labeled/jd_labeled.jsonl"
CLEAN    = ROOT / "data/clean/jd_clean.jsonl"
LLM_LAB  = ROOT / "data/labeled/jd_llm_labeled.jsonl"
REMOVE_N = 20


def load_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open(encoding="utf-8") if l.strip()]


def write_jsonl(records: list[dict], p: Path) -> None:
    with open(p, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main() -> None:
    labeled = load_jsonl(LABELED)
    print(f"Before trim: {len(labeled)} records")

    # Find ops records to remove: prefer llm_only (uncorrected), then lowest confidence
    ops_records = [
        r for r in labeled
        if r["labels"]["job_type"] == "ops" and r["annotator"] == "llm_only"
    ]
    ops_records.sort(key=lambda r: r["confidence"])  # lowest confidence first
    remove_ids = {r["jd_id"] for r in ops_records[:REMOVE_N]}

    if len(remove_ids) < REMOVE_N:
        # If not enough llm_only ops, also use human-reviewed ops
        remaining_ops = [
            r for r in labeled
            if r["labels"]["job_type"] == "ops"
            and r["jd_id"] not in remove_ids
        ]
        remaining_ops.sort(key=lambda r: r["confidence"])
        for r in remaining_ops:
            if len(remove_ids) >= REMOVE_N:
                break
            remove_ids.add(r["jd_id"])

    print(f"Removing {len(remove_ids)} ops records")

    # Trim labeled
    trimmed = [r for r in labeled if r["jd_id"] not in remove_ids]
    write_jsonl(trimmed, LABELED)
    print(f"jd_labeled.jsonl: {len(trimmed)} records")

    # Trim jd_clean
    clean = load_jsonl(CLEAN)
    clean_ids_before = len(clean)
    clean_trimmed = [r for r in clean if r["jd_id"] not in remove_ids]
    write_jsonl(clean_trimmed, CLEAN)
    print(f"jd_clean.jsonl: {clean_ids_before} → {len(clean_trimmed)} records")

    # Trim jd_llm_labeled
    llm = load_jsonl(LLM_LAB)
    llm_trimmed = [r for r in llm if r["jd_id"] not in remove_ids]
    write_jsonl(llm_trimmed, LLM_LAB)
    print(f"jd_llm_labeled.jsonl: {len(llm)} → {len(llm_trimmed)} records")

    # Quick distribution check
    from collections import Counter
    jt = Counter(r["labels"]["job_type"] for r in trimmed)
    ch = Counter(r["labels"]["channel"] for r in trimmed)
    an = Counter(r["annotator"] for r in trimmed)
    print(f"\nFinal distribution ({len(trimmed)} records):")
    print("  job_type:", dict(sorted(jt.items())))
    print("  channel:", dict(ch))
    print("  human_reviewed:", an.get("llm+human_reviewed", 0))


if __name__ == "__main__":
    main()
