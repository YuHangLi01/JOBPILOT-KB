"""
Shared fixtures for interview dataset tests.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from kb_builder.schema import (
    InterviewTurn,
    RawInterview,
    StructuredInterview,
)


def make_raw_interview(
    interview_id: str = "abc123def456",
    source: str = "github_md",
    raw_text: str | None = None,
    company_hint: str | None = "字节跳动",
    position_hint: str | None = "前端",
    post_year: int | None = 2024,
) -> RawInterview:
    if raw_text is None:
        raw_text = (
            "字节跳动前端二面面经。面试官让我先自我介绍，我说了学校和项目。"
            "然后问我 React Hooks 的用法，我详细介绍了 useState、useEffect、useCallback。"
            "接着问了项目里如何处理并发请求，我说用了 Promise.all 加 AbortController。"
            "最后问了我有什么问题，面试结束。这是一段长达200字以上的完整面经文本用于测试。"
        )
    return RawInterview(
        interview_id=interview_id,
        source=source,  # type: ignore[arg-type]
        source_url=f"https://github.com/test/repo/blob/abc123/test.md",
        source_repo="test/repo",
        source_commit="abc123456789",
        crawled_at=datetime.now(UTC),
        title="字节跳动前端面经",
        company_hint=company_hint,
        position_hint=position_hint,
        raw_text=raw_text,
        post_year=post_year,
    )


def make_turns(
    count: int = 6,
    include_all_stages: bool = True,
) -> list[InterviewTurn]:
    if include_all_stages:
        return [
            InterviewTurn(turn_id=1, role="interviewer", content="请自我介绍", stage="intro"),
            InterviewTurn(turn_id=2, role="candidate", content="我叫[redacted]，主要做前端", stage="intro"),
            InterviewTurn(turn_id=3, role="interviewer", content="介绍你的项目", stage="project_deep_dive"),
            InterviewTurn(turn_id=4, role="candidate", content="做了一个求职助手项目", stage="project_deep_dive"),
            InterviewTurn(turn_id=5, role="interviewer", content="React Hooks 有哪些？", stage="tech_qa"),
            InterviewTurn(turn_id=6, role="candidate", content="useState, useEffect, useRef 等", stage="tech_qa"),
        ]
    return [
        InterviewTurn(turn_id=i, role="interviewer" if i % 2 == 1 else "candidate",
                      content=f"turn {i} content", stage="tech_qa")
        for i in range(1, count + 1)
    ]


def make_structured_interview(
    interview_id: str = "abc123def456",
    company: str = "字节跳动",
    position: str = "前端开发工程师",
    source: str = "github_md",
    quality_score: float = 0.85,
    outcome: str = "offer",
    turns: list[InterviewTurn] | None = None,
    stage_labels: list[str] | None = None,
    source_url: str | None = None,
) -> StructuredInterview:
    if turns is None:
        turns = make_turns()
    if stage_labels is None:
        stage_labels = ["intro", "project_deep_dive", "tech_qa"]
    return StructuredInterview(
        interview_id=interview_id,
        source=source,
        source_url=source_url or "https://github.com/test/repo/blob/abc123/test.md",
        crawled_at=datetime.now(UTC),
        company=company,
        position=position,
        year=2024,
        turns=turns,
        stage_labels=stage_labels,  # type: ignore[arg-type]
        outcome=outcome,  # type: ignore[arg-type]
        structurization_model="doubao-pro-4k",
        quality_score=quality_score,
        quality_reasons=["test fixture"],
    )
