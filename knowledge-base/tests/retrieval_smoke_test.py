"""
Retrieval smoke tests (P2.3).

These 20 tests verify:
  - Splitters produce well-formed chunks with correct metadata
  - Orchestrator builds correct row dicts without Milvus (dry-run)
  - Embedder stub returns correct shapes
  - CLI module imports cleanly and commands are registered

The tests are designed to run WITHOUT a live Milvus instance.
Live Milvus tests are tagged with @pytest.mark.integration and skipped by default.

Pass rate target: ≥ 85% (17 / 20).
"""

from __future__ import annotations

import json
import textwrap
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_labeled_jd(jd_id: str = "abc123", jd_text: str | None = None):
    from kb_builder.labeling.schema import LabeledJD, Labels
    if jd_text is None:
        jd_text = (
            "岗位职责：\n负责后端服务开发，参与系统架构设计，优化接口性能。\n\n"
            "任职要求：\n熟悉 Java / Go；有微服务经验；本科及以上学历。\n\n"
            "加分项：\n有 Kafka、Redis 使用经验者优先。\n" * 2
        )
    return LabeledJD(
        jd_id=jd_id,
        jd_text=jd_text,
        labels=Labels(
            job_type="tech",
            sub_type="backend",
            level="middle",
            locale="zh",
            channel="social",
        ),
        expected_skills=["Java", "Go"],
        forbidden_skills=[],
        annotator="llm_only",
        confidence=0.92,
        llm_raw_output={},
    )


def _make_structured_interview(interview_id: str = "iv001"):
    from kb_builder.schema import StructuredInterview, InterviewTurn
    return StructuredInterview(
        interview_id=interview_id,
        source="github_md",
        crawled_at=datetime.now(UTC),
        company="字节跳动",
        position="后端工程师",
        level="P6",
        year=2024,
        turns=[
            InterviewTurn(turn_id=1, role="interviewer", content="请简单自我介绍一下。", stage="intro"),
            InterviewTurn(turn_id=2, role="candidate", content="我叫张三，有 5 年后端经验，主要做 Java 微服务开发。", stage="intro"),
            InterviewTurn(turn_id=3, role="interviewer", content="说说你最近做的一个复杂项目？", stage="project_deep_dive"),
            InterviewTurn(turn_id=4, role="candidate", content="我主导了一个实时推荐系统改造，将延迟从 200ms 降至 50ms。", stage="project_deep_dive"),
            InterviewTurn(turn_id=5, role="interviewer", content="JVM GC 调优你了解吗？讲一下 G1 和 ZGC 的区别。", stage="tech_qa"),
            InterviewTurn(turn_id=6, role="candidate", content="G1 适合低暂停时间场景，ZGC 是超低延迟 GC，暂停时间 < 1ms。", stage="tech_qa"),
        ],
        stage_labels=["intro", "project_deep_dive", "tech_qa"],
        outcome="offer",
        structurization_model="gpt-4o",
        quality_score=0.9,
    )


# ---------------------------------------------------------------------------
# TC01-TC05: JD Splitter
# ---------------------------------------------------------------------------

class TestJDSplitter:
    def test_tc01_section_aware_split_produces_multiple_chunks(self):
        """TC01: JD with explicit sections splits into ≥ 3 chunks."""
        from kb_builder.ingest.splitters import split_jd
        jd = _make_labeled_jd()
        chunks = split_jd(jd)
        assert len(chunks) >= 3

    def test_tc02_chunk_types_include_known_sections(self):
        """TC02: Chunk types include at least one of responsibilities/requirements/perks."""
        from kb_builder.ingest.splitters import split_jd
        jd = _make_labeled_jd()
        chunks = split_jd(jd)
        types = {c.chunk_type for c in chunks}
        known = {"responsibilities", "requirements", "perks", "benefits", "full"}
        assert types & known, f"No known chunk types found; got {types}"

    def test_tc03_metadata_propagated_to_chunks(self):
        """TC03: Labels metadata (level, job_type, sub_type) propagated to JDChunk."""
        from kb_builder.ingest.splitters import split_jd
        jd = _make_labeled_jd()
        chunks = split_jd(jd)
        for chunk in chunks:
            assert chunk.level == "middle"
            assert chunk.job_type == "tech"
            assert chunk.sub_type == "backend"
            assert chunk.source_id == jd.jd_id

    def test_tc04_fallback_on_no_headers(self):
        """TC04: JD without section headers falls back to sliding-window chunks."""
        from kb_builder.ingest.splitters import split_jd
        plain_text = "这是一个没有任何标题的纯文本岗位描述。" * 30
        jd = _make_labeled_jd(jd_text=plain_text)
        chunks = split_jd(jd)
        assert len(chunks) >= 1
        for chunk in chunks:
            assert chunk.chunk_type == "full"

    def test_tc05_doc_id_unique_per_chunk(self):
        """TC05: Each JDChunk has a unique doc_id."""
        from kb_builder.ingest.splitters import split_jd
        jd = _make_labeled_jd()
        chunks = split_jd(jd)
        ids = [c.doc_id for c in chunks]
        assert len(ids) == len(set(ids)), "Duplicate doc_id in JD chunks"


# ---------------------------------------------------------------------------
# TC06-TC10: Interview Splitter
# ---------------------------------------------------------------------------

class TestInterviewSplitter:
    def test_tc06_header_chunk_always_produced(self):
        """TC06: First chunk is always a header/context chunk."""
        from kb_builder.ingest.splitters import split_interview
        iv = _make_structured_interview()
        chunks = split_interview(iv)
        assert chunks[0].stage == "header"
        assert "字节跳动" in chunks[0].text

    def test_tc07_turn_count_matches_source(self):
        """TC07: Number of non-header chunks equals number of turn groups."""
        from kb_builder.ingest.splitters import split_interview
        iv = _make_structured_interview()
        chunks = split_interview(iv)
        non_header = [c for c in chunks if c.stage != "header"]
        total_turn_ids = sum(len(c.turn_ids) for c in non_header)
        assert total_turn_ids == len(iv.turns)

    def test_tc08_metadata_on_turn_chunks(self):
        """TC08: company, position, level, year propagated to every turn chunk."""
        from kb_builder.ingest.splitters import split_interview
        iv = _make_structured_interview()
        chunks = split_interview(iv)
        for c in chunks:
            assert c.company == "字节跳动"
            assert c.position == "后端工程师"
            assert c.level == "P6"
            assert c.year == 2024

    def test_tc09_stage_labels_on_turn_chunks(self):
        """TC09: Turn chunk stages match the original InterviewTurn stage."""
        from kb_builder.ingest.splitters import split_interview
        iv = _make_structured_interview()
        chunks = split_interview(iv)
        turn_chunks = [c for c in chunks if c.stage not in ("header",)]
        stages = {c.stage for c in turn_chunks}
        assert "intro" in stages
        assert "tech_qa" in stages

    def test_tc10_no_empty_text_chunks(self):
        """TC10: No chunk has empty text."""
        from kb_builder.ingest.splitters import split_interview
        iv = _make_structured_interview()
        chunks = split_interview(iv)
        for c in chunks:
            assert c.text.strip(), f"Empty text on chunk {c.doc_id}"


# ---------------------------------------------------------------------------
# TC11-TC14: User Splitter
# ---------------------------------------------------------------------------

SAMPLE_RESUME_MD = textwrap.dedent("""\
    # 张三 · 前端工程师

    **目标岗位：** 前端架构师
    **工作经验：** 5

    ## 工作经历

    ### 腾讯 · 高级前端工程师（2021 – 至今）

    负责微信 Web 端核心功能开发，优化首屏加载时间 50%。

    ### 字节跳动 · 前端工程师（2019 – 2021）

    参与抖音 Web 版开发，日活支撑 1000 万。

    ## 技术栈

    React 18、TypeScript、Webpack、Vite、Node.js

    ## 教育背景

    北京大学 · 计算机科学 · 本科 2015–2019
""")


class TestUserSplitter:
    def test_tc11_sections_split_by_headers(self):
        """TC11: Markdown headers produce distinct chunks."""
        from kb_builder.ingest.splitters import split_user_resume
        chunks = split_user_resume(SAMPLE_RESUME_MD, "resume_zhangsan.md")
        assert len(chunks) >= 2

    def test_tc12_user_meta_extracted(self):
        """TC12: position_target and years_exp extracted from resume header."""
        from kb_builder.ingest.splitters import split_user_resume
        chunks = split_user_resume(SAMPLE_RESUME_MD, "resume_zhangsan.md")
        meta = {c.position_target for c in chunks if c.position_target}
        assert meta, "position_target not extracted"
        exp = {c.years_exp for c in chunks if c.years_exp}
        assert exp and 5 in exp, f"years_exp not extracted correctly: {exp}"

    def test_tc13_source_id_from_filename(self):
        """TC13: source_id equals file stem."""
        from kb_builder.ingest.splitters import split_user_resume
        chunks = split_user_resume(SAMPLE_RESUME_MD, "resume_zhangsan.md")
        for c in chunks:
            assert c.source_id == "resume_zhangsan"

    def test_tc14_no_empty_chunks_user(self):
        """TC14: All user chunks have non-empty text."""
        from kb_builder.ingest.splitters import split_user_resume
        chunks = split_user_resume(SAMPLE_RESUME_MD, "resume_zhangsan.md")
        for c in chunks:
            assert c.text.strip(), f"Empty text on chunk {c.doc_id}"


# ---------------------------------------------------------------------------
# TC15-TC17: Embedder stub
# ---------------------------------------------------------------------------

class TestEmbedderStub:
    def test_tc15_stub_returns_correct_shapes(self):
        """TC15: Stub embedder returns lists of correct length."""
        from kb_builder.ingest.embedder import BGEEmbedder, EMBEDDING_DIM
        with patch("kb_builder.ingest.embedder._HAS_FLAG", False):
            emb = BGEEmbedder.__new__(BGEEmbedder)
            emb._model = None
            texts = ["hello", "world", "test"]
            dense, sparse = emb.embed(texts)
        assert len(dense) == 3
        assert len(dense[0]) == EMBEDDING_DIM
        assert len(sparse) == 3

    def test_tc16_empty_input_returns_empty(self):
        """TC16: Embedding empty list returns ([], [])."""
        from kb_builder.ingest.embedder import BGEEmbedder
        with patch("kb_builder.ingest.embedder._HAS_FLAG", False):
            emb = BGEEmbedder.__new__(BGEEmbedder)
            emb._model = None
            dense, sparse = emb.embed([])
        assert dense == []
        assert sparse == []

    def test_tc17_stub_sparse_is_dict(self):
        """TC17: Sparse embeddings are dicts of {int: float}."""
        from kb_builder.ingest.embedder import BGEEmbedder
        with patch("kb_builder.ingest.embedder._HAS_FLAG", False):
            emb = BGEEmbedder.__new__(BGEEmbedder)
            emb._model = None
            _, sparse = emb.embed(["test query"])
        assert isinstance(sparse[0], dict)
        for k, v in sparse[0].items():
            assert isinstance(k, int)
            assert isinstance(v, float)


# ---------------------------------------------------------------------------
# TC18-TC19: Orchestrator dry-run (no Milvus)
# ---------------------------------------------------------------------------

class TestOrchestratorDryRun:
    def test_tc18_jd_rows_have_required_fields(self):
        """TC18: Orchestrator._embed_and_build_jd_rows returns rows with all required fields."""
        from kb_builder.ingest.orchestrator import KBIngester
        from kb_builder.ingest.splitters import split_jd

        ingester = KBIngester.__new__(KBIngester)

        from kb_builder.ingest.embedder import BGEEmbedder
        with patch("kb_builder.ingest.embedder._HAS_FLAG", False):
            emb = BGEEmbedder.__new__(BGEEmbedder)
            emb._model = None
        ingester._embedder = emb
        ingester._client = None
        ingester._uri = ""
        ingester._jd_path = Path("")
        ingester._interview_path = Path("")
        ingester._user_dir = Path("")

        jd = _make_labeled_jd()
        chunks = split_jd(jd)
        rows = ingester._embed_and_build_jd_rows(chunks)

        required = {"doc_id", "text", "embedding", "sparse", "source_id",
                    "chunk_index", "chunk_type", "company", "position",
                    "location", "level", "job_type", "sub_type", "locale", "channel"}
        for row in rows:
            missing = required - set(row.keys())
            assert not missing, f"Row missing fields: {missing}"

    def test_tc19_interview_rows_have_required_fields(self):
        """TC19: Orchestrator._embed_and_build_interview_rows returns rows with all required fields."""
        from kb_builder.ingest.orchestrator import KBIngester
        from kb_builder.ingest.splitters import split_interview

        ingester = KBIngester.__new__(KBIngester)
        from kb_builder.ingest.embedder import BGEEmbedder
        with patch("kb_builder.ingest.embedder._HAS_FLAG", False):
            emb = BGEEmbedder.__new__(BGEEmbedder)
            emb._model = None
        ingester._embedder = emb
        ingester._client = None
        ingester._uri = ""
        ingester._jd_path = Path("")
        ingester._interview_path = Path("")
        ingester._user_dir = Path("")

        iv = _make_structured_interview()
        chunks = split_interview(iv)
        chunk_outcome_pairs = [(c, iv.outcome) for c in chunks]
        rows = ingester._embed_and_build_interview_rows(chunk_outcome_pairs, {}, {})

        required = {"doc_id", "text", "embedding", "sparse", "source_id",
                    "chunk_index", "role", "stage", "company", "position",
                    "level", "year", "outcome", "prev_turn_text", "next_turn_text"}
        for row in rows:
            missing = required - set(row.keys())
            assert not missing, f"Row missing fields: {missing}"


# ---------------------------------------------------------------------------
# TC20: CLI registration
# ---------------------------------------------------------------------------

class TestCLIRegistration:
    def test_tc20_cli_commands_registered(self):
        """TC20: kb-ingest CLI registers all expected commands."""
        from kb_builder.ingest.cli import app
        command_names = {cmd.name for cmd in app.registered_commands}
        expected = {"ingest-jd", "ingest-interviews", "ingest-users", "rebuild-all", "stats"}
        assert expected.issubset(command_names), (
            f"Missing commands: {expected - command_names}"
        )
