"""
Tests for the interview structurizer — focused on the LLM output parser
and business logic (no actual LLM calls).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from kb_builder.schema import RawInterview, StructuredInterview
from kb_builder.structurizing.structurizer import _is_qa_merged, _parse_llm_output


def _make_valid_output_dict(
    company: str = "字节跳动",
    quality_score: float = 0.85,
    turns_count: int = 6,
) -> dict:
    turns = [
        {"turn_id": 1, "role": "interviewer", "content": "请自我介绍", "stage": "intro"},
        {"turn_id": 2, "role": "candidate", "content": "我是XX，主要方向前端", "stage": "intro"},
        {"turn_id": 3, "role": "interviewer", "content": "介绍一下你的项目", "stage": "project_deep_dive"},
        {"turn_id": 4, "role": "candidate", "content": "做了一个求职助手", "stage": "project_deep_dive"},
        {"turn_id": 5, "role": "interviewer", "content": "React有哪些常见Hooks", "stage": "tech_qa"},
        {"turn_id": 6, "role": "candidate", "content": "useState, useEffect, useCallback等", "stage": "tech_qa"},
    ]
    return {
        "company": company,
        "position": "前端开发工程师",
        "level": None,
        "year": 2024,
        "turns": turns[:turns_count],
        "stage_labels": ["intro", "project_deep_dive", "tech_qa"],
        "outcome": "offer",
        "quality_score": quality_score,
        "quality_reasons": ["test"],
    }


def _make_raw() -> RawInterview:
    return RawInterview(
        interview_id="test123abc",
        source="github_md",
        crawled_at=datetime.now(UTC),
        raw_text="这是一段面试经历，字数超过100字。" * 10,
    )


class TestParseLLMOutput:
    def test_valid_json_parsed(self) -> None:
        raw = _make_raw()
        data = _make_valid_output_dict()
        result = _parse_llm_output(json.dumps(data, ensure_ascii=False), raw, "test-model")
        assert result is not None
        assert result.company == "字节跳动"
        assert result.structurization_model == "test-model"

    def test_company_normalized_on_parse(self) -> None:
        raw = _make_raw()
        data = _make_valid_output_dict(company="字节")
        result = _parse_llm_output(json.dumps(data, ensure_ascii=False), raw, "test-model")
        assert result is not None
        assert result.company == "字节跳动"

    def test_invalid_json_returns_none(self) -> None:
        raw = _make_raw()
        result = _parse_llm_output("NOT JSON AT ALL", raw, "test-model")
        assert result is None

    def test_json_in_code_fence_extracted(self) -> None:
        raw = _make_raw()
        data = _make_valid_output_dict()
        fenced = f"```json\n{json.dumps(data, ensure_ascii=False)}\n```"
        result = _parse_llm_output(fenced, raw, "test-model")
        assert result is not None
        assert result.company == "字节跳动"

    def test_invalid_schema_returns_none(self) -> None:
        raw = _make_raw()
        bad_data = {"company": "字节跳动", "position": "前端"}  # missing required fields
        result = _parse_llm_output(json.dumps(bad_data), raw, "test-model")
        assert result is None

    def test_injects_interview_id_from_raw(self) -> None:
        raw = _make_raw()
        data = _make_valid_output_dict()
        result = _parse_llm_output(json.dumps(data, ensure_ascii=False), raw, "test-model")
        assert result is not None
        assert result.interview_id == raw.interview_id


class TestIsQaMerged:
    def test_kaggle_qa_is_merged(self) -> None:
        raw = RawInterview(
            interview_id="k001",
            source="kaggle_qa",
            crawled_at=datetime.now(UTC),
            raw_text="Q1: 问题\nA1: 答案，这里需要更多内容来满足100字的最小长度要求。" * 5,
        )
        assert _is_qa_merged(raw) is True

    def test_hf_qa_is_merged(self) -> None:
        raw = RawInterview(
            interview_id="h001",
            source="hf_qa",
            crawled_at=datetime.now(UTC),
            raw_text="Q1: 问题\nA1: 答案，这里需要更多内容来满足100字的最小长度要求。" * 5,
        )
        assert _is_qa_merged(raw) is True

    def test_github_narrative_not_merged(self) -> None:
        raw = RawInterview(
            interview_id="g001",
            source="github_md",
            crawled_at=datetime.now(UTC),
            raw_text="这是一次真实的面试经历，面试官先让我自我介绍。" * 10,
        )
        assert _is_qa_merged(raw) is False

    def test_github_qa_style_is_merged(self) -> None:
        raw = RawInterview(
            interview_id="g002",
            source="github_md",
            crawled_at=datetime.now(UTC),
            raw_text="Q1: 问题\nA1: 答案，需要足够长。" * 15,
        )
        assert _is_qa_merged(raw) is True

    def test_synthetic_not_merged(self) -> None:
        raw = RawInterview(
            interview_id="s001",
            source="synthetic",
            crawled_at=datetime.now(UTC),
            raw_text="这是LLM合成的面试经历，包含完整的面试过程描述。" * 10,
        )
        assert _is_qa_merged(raw) is False
