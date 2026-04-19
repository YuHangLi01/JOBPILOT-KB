"""
Tests for LLM output parsing edge cases.

Validates that the labeling pipeline handles malformed/missing JSON from the
LLM gracefully (safe defaults, no crash, confidence=0.0).

Uses a mock client so no real LLM calls are made.
"""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kb_builder.labeling.schema import DEFAULT_LABELS, LabeledJD, Labels
from kb_builder.labeling.llm_annotator import LLMAnnotator
from kb_builder.schema import CleanJD


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_DEFAULT_JD_TEXT = (
    "后端工程师岗位，负责核心业务系统的设计与开发，"
    "需要3年以上Python/Java开发经验，"
    "熟悉微服务架构与分布式系统，"
    "有高并发系统设计经验者优先，"
    "本科及以上学历，计算机相关专业，"
    "地点：北京，薪资：20-35K。"
)


def _make_clean_jd(jd_id="jd_001", text=_DEFAULT_JD_TEXT):
    from datetime import datetime, timezone  # noqa: PLC0415

    t = text if len(text) >= 200 else text + "。" * (200 - len(text))
    return CleanJD(
        jd_id=jd_id,
        jd_text=t,
        source="zhilian_2025",
        company="TestCo",
        job_title="后端工程师",
        location="北京",
        crawled_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
        char_length=len(t),
        language="zh",
    )


def _mock_completion(content: str):
    """Build a mock openai completion response with given content string."""
    choice = MagicMock()
    choice.message.content = content
    response = MagicMock()
    response.choices = [choice]
    return response


def _make_annotator(mock_response):
    """Build an LLMAnnotator whose client always returns mock_response."""
    client = MagicMock()
    client.chat = MagicMock()
    client.chat.completions = MagicMock()
    client.chat.completions.create = AsyncMock(return_value=mock_response)
    return LLMAnnotator(client=client, model="mock-model", max_retries=1)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestSuccessfulParse:
    def test_well_formed_json(self):
        payload = {
            "job_type": "tech",
            "sub_type": "backend",
            "level": "middle",
            "locale": "zh",
            "channel": "social",
            "reasoning": "后端岗+3年经验",
        }
        annotator = _make_annotator(_mock_completion(json.dumps(payload, ensure_ascii=False)))
        jd = _make_clean_jd()
        result = asyncio.run(annotator.annotate_one(jd))

        assert isinstance(result, LabeledJD)
        assert result.labels.job_type == "tech"
        assert result.labels.level == "middle"
        assert result.annotator == "llm_only"
        assert 0.0 <= result.confidence <= 1.0
        assert result.jd_id == jd.jd_id

    def test_skills_derived_for_tech_senior(self):
        payload = {
            "job_type": "tech",
            "sub_type": "backend",
            "level": "senior",
            "locale": "zh",
            "channel": "social",
            "reasoning": "高级后端",
        }
        annotator = _make_annotator(_mock_completion(json.dumps(payload)))
        jd = _make_clean_jd()
        result = asyncio.run(annotator.annotate_one(jd))

        assert "github_scan" in result.expected_skills
        assert "en_translate" in result.forbidden_skills


class TestMalformedJSON:
    def test_empty_string_falls_back_to_defaults(self):
        annotator = _make_annotator(_mock_completion(""))
        jd = _make_clean_jd()
        result = asyncio.run(annotator.annotate_one(jd))

        assert isinstance(result, LabeledJD)
        assert result.confidence == 0.0
        assert result.annotator == "llm_only"
        assert result.labels.job_type == DEFAULT_LABELS.job_type

    def test_not_json_falls_back_to_defaults(self):
        annotator = _make_annotator(_mock_completion("Sorry, I cannot classify this."))
        jd = _make_clean_jd()
        result = asyncio.run(annotator.annotate_one(jd))

        assert result.confidence == 0.0
        assert result.annotator == "llm_only"

    def test_partial_json_uses_defaults_for_missing_fields(self):
        """Partial JSON — some fields present, rest fall back."""
        annotator = _make_annotator(_mock_completion('{"job_type": "tech"}'))
        jd = _make_clean_jd()
        result = asyncio.run(annotator.annotate_one(jd))

        assert result.labels.job_type == "tech"
        assert result.labels.level in ("junior", "middle", "senior", "lead", "ops")

    def test_invalid_enum_value_falls_back(self):
        """Invalid enum value in LLM output → defaults used."""
        payload = {
            "job_type": "hacker",  # invalid
            "sub_type": "other",
            "level": "middle",
            "locale": "zh",
            "channel": "social",
            "reasoning": "test",
        }
        annotator = _make_annotator(_mock_completion(json.dumps(payload)))
        jd = _make_clean_jd()
        result = asyncio.run(annotator.annotate_one(jd))

        # Should not raise; should use safe defaults
        assert isinstance(result, LabeledJD)
        assert result.labels.job_type in ("tech", "product", "design", "ops", "mgmt")


class TestRetryBehaviour:
    def test_retries_on_exception(self):
        """LLM raises on first call, succeeds on second."""
        good_payload = json.dumps({
            "job_type": "ops", "sub_type": "bd", "level": "middle",
            "locale": "zh", "channel": "social", "reasoning": "ok",
        })
        client = MagicMock()
        client.chat.completions.create = AsyncMock(
            side_effect=[
                Exception("timeout"),          # first attempt fails
                _mock_completion(good_payload), # second succeeds
            ]
        )
        annotator = LLMAnnotator(client=client, model="mock", max_retries=2)
        jd = _make_clean_jd()
        result = asyncio.run(annotator.annotate_one(jd))

        assert result.labels.job_type == "ops"
        assert result.confidence > 0.0

    def test_all_retries_exhausted_returns_safe_defaults(self):
        """All attempts fail → safe defaults, confidence=0.0."""
        client = MagicMock()
        client.chat.completions.create = AsyncMock(
            side_effect=Exception("network error")
        )
        annotator = LLMAnnotator(client=client, model="mock", max_retries=1)
        jd = _make_clean_jd()
        result = asyncio.run(annotator.annotate_one(jd))

        assert result.confidence == 0.0
        assert result.annotator == "llm_only"
        assert result.review_notes is not None


class TestConfidenceScore:
    def test_confidence_decreases_for_uncertain_reasoning(self):
        payload_uncertain = {
            "job_type": "ops", "sub_type": "other", "level": "middle",
            "locale": "zh", "channel": "social",
            "reasoning": "可能是运营岗",  # contains hedge word
        }
        payload_certain = {
            "job_type": "ops", "sub_type": "other", "level": "middle",
            "locale": "zh", "channel": "social",
            "reasoning": "运营岗，社招，中文JD",
        }
        ann_u = _make_annotator(_mock_completion(json.dumps(payload_uncertain, ensure_ascii=False)))
        ann_c = _make_annotator(_mock_completion(json.dumps(payload_certain, ensure_ascii=False)))
        jd = _make_clean_jd(text="运营总监岗位，需要5年经验，负责用户增长。")
        r_u = asyncio.run(ann_u.annotate_one(jd))
        r_c = asyncio.run(ann_c.annotate_one(jd))

        assert r_u.confidence < r_c.confidence
