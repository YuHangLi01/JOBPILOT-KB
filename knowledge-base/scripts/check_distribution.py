"""Quick distribution check on jd_labeled.jsonl."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent.parent
records = [
    json.loads(l)
    for l in open(ROOT / "data/labeled/jd_labeled.jsonl", encoding="utf-8")
    if l.strip()
]

jt = Counter(r["labels"]["job_type"] for r in records)
ch = Counter(r["labels"]["channel"] for r in records)
lv = Counter(r["labels"]["level"] for r in records)
lo = Counter(r["labels"]["locale"] for r in records)
an = Counter(r["annotator"] for r in records)

print(f"Total: {len(records)}")
print("job_type:", dict(sorted(jt.items())))
print("channel:", dict(ch))
print("level:", dict(sorted(lv.items())))
print("locale:", dict(lo))
print("annotator:", dict(an))
print()

ok = []
fail = []
for k, v in jt.items():
    (ok if v >= 60 else fail).append(f"job_type={k}: {v}")

campus = ch.get("campus", 0)
(ok if campus >= 50 else fail).append(f"channel=campus: {campus}")

en = lo.get("en", 0)
(ok if en >= 50 else fail).append(f"locale=en: {en}")

jl = lv.get("junior", 0) + lv.get("middle", 0)
pct = round(jl / len(records) * 100, 1)
(ok if pct >= 30 else fail).append(f"junior+middle: {jl}/{len(records)} = {pct}%")

hr = an.get("llm+human_reviewed", 0)
(ok if hr >= 150 else fail).append(f"human_reviewed: {hr}")

print("PASS:", ok)
print("FAIL:", fail)
