"""Tests for category_classifier.classify()."""
import pytest
from kb_builder.cleaners.category_classifier import classify


@pytest.mark.parametrize(
    "title,hint,expected",
    [
        # --- tech ---
        ("前端开发工程师", None, "tech"),
        ("后端工程师", None, "tech"),
        ("算法工程师", None, "tech"),
        ("机器学习研究员", None, "tech"),
        ("Java开发工程师", None, "tech"),
        ("测试工程师", None, "tech"),
        ("DevOps工程师", None, "tech"),
        ("数据工程师", None, "tech"),
        ("架构师", None, "tech"),
        # --- product ---
        ("产品经理", None, "product"),
        ("产品运营专员", None, "product"),  # "产品运营" matches product before ops
        ("高级产品经理", None, "product"),
        ("product manager", None, "product"),
        # --- design ---
        ("UI设计师", None, "design"),
        ("交互设计师", None, "design"),
        ("视觉设计师", None, "design"),
        ("UX设计", None, "design"),
        # --- ops ---
        ("运营专员", None, "ops"),
        ("内容运营", None, "ops"),
        ("市场专员", None, "ops"),
        ("HR专员", None, "ops"),
        ("销售代表", None, "ops"),
        # --- mgmt ---
        ("技术总监", None, "mgmt"),
        ("研发总监", None, "mgmt"),
        ("产品总监", None, "mgmt"),
        ("CTO", None, "mgmt"),
        ("CEO", None, "mgmt"),
        # --- mgmt strictness: "产品经理" must NOT be mgmt ---
        ("产品经理", None, "product"),
        ("产品经理助理", None, "product"),
        # --- hint fallback ---
        ("未知岗位名", "计算机软件", "tech"),
        ("未知岗位名", "产品", "product"),
        ("未知岗位名", "设计", "design"),
        # --- no match ---
        ("", None, None),
        (None, None, None),
    ],
)
def test_classify(title, hint, expected):
    assert classify(title, hint) == expected
