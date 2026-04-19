"""
Interview distribution analyzer.

Produces:
  interview_distribution_report.md
  company_distribution.png
  stage_coverage.png
  source_distribution.png
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import structlog

from kb_builder.schema import StructuredInterview

log = structlog.get_logger()


def run_analysis(
    records: list[StructuredInterview],
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    n = len(records)
    if n == 0:
        log.warning("analyzer.empty_input")
        return

    # Counters
    company_counter: Counter = Counter()
    outcome_counter: Counter = Counter()
    source_counter: Counter = Counter()
    stage_counter: Counter = Counter()
    repo_counter: Counter = Counter()
    year_counter: Counter = Counter()
    turns_total = 0
    all_stages = ["intro", "project_deep_dive", "tech_qa", "scenario", "reverse", "closing"]

    for rec in records:
        company_counter[rec.company] += 1
        outcome_counter[rec.outcome] += 1
        source_counter[rec.source] += 1
        turns_total += len(rec.turns)
        if rec.year:
            year_counter[str(rec.year)] += 1
        for stage in rec.stage_labels:
            stage_counter[stage] += 1
        if rec.source == "github_md" and rec.source_url:
            # Extract owner/repo from URL
            parts = rec.source_url.split("/")
            if len(parts) >= 5:
                repo_id = f"{parts[3]}/{parts[4]}"
                repo_counter[repo_id] += 1

    avg_turns = turns_total / n

    # ----- Write report -----
    report_lines = [
        "# Interview Dataset Distribution Report\n",
        f"**Total records:** {n}\n",
        f"**Average turns per interview:** {avg_turns:.1f}\n\n",
    ]

    # Top companies
    report_lines.append("## Top 15 Companies\n")
    report_lines.append("| Company | Count |\n|---------|-------|\n")
    for company, count in company_counter.most_common(15):
        report_lines.append(f"| {company} | {count} |\n")

    # Outcome distribution
    report_lines.append("\n## Outcome Distribution\n")
    report_lines.append("| Outcome | Count | % |\n|---------|-------|---|\n")
    for outcome, count in outcome_counter.most_common():
        report_lines.append(f"| {outcome} | {count} | {100*count/n:.1f}% |\n")

    # Stage coverage
    report_lines.append("\n## Stage Coverage\n")
    report_lines.append("| Stage | Records | Coverage |\n|-------|---------|----------|\n")
    for stage in all_stages:
        cnt = stage_counter.get(stage, 0)
        report_lines.append(f"| {stage} | {cnt} | {100*cnt/n:.1f}% |\n")

    # Source distribution
    report_lines.append("\n## Source Distribution\n")
    report_lines.append("| Source | Count | % |\n|--------|-------|---|\n")
    for src, count in source_counter.most_common():
        report_lines.append(f"| {src} | {count} | {100*count/n:.1f}% |\n")

    # Per-GitHub-repo distribution
    if repo_counter:
        report_lines.append("\n## GitHub Repo Contributions\n")
        report_lines.append("| Repo | Count | % |\n|------|-------|---|\n")
        for repo, count in repo_counter.most_common(15):
            report_lines.append(f"| {repo} | {count} | {100*count/n:.1f}% |\n")

    # Year distribution
    if year_counter:
        report_lines.append("\n## Year Distribution\n")
        report_lines.append("| Year | Count |\n|------|-------|\n")
        for year, count in sorted(year_counter.items()):
            report_lines.append(f"| {year} | {count} |\n")

    report_path = output_dir / "interview_distribution_report.md"
    report_path.write_text("".join(report_lines), encoding="utf-8")
    log.info("analyzer.report_written", path=str(report_path))

    # ----- Charts -----
    _write_charts(
        company_counter, outcome_counter, source_counter,
        stage_counter, all_stages, n, output_dir
    )


def _write_charts(
    company_counter: Counter,
    outcome_counter: Counter,
    source_counter: Counter,
    stage_counter: Counter,
    all_stages: list[str],
    n: int,
    output_dir: Path,
) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        log.warning("analyzer.matplotlib_missing")
        return

    # 1. Company distribution (top 15)
    fig, ax = plt.subplots(figsize=(10, 6))
    top = company_counter.most_common(15)
    names, counts = zip(*top) if top else ([], [])
    bars = ax.barh(list(names)[::-1], list(counts)[::-1], color="#4C72B0")
    ax.set_xlabel("Records")
    ax.set_title("Interview Records by Company (Top 15)")
    for bar in bars:
        ax.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height() / 2,
                str(int(bar.get_width())), va="center", fontsize=8)
    plt.tight_layout()
    path = output_dir / "company_distribution.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    log.info("analyzer.chart_written", path=str(path))

    # 2. Stage coverage
    fig, ax = plt.subplots(figsize=(9, 5))
    stage_counts = [stage_counter.get(s, 0) for s in all_stages]
    bars = ax.bar(all_stages, stage_counts, color="#DD8452")
    ax.set_ylabel("Records")
    ax.set_title("Stage Coverage Across Interviews")
    ax.set_ylim(0, max(stage_counts or [1]) * 1.15)
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                str(int(bar.get_height())), ha="center", fontsize=9)
    plt.xticks(rotation=25, ha="right")
    plt.tight_layout()
    path = output_dir / "stage_coverage.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    log.info("analyzer.chart_written", path=str(path))

    # 3. Source distribution (pie)
    fig, ax = plt.subplots(figsize=(7, 7))
    src_labels = list(source_counter.keys())
    src_vals = [source_counter[s] for s in src_labels]
    ax.pie(src_vals, labels=src_labels, autopct="%1.1f%%", startangle=140)
    ax.set_title("Interview Records by Data Source")
    plt.tight_layout()
    path = output_dir / "source_distribution.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    log.info("analyzer.chart_written", path=str(path))
