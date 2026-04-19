"""
Job title category classifier.

Priority order: tech > product > design > ops > mgmt
(mgmt is last to avoid false positives like "产品经理" → mgmt)

The ``classify()`` function is called during the ingest phase.
Records that cannot be classified (return ``None``) are excluded
from the final 500-record output during the sample phase.
"""

from __future__ import annotations

import re
from typing import Literal

CategoryType = Literal["tech", "product", "design", "ops", "mgmt"] | None

# ---------------------------------------------------------------------------
# Classification rules
# Each entry: (compiled_regex, category)
# Rules are evaluated in priority order; first match wins.
# ---------------------------------------------------------------------------

_RULES: list[tuple[re.Pattern[str], str]] = [
    # ── strong mgmt (evaluated FIRST to avoid e.g. "产品总监" → product) ──
    (re.compile(
        r"(总监|总经理|副总|总裁|高管|董事长|CEO|CTO|COO|CFO|CMO|VP\b|"
        r"事业部(总经理|负责人)|部门(总经理|负责人))",
        re.IGNORECASE,
    ), "mgmt"),

    # ── tech ──────────────────────────────────────────────────────────────
    (re.compile(
        r"(前端|后端|全栈|backend|frontend|fullstack|web|移动端|android|ios|"
        r"算法|机器学习|深度学习|NLP|CV|大模型|LLM|AI|人工智能|"
        r"数据(工程师|开发|分析师|科学家|架构)|"
        r"软件(开发|工程师)|程序员|开发工程师|研发工程师|"
        r"测试(工程师|开发|架构)?|QA|质量工程师|"
        r"运维工程师|SRE|DevOps|云原生|容器|kubernetes|k8s|"
        r"安全工程师|渗透|网络工程师|嵌入式|固件|FPGA|"
        r"java|python|golang|go开发|c\+\+|rust|scala|"
        r"架构师|系统工程师|技术研发|技术专家|技术岗)",
        re.IGNORECASE,
    ), "tech"),

    # ── product ───────────────────────────────────────────────────────────
    (re.compile(
        r"(产品(经理|专员|助理|运营|策划|负责人|总监)?(?<!总监)|"
        r"product\s*(manager|owner|lead)|PM(?!\s*总监)|"
        r"需求(分析师|工程师)|业务分析|"
        r"用户研究|用研|增长产品|商业产品|"
        r"toB产品|toC产品|b端产品|c端产品)",
        re.IGNORECASE,
    ), "product"),

    # ── design ────────────────────────────────────────────────────────────
    (re.compile(
        r"(UI(设计师|设计)?|UX(设计师|设计)?|交互设计|视觉设计|"
        r"平面设计|品牌设计|动效设计|插画师|原画师|游戏美术|"
        r"设计师|UI/UE|UI/UX|用户体验设计|工业设计|产品设计师)",
        re.IGNORECASE,
    ), "design"),

    # ── ops ───────────────────────────────────────────────────────────────
    (re.compile(
        r"(运营(专员|经理|助理|总监|岗)?(?<!总监)|"
        r"内容运营|社区运营|用户运营|活动运营|电商运营|渠道运营|"
        r"新媒体运营|市场运营|商务运营|数据运营|"
        r"市场(专员|经理|助理)?(?<!总监)|营销(专员|经理)?(?<!总监)|"
        r"销售(代表|专员|经理)?(?<!总监)|客服|售前|售后|"
        r"人力资源|招聘(专员|顾问)?|HR(?!\s*(总监|VP))|"
        r"行政(专员|助理|经理)?(?<!总监)|财务(专员|会计|分析师)?(?<!总监)|"
        r"供应链|采购(专员|经理)?(?<!总监)|物流|仓储)",
        re.IGNORECASE,
    ), "ops"),

    # ── mgmt (broad, last) ────────────────────────────────────────────────
    # Catches "主管", "负责人", "团队leader" etc. not caught by strong_mgmt.
    (re.compile(
        r"(主管|负责人|部门经理|团队(负责人|leader))",
        re.IGNORECASE,
    ), "mgmt"),
]

# Hint-based mapping for category_hint column (coarse-grained, lower priority)
_HINT_MAP: dict[str, str] = {
    # tech
    "计算机软件": "tech", "互联网/电子商务": "tech", "IT": "tech",
    "软件开发": "tech", "硬件开发": "tech", "测试": "tech",
    "运维/技术支持": "tech", "数据/人工智能": "tech",
    "技术": "tech", "研发": "tech",
    # product
    "产品": "product", "产品策划": "product", "产品管理": "product",
    # design
    "设计": "design", "UI设计": "design", "视觉设计": "design",
    "美术/设计": "design",
    # ops
    "运营": "ops", "内容运营": "ops", "市场营销": "ops",
    "市场/公关/媒介": "ops", "销售": "ops", "客服": "ops",
    "人力资源": "ops", "行政/后勤": "ops", "财务/审计/税务": "ops",
    "供应链": "ops", "物流/仓储": "ops",
    # mgmt
    "管理": "mgmt", "高管": "mgmt",
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def classify(
    job_title: str | None,
    category_hint: str | None = None,
) -> CategoryType:
    """
    Classify a job posting into one of five categories.

    1. Apply regex rules to ``job_title`` in priority order.
    2. If no match, fall back to ``category_hint`` keyword lookup.
    3. Return ``None`` if no rule matches.

    Args:
        job_title: Normalised job title string.
        category_hint: Optional coarse category label from the source dataset.

    Returns:
        One of ``"tech"``, ``"product"``, ``"design"``, ``"ops"``, ``"mgmt"``,
        or ``None`` if no classification could be made.
    """
    if job_title:
        title = job_title.strip()
        for pattern, cat in _RULES:
            if pattern.search(title):
                return cat  # type: ignore[return-value]

    if category_hint:
        hint = category_hint.strip()
        # Direct lookup
        if hint in _HINT_MAP:
            return _HINT_MAP[hint]  # type: ignore[return-value]
        # Partial match on keys
        for key, cat in _HINT_MAP.items():
            if key in hint or hint in key:
                return cat  # type: ignore[return-value]

    return None
