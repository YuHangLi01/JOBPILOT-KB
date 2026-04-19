"""
Tests for the company name normalizer.
"""

import pytest

from kb_builder.structurizing.company_normalizer import normalize_company


@pytest.mark.parametrize(
    "raw,expected",
    [
        # Exact canonical names
        ("字节跳动", "字节跳动"),
        ("阿里巴巴", "阿里巴巴"),
        ("腾讯", "腾讯"),
        # Common aliases
        ("字节", "字节跳动"),
        ("ByteDance", "字节跳动"),
        ("TikTok", "字节跳动"),
        ("抖音", "字节跳动"),
        ("飞书", "字节跳动"),
        ("阿里", "阿里巴巴"),
        ("alibaba", "阿里巴巴"),
        ("蚂蚁金服", "阿里巴巴"),
        ("tencent", "腾讯"),
        ("WeChat", "腾讯"),
        ("Baidu", "百度"),
        ("美团点评", "美团"),
        ("meituan", "美团"),
        ("google", "Google"),
        ("谷歌", "Google"),
        ("facebook", "Meta"),
        ("Meta", "Meta"),
        ("微软", "Microsoft"),
        ("MSFT", "Microsoft"),
        ("小米", "小米"),
        ("xiaomi", "小米"),
        ("华为", "华为"),
        ("Huawei", "华为"),
        # Suffix stripping
        ("字节跳动有限公司", "字节跳动"),
        ("阿里巴巴集团", "阿里巴巴"),
        ("腾讯科技", "腾讯"),
        # Unknown company
        ("SomeUnknownCorp", "SomeUnknownCorp"),
        # Empty / unknown
        ("unknown", "unknown"),
        ("", ""),
    ],
)
def test_normalize_company(raw: str, expected: str) -> None:
    assert normalize_company(raw) == expected


def test_normalize_case_insensitive() -> None:
    assert normalize_company("BYTEDANCE") == "字节跳动"
    assert normalize_company("GOOGLE") == "Google"


def test_normalize_substring_match() -> None:
    assert normalize_company("字节跳动 AI 实验室") == "字节跳动"
    assert normalize_company("阿里巴巴旗下淘宝") == "阿里巴巴"
