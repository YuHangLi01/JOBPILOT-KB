"""
Human review exporter.

Reads jd_llm_labeled.jsonl, selects 150 records for human review:
  - top-100 lowest-confidence (sorted ascending)
  - random 50 from the remaining pool  (seed=42)

Outputs:
  - human_review_queue_v1.csv   — 16 columns; human_* columns are empty
  - human_review_guide.md       — fill instructions for annotators

The CSV columns are:
  jd_id, jd_text,
  llm_job_type, llm_sub_type, llm_level, llm_locale, llm_channel,
  llm_reasoning, llm_confidence,
  human_job_type, human_sub_type, human_level, human_locale, human_channel,
  human_reasoning, human_notes
"""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path

import structlog

from kb_builder.labeling.schema import LabeledJD

log = structlog.get_logger(__name__)

_HUMAN_COLS = [
    "human_job_type",
    "human_sub_type",
    "human_level",
    "human_locale",
    "human_channel",
    "human_reasoning",
    "human_notes",
]

_CSV_COLUMNS = [
    "jd_id", "jd_text",
    "llm_job_type", "llm_sub_type", "llm_level", "llm_locale", "llm_channel",
    "llm_reasoning", "llm_confidence",
    *_HUMAN_COLS,
]


def _load_labeled(path: Path) -> list[LabeledJD]:
    records: list[LabeledJD] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    records.append(LabeledJD.model_validate_json(line))
                except Exception as exc:
                    log.warning("export.parse_error", error=str(exc))
    return records


def _select_review_set(
    records: list[LabeledJD],
    low_confidence_count: int = 100,
    random_sample_count: int = 50,
    seed: int = 42,
) -> list[LabeledJD]:
    sorted_asc = sorted(records, key=lambda r: r.confidence)

    low_conf = sorted_asc[:low_confidence_count]
    low_conf_ids = {r.jd_id for r in low_conf}

    rest = [r for r in records if r.jd_id not in low_conf_ids]
    rng = random.Random(seed)
    random_sample = rng.sample(rest, min(random_sample_count, len(rest)))

    combined: list[LabeledJD] = []
    seen: set[str] = set()
    for r in low_conf + random_sample:
        if r.jd_id not in seen:
            combined.append(r)
            seen.add(r.jd_id)
    return combined


def _record_to_csv_row(r: LabeledJD) -> dict:
    llm_labels = r.llm_raw_output
    return {
        "jd_id": r.jd_id,
        "jd_text": r.jd_text,
        "llm_job_type": r.labels.job_type,
        "llm_sub_type": r.labels.sub_type,
        "llm_level": r.labels.level,
        "llm_locale": r.labels.locale,
        "llm_channel": r.labels.channel,
        "llm_reasoning": llm_labels.get("reasoning", ""),
        "llm_confidence": r.confidence,
        **{col: "" for col in _HUMAN_COLS},
    }


def export_review(
    llm_labeled_path: Path,
    output_dir: Path,
    low_confidence_count: int = 100,
    random_sample_count: int = 50,
    seed: int = 42,
) -> tuple[Path, Path]:
    """
    Export a human-review CSV and Markdown guide.

    Args:
        llm_labeled_path: Path to jd_llm_labeled.jsonl.
        output_dir: Directory to write CSV and guide files.
        low_confidence_count: Number of lowest-confidence records.
        random_sample_count: Number of randomly sampled records.
        seed: RNG seed for reproducibility.

    Returns:
        (csv_path, guide_path)
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    records = _load_labeled(llm_labeled_path)
    review_set = _select_review_set(
        records, low_confidence_count, random_sample_count, seed
    )

    csv_path = output_dir / "human_review_queue_v1.csv"
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=_CSV_COLUMNS)
        writer.writeheader()
        for r in review_set:
            writer.writerow(_record_to_csv_row(r))

    guide_path = output_dir / "human_review_guide.md"
    _write_guide(guide_path, len(review_set))

    log.info(
        "export_review.done",
        total_input=len(records),
        selected=len(review_set),
        csv=str(csv_path),
        guide=str(guide_path),
    )
    return csv_path, guide_path


def _write_guide(path: Path, n_rows: int) -> None:
    content = f"""# 人工复核指南

## 文件说明

- 本 CSV 共 {n_rows} 条记录，包含置信度最低的 100 条 + 随机抽取 50 条。
- 每行对应一个 JD，LLM 的标注结果已预填在 `llm_*` 列。
- **请只修改 `human_*` 列**，不要修改 `jd_id`、`jd_text` 和 `llm_*` 列。
- 如果认为 LLM 标注正确，对应 `human_*` 列留空即可。
- 完成后将文件重命名为 `human_review_queue_v1_filled.csv` 并放回同目录。

## 列说明

| 列名 | 说明 |
|------|------|
| `jd_id` | JD 唯一标识符（不可修改） |
| `jd_text` | JD 正文（不可修改） |
| `llm_job_type` | LLM 标注的职位类型 |
| `llm_sub_type` | LLM 标注的细分类型 |
| `llm_level` | LLM 标注的经验层级 |
| `llm_locale` | LLM 标注的语言（zh/en） |
| `llm_channel` | LLM 标注的渠道（social/campus） |
| `llm_reasoning` | LLM 的判断依据（供参考） |
| `llm_confidence` | LLM 置信度分数（0-1，越低越需要复核） |
| `human_job_type` | 人工修正的职位类型（留空=同意LLM） |
| `human_sub_type` | 人工修正的细分类型（留空=同意LLM） |
| `human_level` | 人工修正的经验层级（留空=同意LLM） |
| `human_locale` | 人工修正的语言（留空=同意LLM） |
| `human_channel` | 人工修正的渠道（留空=同意LLM） |
| `human_reasoning` | 修正依据说明（可选） |
| `human_notes` | 其他备注（可选） |

## 枚举值

| 字段 | 合法值 |
|------|--------|
| `job_type` | tech / product / design / ops / mgmt |
| `level` | junior / middle / senior / lead |
| `locale` | zh / en |
| `channel` | social / campus |

## sub_type 参考

- **tech**: frontend / backend / fullstack / algorithm / data / mobile / test / devops / security / embedded / other
- **product**: pm / growth / data_product / other
- **design**: ui / ux / visual / interaction / other
- **ops**: content / growth / bd / marketing / hr / finance / other
- **mgmt**: tech_lead / product_lead / executive / other
"""
    path.write_text(content, encoding="utf-8")
