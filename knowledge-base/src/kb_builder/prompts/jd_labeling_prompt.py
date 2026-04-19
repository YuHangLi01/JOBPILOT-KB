"""
JD labeling prompt templates.

Provides:
  LABELING_SYSTEM_PROMPT  — system message with classification rules
  LABELING_FEW_SHOT_EXAMPLES — 4 canonical examples (tech/product/design/campus+en)
  build_labeling_messages(jd_text) — assemble the full messages list for the API call
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

LABELING_SYSTEM_PROMPT = """\
你是一个职位信息分类专家。你的任务是根据 JD 文本，输出严格的 JSON 标签。

分类维度：
- job_type：
    tech     = 研发/技术/算法/数据/测试/运维/安全/嵌入式
    product  = 产品经理/产品运营/产品策划
    design   = UI/UX/视觉/交互/平面设计/原画
    ops      = 运营/市场/BD/销售/客服/HR/行政/财务/供应链
    mgmt     = 管理/总监/主管/CEO/CTO/VP（团队负责人）
- sub_type：job_type 的细分（tech 下可为 frontend/backend/fullstack/algorithm/data/mobile/test/devops/security/embedded；product 下为 pm/growth/data_product；design 下为 ui/ux/visual/interaction；ops 下为 content/growth/bd/marketing/hr/finance；mgmt 下为 tech_lead/product_lead/executive）
- level：
    junior = 0-2 年经验 或 校招/实习/应届
    middle = 2-5 年经验
    senior = 5-10 年经验 或 高级/资深职级关键词
    lead   = 10 年+ 或 明确带团队/架构级/专家级
- locale：zh（中文为主）| en（英文为主）
- channel：social（社招/社会招聘）| campus（校招/应届生/实习）

决策原则：
1. level 综合"年限要求 + 职级关键词"判断。"高级/资深" 无年限 → senior。
2. channel 看是否强调"应届/在校/毕业生/实习生/校招"，否则默认 social。
3. 输出必须严格匹配给定的枚举值，不得输出其他值。
4. 信息不足时用最保守值：level 不明 → middle；channel 不明 → social。
5. reasoning 字段用一句话说明主要判断依据，供人工复核参考。

输出格式（仅输出 JSON，不要任何其他文字）：
{
  "job_type": "...",
  "sub_type": "...",
  "level": "...",
  "locale": "zh",
  "channel": "social",
  "reasoning": "一句话说明主要依据"
}
"""

# ---------------------------------------------------------------------------
# Few-shot examples — 4 canonical cases
# ---------------------------------------------------------------------------

LABELING_FEW_SHOT_EXAMPLES: list[dict] = [
    # 1. tech / senior / zh / social — frontend at ByteDance
    {
        "jd": (
            "岗位：高级前端开发工程师\n"
            "公司：字节跳动\n"
            "职责：负责飞书文档的前端架构设计，推动技术演进，解决复杂技术难题，"
            "参与跨端渲染框架研发。\n"
            "要求：5 年以上前端开发经验，精通 React/TypeScript，"
            "熟悉性能优化，有大型项目架构经验者优先。"
        ),
        "output": {
            "job_type": "tech",
            "sub_type": "frontend",
            "level": "senior",
            "locale": "zh",
            "channel": "social",
            "reasoning": "前端岗+5年以上经验=senior；纯中文JD；无校招关键词=social",
        },
    },
    # 2. product / middle / zh / social — PM at Meituan
    {
        "jd": (
            "岗位：产品经理\n"
            "公司：美团\n"
            "职责：负责外卖配送端产品规划，输出PRD，与研发和运营密切协作，"
            "持续优化骑手履约体验。\n"
            "要求：3 年以上互联网产品经验，有 O2O 或物流产品背景者优先，"
            "本科及以上学历，逻辑能力强，善于用数据驱动决策。"
        ),
        "output": {
            "job_type": "product",
            "sub_type": "pm",
            "level": "middle",
            "locale": "zh",
            "channel": "social",
            "reasoning": "产品经理岗+3年以上经验=middle；中文JD；社招",
        },
    },
    # 3. design / junior / zh / campus — UX intern
    {
        "jd": (
            "岗位：UX 设计实习生\n"
            "公司：腾讯互娱\n"
            "职责：协助参与游戏界面交互方案设计，输出线框图和原型，"
            "收集并整理用户测试反馈。\n"
            "要求：在读本科/研究生，设计、HCI 相关专业，"
            "熟练使用 Figma，有作品集，实习时长至少 3 个月。"
        ),
        "output": {
            "job_type": "design",
            "sub_type": "ux",
            "level": "junior",
            "locale": "zh",
            "channel": "campus",
            "reasoning": "UX设计岗+在校实习生=junior+campus；中文JD",
        },
    },
    # 4. ops / middle / en / social — English-language BD role
    {
        "jd": (
            "Position: Business Development Manager\n"
            "Company: Shopee (Singapore)\n"
            "Responsibilities: Drive merchant acquisition and partnership deals "
            "in SEA markets, manage key account relationships, and collaborate "
            "cross-functionally with product and operations teams.\n"
            "Requirements: 3-5 years BD or sales experience in e-commerce or "
            "fintech, strong negotiation skills, fluent English and Mandarin."
        ),
        "output": {
            "job_type": "ops",
            "sub_type": "bd",
            "level": "middle",
            "locale": "en",
            "channel": "social",
            "reasoning": "BD销售岗+3-5年经验=middle；英文JD=en；社招",
        },
    },
]

# ---------------------------------------------------------------------------
# Message builder
# ---------------------------------------------------------------------------


def build_labeling_messages(jd_text: str) -> list[dict]:
    """
    Assemble the full messages list for an OpenAI-compatible chat API call.

    Structure:
      [system]
      [user few-shot 1][assistant few-shot 1]
      [user few-shot 2][assistant few-shot 2]
      [user few-shot 3][assistant few-shot 3]
      [user few-shot 4][assistant few-shot 4]
      [user live JD]

    Args:
        jd_text: The cleaned JD text to label.

    Returns:
        List of message dicts suitable for `client.chat.completions.create(messages=...)`.
    """
    import json  # noqa: PLC0415

    messages: list[dict] = [
        {"role": "system", "content": LABELING_SYSTEM_PROMPT},
    ]

    for example in LABELING_FEW_SHOT_EXAMPLES:
        messages.append({"role": "user", "content": example["jd"]})
        messages.append({
            "role": "assistant",
            "content": json.dumps(example["output"], ensure_ascii=False),
        })

    messages.append({"role": "user", "content": jd_text})
    return messages
