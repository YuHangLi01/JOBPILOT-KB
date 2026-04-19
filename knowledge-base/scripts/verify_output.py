"""Quick verification of the final jd_clean.jsonl output."""
import json
from collections import Counter
from pathlib import Path

from kb_builder.schema import CleanJD

path = Path(__file__).parent.parent / "data" / "clean" / "jd_clean.jsonl"
records = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]

print("=== Final jd_clean.jsonl ===")
print(f"Total records     : {len(records)}")
cats = Counter(r["category"] for r in records)
print(f"Categories        : {dict(cats)}")
srcs = Counter(r["source"] for r in records)
print(f"Sources           : {dict(srcs)}")
langs = Counter(r["language"] for r in records)
print(f"Languages         : {dict(langs)}")
avg_len = sum(r["char_length"] for r in records) // len(records)
print(f"Avg length        : {avg_len} chars")

print()
ok = 500 <= len(records) <= 600
print(f"[{'PASS' if ok else 'FAIL'}] Record count {len(records)} in 500-600 range")

# Per-category check
for cat in ["tech", "product", "design", "ops", "mgmt"]:
    cnt = cats.get(cat, 0)
    cat_ok = 80 <= cnt <= 120
    print(f"  [{' OK ' if cat_ok else 'FAIL'}] {cat}: {cnt} records (80-120)")

# Per-source check
for src in sorted(srcs.keys()):
    cnt = srcs[src]
    src_ok = cnt >= 50
    print(f"  [{' OK ' if src_ok else 'FAIL'}] {src}: {cnt} records (>= 50)")

# Schema validation
errors = 0
for r in records:
    try:
        CleanJD.model_validate(r)
    except Exception as e:
        errors += 1
        print(f"  Validation error: {e}")

print(f"\n[{'PASS' if errors == 0 else 'FAIL'}] Schema validation: {errors} errors")
