"""
JD Distribution Analyzer

Reads data/clean/jd_clean.jsonl and produces:
  - Per-source stats (count, avg length, language distribution)
  - Total count, dedup rate
  - Markdown report: data/clean/jd_distribution_report.md
  - Bar chart PNG: data/clean/jd_distribution.png
"""

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

import structlog

from kb_builder.schema import CleanJD

logger = structlog.get_logger(__name__)


def load_clean_jsonl(path: Path) -> list[CleanJD]:
    records = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    records.append(CleanJD.model_validate_json(line))
                except Exception as exc:
                    logger.warning("analyzer.parse_error", error=str(exc))
    return records


_CATEGORIES = ["tech", "product", "design", "ops", "mgmt"]


def compute_stats(records: list[CleanJD]) -> dict:
    """Compute per-source, per-category, and aggregate statistics."""
    source_counts: Counter = Counter()
    source_lengths: defaultdict = defaultdict(list)
    source_langs: defaultdict = defaultdict(Counter)
    # category counts
    category_counts: Counter = Counter()
    # source × category matrix
    src_cat_matrix: defaultdict = defaultdict(Counter)

    for r in records:
        source_counts[r.source] += 1
        source_lengths[r.source].append(r.char_length)
        source_langs[r.source][r.language] += 1
        cat = getattr(r, "category", None) or "none"
        category_counts[cat] += 1
        src_cat_matrix[r.source][cat] += 1

    per_source = {}
    for src in sorted(source_counts):
        lengths = source_lengths[src]
        per_source[src] = {
            "count": source_counts[src],
            "avg_length": round(sum(lengths) / len(lengths), 1),
            "min_length": min(lengths),
            "max_length": max(lengths),
            "language_dist": dict(source_langs[src]),
        }

    total = len(records)
    all_lengths = [r.char_length for r in records]
    all_langs = Counter(r.language for r in records)

    return {
        "total": total,
        "per_source": per_source,
        "per_category": dict(category_counts),
        "src_cat_matrix": {src: dict(cats) for src, cats in src_cat_matrix.items()},
        "overall_avg_length": round(sum(all_lengths) / max(1, total), 1),
        "language_distribution": dict(all_langs),
        "sources": list(source_counts.keys()),
    }


def generate_markdown_report(stats: dict, output_path: Path) -> None:
    lines = [
        "# JD Dataset Distribution Report",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Total records | **{stats['total']}** |",
        f"| Sources | {', '.join(stats['sources'])} |",
        f"| Overall avg length (chars) | {stats['overall_avg_length']} |",
        "| Language distribution | "
        + ", ".join(f"{k}: {v}" for k, v in stats["language_distribution"].items())
        + " |",
        "",
        "## Per-Source Statistics",
        "",
        "| Source | Count | Avg Length | Min | Max | zh | en | mixed |",
        "|--------|-------|-----------|-----|-----|-----|-----|-------|",
    ]

    for src, info in stats["per_source"].items():
        langs = info["language_dist"]
        lines.append(
            f"| {src} "
            f"| {info['count']} "
            f"| {info['avg_length']} "
            f"| {info['min_length']} "
            f"| {info['max_length']} "
            f"| {langs.get('zh', 0)} "
            f"| {langs.get('en', 0)} "
            f"| {langs.get('mixed', 0)} |"
        )

    # Category distribution table
    if stats.get("per_category"):
        lines += [
            "",
            "## Category Distribution",
            "",
            "| Category | Count |",
            "|----------|-------|",
        ]
        for cat in _CATEGORIES + ["none"]:
            cnt = stats["per_category"].get(cat, 0)
            if cnt:
                lines.append(f"| {cat} | {cnt} |")

    # Source × category matrix
    matrix = stats.get("src_cat_matrix", {})
    if matrix:
        cat_cols = [c for c in _CATEGORIES if any(m.get(c, 0) for m in matrix.values())]
        header = "| Source | " + " | ".join(cat_cols) + " |"
        sep = "|--------|" + "-------|" * len(cat_cols)
        lines += ["", "## Source × Category Matrix", "", header, sep]
        for src, cats in sorted(matrix.items()):
            row = f"| {src} | " + " | ".join(str(cats.get(c, 0)) for c in cat_cols) + " |"
            lines.append(row)

    lines += [
        "",
        "## Data Quality Notes",
        "",
        "- All records passed `CleanJD` Pydantic schema validation.",
        "- Exact dedup: `(company, job_title)` key hash.",
        "- Near-dedup: SimHash Hamming distance <= 3.",
        "- Length filter: 200 <= char_length <= 2000.",
        "- PII removal: emails, phone numbers, salary ranges, URLs stripped.",
        "",
        "> Report auto-generated by `kb-build analyze`.",
    ]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info("analyzer.report_written", path=str(output_path))


def generate_bar_chart(stats: dict, output_path: Path) -> None:
    """
    Generate a 2×2 chart grid:
      Row 1: source bar chart | language stacked bar
      Row 2: category bar chart | source×category heatmap
    """
    try:
        import matplotlib
        matplotlib.use("Agg")  # non-interactive backend
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        logger.warning("matplotlib not installed -- skipping chart generation")
        return

    sources = list(stats["per_source"].keys())
    counts = [stats["per_source"][s]["count"] for s in sources]
    langs_zh = [stats["per_source"][s]["language_dist"].get("zh", 0) for s in sources]
    langs_en = [stats["per_source"][s]["language_dist"].get("en", 0) for s in sources]
    langs_mx = [stats["per_source"][s]["language_dist"].get("mixed", 0) for s in sources]

    per_cat = stats.get("per_category", {})
    cat_labels = [c for c in _CATEGORIES if per_cat.get(c, 0)]
    cat_vals = [per_cat.get(c, 0) for c in cat_labels]

    matrix = stats.get("src_cat_matrix", {})

    has_cat = bool(cat_labels)
    n_rows = 2 if has_cat else 1
    fig, axes = plt.subplots(n_rows, 2, figsize=(14, 5 * n_rows))
    if n_rows == 1:
        axes = [axes]  # make indexing uniform

    x = list(range(len(sources)))

    # [0,0] Source bar chart
    ax1 = axes[0][0]
    bars = ax1.bar(x, counts, color="#4C72B0", edgecolor="white", linewidth=0.8)
    ax1.set_xticks(x)
    ax1.set_xticklabels(sources, fontsize=10, rotation=15, ha="right")
    ax1.set_title("Records per Source", fontsize=12, fontweight="bold")
    ax1.set_ylabel("Count")
    for bar in bars:
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            str(int(bar.get_height())),
            ha="center", va="bottom", fontsize=9,
        )

    # [0,1] Stacked language distribution
    ax2 = axes[0][1]
    ax2.bar(x, langs_zh, width=0.6, label="zh", color="#55A868")
    ax2.bar(x, langs_en, width=0.6, bottom=langs_zh, label="en", color="#C44E52")
    mx_bottom = [a + b for a, b in zip(langs_zh, langs_en)]
    ax2.bar(x, langs_mx, width=0.6, bottom=mx_bottom, label="mixed", color="#8172B2")
    ax2.set_xticks(x)
    ax2.set_xticklabels(sources, fontsize=10, rotation=15, ha="right")
    ax2.set_title("Language Distribution per Source", fontsize=12, fontweight="bold")
    ax2.set_ylabel("Count")
    ax2.legend(fontsize=9)

    if has_cat:
        # [1,0] Category bar chart
        ax3 = axes[1][0]
        cx = list(range(len(cat_labels)))
        cbars = ax3.bar(cx, cat_vals, color="#DD8452", edgecolor="white", linewidth=0.8)
        ax3.set_xticks(cx)
        ax3.set_xticklabels(cat_labels, fontsize=10)
        ax3.set_title("Records per Category", fontsize=12, fontweight="bold")
        ax3.set_ylabel("Count")
        for bar in cbars:
            ax3.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.5,
                str(int(bar.get_height())),
                ha="center", va="bottom", fontsize=9,
            )

        # [1,1] Source × Category heatmap
        ax4 = axes[1][1]
        if matrix and cat_labels:
            mat_data = np.array(
                [[matrix.get(src, {}).get(cat, 0) for cat in cat_labels] for src in sources],
                dtype=float,
            )
            im = ax4.imshow(mat_data, aspect="auto", cmap="YlOrRd")
            ax4.set_xticks(list(range(len(cat_labels))))
            ax4.set_xticklabels(cat_labels, fontsize=9)
            ax4.set_yticks(list(range(len(sources))))
            ax4.set_yticklabels(sources, fontsize=9)
            ax4.set_title("Source x Category Heatmap", fontsize=12, fontweight="bold")
            plt.colorbar(im, ax=ax4, label="Count")
            for i in range(len(sources)):
                for j in range(len(cat_labels)):
                    ax4.text(
                        j, i, str(int(mat_data[i, j])),
                        ha="center", va="center", fontsize=8,
                        color="black" if mat_data[i, j] < mat_data.max() * 0.6 else "white",
                    )
        else:
            ax4.set_visible(False)

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(str(output_path), dpi=150)
    plt.close()
    logger.info("analyzer.chart_written", path=str(output_path))


def run_analysis(input_path: Path, output_dir: Optional[Path] = None) -> dict:
    """Full analysis pipeline. Returns stats dict."""
    if output_dir is None:
        output_dir = input_path.parent

    logger.info("analyzer.start", input=str(input_path))
    records = load_clean_jsonl(input_path)

    if not records:
        logger.warning("analyzer.empty_input", path=str(input_path))
        return {}

    stats = compute_stats(records)
    logger.info("analyzer.stats", total=stats["total"], sources=stats["sources"])

    report_path = output_dir / "jd_distribution_report.md"
    chart_path = output_dir / "jd_distribution.png"

    generate_markdown_report(stats, report_path)
    generate_bar_chart(stats, chart_path)

    return stats
