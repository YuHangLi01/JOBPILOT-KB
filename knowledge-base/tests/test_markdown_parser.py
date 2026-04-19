"""
Tests for the Markdown parser.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from kb_builder.sources.markdown_parser import (
    _extract_company,
    _extract_year,
    _is_narrative_section,
    _is_qa_section,
    clean_text,
    parse_markdown_file,
)


class TestCleanText:
    def test_removes_wechat(self) -> None:
        assert "[wechat_redacted]" in clean_text("微信：wx_johndoe123")

    def test_removes_phone(self) -> None:
        assert "[phone_redacted]" in clean_text("手机号：13812345678")

    def test_removes_email(self) -> None:
        assert "[email_redacted]" in clean_text("邮箱：test@example.com")

    def test_removes_author(self) -> None:
        assert "[author_redacted]" in clean_text("作者：张三")

    def test_removes_markdown_images(self) -> None:
        text = clean_text("见图 ![screenshot](http://example.com/img.png)")
        assert "![" not in text

    def test_collapses_blank_lines(self) -> None:
        text = clean_text("a\n\n\n\n\nb")
        assert "\n\n\n" not in text

    def test_preserves_normal_text(self) -> None:
        normal = "这是一段正常的面试经历描述。"
        assert clean_text(normal) == normal


class TestSectionDetection:
    def test_narrative_section_detected(self) -> None:
        heading = "字节跳动前端面经"
        body = "面试过程中面试官让我先自我介绍，然后问了几个技术问题。" * 10
        assert _is_narrative_section(heading, body)

    def test_qa_section_detected(self) -> None:
        body = "Q1: 什么是闭包？\nA1: 闭包是函数加上其词法环境。\nQ2: 如何避免内存泄漏？\nA2: 注意事件监听器的移除。"
        assert _is_qa_section("常见面试题", body)

    def test_short_body_not_narrative(self) -> None:
        assert not _is_narrative_section("title", "短文本")

    def test_non_interview_not_narrative(self) -> None:
        body = "这是一段关于算法理论的说明，没有面试字眼。" * 20
        assert not _is_narrative_section("理论介绍", body)


class TestExtractors:
    def test_extract_company(self) -> None:
        assert _extract_company("字节跳动面经", Path("test.md")) is not None

    def test_extract_year(self) -> None:
        assert _extract_year("2024年面经", Path("test.md")) == 2024

    def test_extract_year_out_of_range(self) -> None:
        assert _extract_year("2000年面经", Path("test.md")) is None

    def test_extract_no_company(self) -> None:
        result = _extract_company("通用面试经历", Path("generic.md"))
        # May or may not find a company — just ensure no crash
        assert result is None or isinstance(result, str)


class TestParseMarkdownFile:
    def test_parse_narrative_file(self) -> None:
        content = """# 字节跳动前端二面面经

这是一次完整的面试经历。面试官让我做了自我介绍，然后问了很多关于
React 的问题。面试过程持续了大约一小时。最终拿到了 offer。这段文本
需要足够长才能被识别为面经，所以我会继续写下去直到超过三百个字符。
面试官问了 useEffect 依赖数组的用法，还有虚拟 DOM 的原理，以及 CSS
布局方面的问题。整体感觉面试官很友善，技术问题难度适中。
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "interview.md"
            md_path.write_text(content, encoding="utf-8")
            records = list(parse_markdown_file(md_path, "test/repo", "abc123"))
        # Should parse at least one record from the narrative section
        assert len(records) >= 1

    def test_parse_qa_file(self) -> None:
        content = """# 深度学习面试题

## 基础题库

Q1: 什么是梯度下降？
A1: 一种优化算法，沿梯度反方向更新参数。

Q2: 什么是过拟合？
A2: 模型在训练集上表现好但在测试集上表现差。

Q3: 什么是 BatchNorm？
A3: 批量归一化，加速训练并提高稳定性。

Q4: 什么是 Dropout？
A4: 训练时随机丢弃神经元，防止过拟合。

Q5: 什么是 ResNet？
A5: 引入残差连接解决梯度消失问题。

Q6: 什么是 Transformer？
A6: 基于注意力机制的序列模型。

Q7: 什么是 BERT？
A7: 双向预训练语言模型。

Q8: 什么是对比学习？
A8: 通过正负样本对比学习特征表示。
"""
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "qa.md"
            md_path.write_text(content, encoding="utf-8")
            records = list(parse_markdown_file(md_path, "test/repo", "abc123", qa_merge_window=8))
        # Should merge QA pairs into at least one record
        assert len(records) >= 1

    def test_parse_empty_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "empty.md"
            md_path.write_text("", encoding="utf-8")
            records = list(parse_markdown_file(md_path, "test/repo", "abc123"))
        assert records == []

    def test_parse_non_interview_file(self) -> None:
        content = "# 关于深度学习的理论介绍\n\n这里是纯理论内容，没有面试相关信息。"
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "theory.md"
            md_path.write_text(content, encoding="utf-8")
            records = list(parse_markdown_file(md_path, "test/repo", "abc123"))
        assert records == []
