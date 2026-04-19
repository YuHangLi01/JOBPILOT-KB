"""
End-to-end pipeline simulation using 10 synthetic CleanJD records
and a mock LLM client (no real API calls).

Runs through the complete labeling workflow:
  1. LLM annotation (mock client)
  2. Export review CSV
  3. Simulate human corrections (write a filled CSV)
  4. Import review → jd_labeled.jsonl
  5. Analyze consistency
  6. Analyze distribution

Execute:
  cd knowledge-base
  uv run python scripts/simulate_label_pipeline.py
"""

from __future__ import annotations

import asyncio
import csv
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

# Add src to path so we can import kb_builder without installing
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from kb_builder.labeling.consistency_analyzer import analyze_consistency
from kb_builder.labeling.human_review_exporter import export_review
from kb_builder.labeling.human_review_importer import import_review
from kb_builder.labeling.llm_annotator import LLMAnnotator
from kb_builder.labeling.schema import LabeledJD
from kb_builder.schema import CleanJD


# ---------------------------------------------------------------------------
# 10 synthetic JDs (5 job types × 2 variants)
# ---------------------------------------------------------------------------

_LONG_TEXT = " " * 200  # pad to pass min_length

_SYNTHETIC_JDS_RAW = [
    ("t001", "tech",    "frontend", "senior", "zh", "social",
     "高级前端工程师，5年以上React/TypeScript经验，负责飞书文档前端架构设计，" + "。" * 40),
    ("t002", "tech",    "backend",  "junior", "zh", "campus",
     "后端工程师校招，应届生，Java Spring Boot，数据库设计，参与电商系统开发，" + "。" * 40),
    ("t003", "product", "pm",       "middle", "zh", "social",
     "产品经理，3年以上互联网产品经验，负责外卖配送端产品规划，撰写PRD，" + "。" * 40),
    ("t004", "product", "growth",   "junior", "zh", "campus",
     "产品助理实习生，在读本科/研究生，协助产品调研和竞品分析，" + "。" * 40),
    ("t005", "design",  "ux",       "junior", "zh", "campus",
     "UX设计实习生，在读本科HCI专业，熟练使用Figma，输出线框图和原型，" + "。" * 40),
    ("t006", "design",  "ui",       "middle", "zh", "social",
     "UI设计师，3年移动端UI经验，精通Sketch/Figma，有APP上线作品，" + "。" * 40),
    ("t007", "ops",     "bd",       "middle", "en", "social",
     "Business Development Manager, 3-5 years BD/sales in e-commerce, SEA market, fluent English, " + "x" * 80),
    ("t008", "ops",     "hr",       "junior", "zh", "social",
     "HR专员，1年招聘经验，熟悉HRIS系统，负责简历筛选和面试安排，" + "。" * 40),
    ("t009", "mgmt",    "tech_lead","lead",   "zh", "social",
     "技术总监，10年以上研发管理经验，带领50人团队，负责技术战略规划，" + "。" * 40),
    ("t010", "mgmt",    "executive","lead",   "zh", "social",
     "VP of Engineering，负责公司整体技术方向，15年行业经验，硅谷背景，" + "。" * 40),
]


def _make_clean_jd(row: tuple) -> CleanJD:
    jd_id, job_type, sub_type, level, locale, channel, text = row
    # Ensure text length >= 200
    if len(text) < 200:
        text = text + "x" * (200 - len(text))
    return CleanJD(
        jd_id=jd_id,
        jd_text=text,
        source="zhilian_2025",
        company="SimCo",
        job_title=f"{job_type}-{sub_type}",
        location="北京",
        crawled_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
        char_length=len(text),
        language=locale,
    )


def _build_mock_response(job_type, sub_type, level, locale, channel):
    payload = {
        "job_type": job_type,
        "sub_type": sub_type,
        "level": level,
        "locale": locale,
        "channel": channel,
        "reasoning": f"{job_type}岗位，{level}级别",
    }
    choice = MagicMock()
    choice.message.content = json.dumps(payload, ensure_ascii=False)
    response = MagicMock()
    response.choices = [choice]
    return response


def _make_mock_client(jds_raw):
    client = MagicMock()
    responses = [
        _build_mock_response(r[1], r[2], r[3], r[4], r[5])
        for r in jds_raw
    ]
    call_count = [0]

    async def side_effect(*args, **kwargs):
        idx = call_count[0] % len(responses)
        call_count[0] += 1
        return responses[idx]

    client.chat.completions.create = AsyncMock(side_effect=side_effect)
    return client


def _write_fake_filled_csv(review_csv_path: Path, filled_csv_path: Path) -> None:
    """
    Simulate a human annotator: correct t001 level to 'lead' regardless of LLM value,
    and correct t003 job_type to 'tech' if it differs.
    This exercises the import→correction path regardless of mock call ordering.
    """
    rows = []
    with open(review_csv_path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            new_row = dict(row)
            if row["jd_id"] == "t001":
                new_row["human_level"] = "lead"
                new_row["human_reasoning"] = "10年以上经验，应为lead"
            if row["jd_id"] == "t003":
                new_row["human_job_type"] = "tech"
                new_row["human_reasoning"] = "确认为技术岗"
            rows.append(new_row)

    with open(filled_csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


# ---------------------------------------------------------------------------
# Simulation runner
# ---------------------------------------------------------------------------

def main():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        labeled_dir = tmp / "labeled"
        review_dir = tmp / "review"
        reports_dir = tmp / "reports"

        llm_out = labeled_dir / "jd_llm_labeled.jsonl"
        final_out = labeled_dir / "jd_labeled.jsonl"

        # --- Step 1: LLM annotation ---
        print("\n=== Step 1: LLM annotation ===")
        jds = [_make_clean_jd(r) for r in _SYNTHETIC_JDS_RAW]
        client = _make_mock_client(_SYNTHETIC_JDS_RAW)
        annotator = LLMAnnotator(client=client, model="mock", max_retries=1)
        results = asyncio.run(annotator.annotate_batch(jds, concurrency=3))
        annotator.write_labeled_jsonl(results, llm_out)
        print(f"  Annotated {len(results)} records → {llm_out.name}")
        for r in results:
            print(f"  {r.jd_id:6s}  {r.labels.job_type:8s}  {r.labels.level:8s}  conf={r.confidence:.3f}")

        # --- Step 2: Export review ---
        print("\n=== Step 2: Export review CSV ===")
        csv_path, guide_path = export_review(
            llm_out, review_dir,
            low_confidence_count=5,
            random_sample_count=3,
        )
        print(f"  CSV: {csv_path.name}  ({sum(1 for _ in csv_path.open(encoding='utf-8-sig')) - 1} rows)")
        print(f"  Guide: {guide_path.name}")

        # --- Step 3: Simulate human corrections ---
        print("\n=== Step 3: Simulate human review ===")
        filled_csv = review_dir / "human_review_queue_v1_filled.csv"
        _write_fake_filled_csv(csv_path, filled_csv)
        print(f"  Filled CSV written: {filled_csv.name}")

        # --- Step 4: Import review ---
        print("\n=== Step 4: Import review → final JSONL ===")
        total, corrected = import_review(llm_out, filled_csv, final_out)
        print(f"  Total={total}, Corrected={corrected} → {final_out.name}")

        # --- Step 5: Consistency analysis ---
        print("\n=== Step 5: Consistency analysis ===")
        stats = analyze_consistency(final_out, reports_dir)
        print(f"  Reviewed: {stats['reviewed_count']}")
        print(f"  Correction rate: {stats['correction_rate']:.1%}")
        for field, acc in stats.get("per_field_accuracy", {}).items():
            print(f"    {field:12s}: {acc:.1%}")

        # --- Step 6: Verify final JSONL ---
        print("\n=== Step 6: Final JSONL verification ===")
        final_records = []
        with open(final_out, encoding="utf-8") as f:
            for line in f:
                final_records.append(LabeledJD.model_validate_json(line))
        annotator_counts = {}
        for r in final_records:
            annotator_counts[r.annotator] = annotator_counts.get(r.annotator, 0) + 1
        print(f"  Total records: {len(final_records)}")
        for ann, cnt in sorted(annotator_counts.items()):
            print(f"    {ann}: {cnt}")

        print("\n=== SIMULATION COMPLETE ===")
        print("All pipeline stages ran without errors.")


if __name__ == "__main__":
    main()
