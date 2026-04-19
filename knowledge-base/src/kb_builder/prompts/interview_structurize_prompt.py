"""
LLM prompt for structurizing raw interview text into StructuredInterview JSON.

The system prompt describes stage definitions, extraction rules, company
normalization, and output format.  Four few-shot examples cover:
  1. Clear narrative with offer result
  2. Sparse narrative with medium quality, rejected outcome
  3. English Big-Tech interview with scenario / coding round
  4. QA-merged format (kaggle_qa / github_md QA bank)
"""

from __future__ import annotations

import json

STRUCTURIZE_SYSTEM_PROMPT = """你是一位面试经历结构化专家。你的任务是把一段散文式的面经文本（或合并的 QA 列表），\
转成严格格式的多轮对话 JSON。

## 阶段定义（必须严格使用这些枚举值）
- intro: 自我介绍环节（面试官询问或候选人陈述个人背景）
- project_deep_dive: 面试官针对候选人简历中的项目进行深入追问
- tech_qa: 面试官抛出独立的技术问题（算法、框架原理、系统设计等）
- scenario: 场景题、情境题、算法手撕题（写代码）
- reverse: 候选人反问环节（候选人向面试官提问）
- closing: 面试官告知后续流程或结束话术

## 抽取规则（非常重要）
1. 如果面经只是流水账式描述而没有明显对话痕迹，你必须**合理推断**对话——根据候选人的叙述语气，\
推断面试官可能的提问并还原
2. 如果输入是 "Q1/A1/Q2/A2..." 的合并 QA 列表（来自题库聚合），把每对 Q/A 还原成一对 \
interviewer/candidate turn，全部标为 tech_qa 阶段；**同时在开头补一轮 intro**（模拟"请先简单自我介绍"\
，候选人回答"背景相关"），保证 stage_labels 覆盖 intro；把最涉及系统/项目理解的一轮标为 \
project_deep_dive
3. 每一轮 turn 必须有 role（interviewer / candidate）和 content
4. content 不要添加候选人原文里不存在的事实——允许补全语气词，但不允许编造技术细节
5. 如果原文中某段内容不清楚是谁说的，按常识归属（问题归 interviewer，答题归 candidate）
6. 至少产出 4 个 turn；如果原文太简短无法产出 4 个 turn，返回 quality_score=0 并说明原因
7. stage_labels 必须覆盖 intro、project_deep_dive、tech_qa 三项至少；如果输入明显是纯 QA 题库\
（没有项目深挖），将 tech_qa 的多轮中选最涉及系统/项目理解的一轮标为 project_deep_dive

## 公司名归一化
把常见公司名归一到标准形式：
- 字节 / 字节跳动 / ByteDance / 抖音 / 飞书 / 剪映 → "字节跳动"
- 阿里 / 阿里巴巴 / 淘宝 / 支付宝 / 钉钉 / 蚂蚁 → "阿里巴巴"
- 腾讯 / 企鹅 / WeChat / 微信 / QQ → "腾讯"
- 百度 / Baidu → "百度"
- 美团 / 美团点评 → "美团"
- 京东 / JD.com → "京东"
- 网易 / Netease → "网易"
- 小米 / Xiaomi / MI → "小米"
- 华为 / Huawei → "华为"
- Google / Alphabet / 谷歌 → "Google"
- Meta / Facebook / FB → "Meta"
- Microsoft / 微软 / MSFT → "Microsoft"
- 其他公司：保留原文，去除"公司 / 集团 / 有限公司"后缀
- 若原文完全没有公司线索（QA 题库型），输出 "unknown"

## 输出格式（仅输出 JSON，不要任何其他文字）
```json
{
  "company": "字节跳动",
  "position": "前端开发工程师",
  "level": "高级",
  "year": 2024,
  "turns": [
    {"turn_id": 1, "role": "interviewer", "content": "...", "stage": "intro"},
    {"turn_id": 2, "role": "candidate", "content": "...", "stage": "intro"},
    {"turn_id": 3, "role": "interviewer", "content": "...", "stage": "project_deep_dive"}
  ],
  "stage_labels": ["intro", "project_deep_dive", "tech_qa"],
  "outcome": "offer",
  "quality_score": 0.85,
  "quality_reasons": ["阶段清晰", "项目深挖有 3 轮"]
}
```
"""

# ---------------------------------------------------------------------------
# Few-shot examples
# ---------------------------------------------------------------------------

STRUCTURIZE_FEW_SHOT_EXAMPLES: list[dict] = [
    # ------------------------------------------------------------------
    # Example 1: Clear narrative, offer result
    # ------------------------------------------------------------------
    {
        "raw_text": (
            "字节前端二面。面试官先让我自我介绍，我说了 3 分钟学校和项目经历。"
            "然后他问我最拿手的项目，我说是 JobPilot——一个基于飞书的求职助手。"
            "他追问用了什么技术栈，我说 React + TS + Express。"
            "他又问为什么选 Express 不选 Nest，我说项目轻量。"
            "接着问 React Hooks 的 useEffect 依赖数组漏写会怎样，我说会 stale closure。"
            "最后问我有没有问题，我问了团队 OKR，面试官说走审批后 HR 会告诉我，一周后拿到 offer。"
        ),
        "output": {
            "company": "字节跳动",
            "position": "前端开发工程师",
            "level": None,
            "year": None,
            "turns": [
                {
                    "turn_id": 1,
                    "role": "interviewer",
                    "content": "先做个自我介绍吧",
                    "stage": "intro",
                },
                {
                    "turn_id": 2,
                    "role": "candidate",
                    "content": "好的，我在校期间主要方向是前端开发，最近的项目是基于飞书的求职助手 JobPilot",
                    "stage": "intro",
                },
                {
                    "turn_id": 3,
                    "role": "interviewer",
                    "content": "介绍一下你最拿手的项目",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 4,
                    "role": "candidate",
                    "content": "JobPilot 是一个基于飞书的求职助手，集成了 JD 分析和简历匹配功能",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 5,
                    "role": "interviewer",
                    "content": "技术栈用了什么？",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 6,
                    "role": "candidate",
                    "content": "React + TypeScript + Express",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 7,
                    "role": "interviewer",
                    "content": "为什么选 Express 不选 NestJS？",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 8,
                    "role": "candidate",
                    "content": "项目比较轻量，Express 的灵活性更适合快速迭代",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 9,
                    "role": "interviewer",
                    "content": "React Hooks 里 useEffect 的依赖数组如果漏写会发生什么？",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 10,
                    "role": "candidate",
                    "content": "会产生 stale closure，effect 内部拿到的是旧的 state 或 props 引用，导致逻辑错误",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 11,
                    "role": "interviewer",
                    "content": "你有什么想问我的吗？",
                    "stage": "reverse",
                },
                {
                    "turn_id": 12,
                    "role": "candidate",
                    "content": "想了解一下团队本季度的 OKR 方向",
                    "stage": "reverse",
                },
                {
                    "turn_id": 13,
                    "role": "interviewer",
                    "content": "好的，走审批后 HR 会联系你",
                    "stage": "closing",
                },
            ],
            "stage_labels": ["intro", "project_deep_dive", "tech_qa", "reverse", "closing"],
            "outcome": "offer",
            "quality_score": 0.90,
            "quality_reasons": ["阶段覆盖 5 种", "项目深挖 3 轮", "有明确 offer 结果"],
        },
    },
    # ------------------------------------------------------------------
    # Example 2: Sparse narrative, medium quality, rejected
    # ------------------------------------------------------------------
    {
        "raw_text": (
            "面试阿里的时候，面试官一上来就让我介绍项目，我说了一下分布式缓存系统，"
            "然后他问我 Redis 和 Memcached 的区别，我回答了持久化、数据结构、集群方案的差异。"
            "他又问了一道系统设计题：设计一个秒杀系统，我说了限流、队列削峰、库存预减几个点。"
            "感觉他对系统设计回答不太满意，后来收到了拒信。"
        ),
        "output": {
            "company": "阿里巴巴",
            "position": "后端开发工程师",
            "level": None,
            "year": None,
            "turns": [
                {
                    "turn_id": 1,
                    "role": "interviewer",
                    "content": "先简单介绍一下你做过的项目",
                    "stage": "intro",
                },
                {
                    "turn_id": 2,
                    "role": "candidate",
                    "content": "我做过一个分布式缓存系统，负责缓存层架构设计和性能调优",
                    "stage": "intro",
                },
                {
                    "turn_id": 3,
                    "role": "interviewer",
                    "content": "说说你这个分布式缓存系统的核心设计思路",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 4,
                    "role": "candidate",
                    "content": "主要围绕一致性哈希分片、热点 key 处理和故障转移三个方向展开",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 5,
                    "role": "interviewer",
                    "content": "Redis 和 Memcached 有什么区别？",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 6,
                    "role": "candidate",
                    "content": "Redis 支持持久化、丰富数据结构和集群模式；Memcached 更简单，仅支持 KV，内存使用效率更高",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 7,
                    "role": "interviewer",
                    "content": "设计一个秒杀系统，你会怎么做？",
                    "stage": "scenario",
                },
                {
                    "turn_id": 8,
                    "role": "candidate",
                    "content": "从前端限流开始，接入层做令牌桶，MQ 削峰，库存预减放在 Redis，最后异步落库",
                    "stage": "scenario",
                },
            ],
            "stage_labels": ["intro", "project_deep_dive", "tech_qa", "scenario"],
            "outcome": "rejected",
            "quality_score": 0.65,
            "quality_reasons": ["信息偏少，推断成分较多", "缺少反问环节", "系统设计回答较简略"],
        },
    },
    # ------------------------------------------------------------------
    # Example 3: English Big-Tech interview with coding round
    # ------------------------------------------------------------------
    {
        "raw_text": (
            "Google SWE L4 phone screen + onsite. "
            "Phone screen: asked me to introduce myself, then dove into my experience "
            "building a real-time recommendation engine at my previous company. "
            "Interviewer asked about the data pipeline: Kafka → Spark Streaming → feature store. "
            "Then a LeetCode-style question: find all anagram substrings in a string. "
            "I used a sliding window + character frequency map and got it in O(n). "
            "Onsite had system design round where I designed a URL shortener: "
            "hash function, database sharding, cache layer with LRU. "
            "Offer received two weeks later."
        ),
        "output": {
            "company": "Google",
            "position": "Software Engineer",
            "level": "L4",
            "year": None,
            "turns": [
                {
                    "turn_id": 1,
                    "role": "interviewer",
                    "content": "Let's start with a brief introduction about yourself",
                    "stage": "intro",
                },
                {
                    "turn_id": 2,
                    "role": "candidate",
                    "content": "I'm a backend engineer with 3 years of experience, most recently building a real-time recommendation engine",
                    "stage": "intro",
                },
                {
                    "turn_id": 3,
                    "role": "interviewer",
                    "content": "Tell me about the data pipeline in your recommendation engine",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 4,
                    "role": "candidate",
                    "content": "We used Kafka for event ingestion, Spark Streaming for real-time feature computation, and a feature store for serving",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 5,
                    "role": "interviewer",
                    "content": "Find all anagram substrings of a pattern in a given string",
                    "stage": "scenario",
                },
                {
                    "turn_id": 6,
                    "role": "candidate",
                    "content": "I'll use a sliding window of pattern length and compare character frequency maps. Time complexity O(n), space O(1) for fixed alphabet",
                    "stage": "scenario",
                },
                {
                    "turn_id": 7,
                    "role": "interviewer",
                    "content": "Now design a URL shortening service that handles 100M URLs",
                    "stage": "scenario",
                },
                {
                    "turn_id": 8,
                    "role": "candidate",
                    "content": "I'd use a hash function (murmur3) for ID generation, shard the DB by hash prefix, and add a Redis LRU cache for hot URLs",
                    "stage": "scenario",
                },
                {
                    "turn_id": 9,
                    "role": "interviewer",
                    "content": "How would you handle hash collisions?",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 10,
                    "role": "candidate",
                    "content": "Append an incrementing suffix and retry, or use a distributed counter service to ensure uniqueness",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 11,
                    "role": "interviewer",
                    "content": "Do you have any questions for me?",
                    "stage": "reverse",
                },
                {
                    "turn_id": 12,
                    "role": "candidate",
                    "content": "What does the typical onboarding look like for L4 engineers on your team?",
                    "stage": "reverse",
                },
            ],
            "stage_labels": ["intro", "project_deep_dive", "tech_qa", "scenario", "reverse"],
            "outcome": "offer",
            "quality_score": 0.92,
            "quality_reasons": ["完整英文面经", "涵盖编程题+系统设计", "有明确 level 和结果"],
        },
    },
    # ------------------------------------------------------------------
    # Example 4: QA-merged format (kaggle_qa / github_md QA bank)
    # This is new in P2.1-R; teaches the LLM how to handle merged QA lists.
    # ------------------------------------------------------------------
    {
        "raw_text": (
            "面试题集锦（来自 315386775/DeepLearing-Interview-Awesome-2024，深度学习专题）\n\n"
            "Q1: 什么是梯度消失问题？如何缓解？\n"
            "A1: 梯度消失指反向传播时梯度指数级衰减，导致浅层参数几乎不更新。"
            "缓解方法：使用 ReLU 激活、残差连接（ResNet）、BatchNorm、梯度裁剪。\n\n"
            "Q2: BatchNorm 和 LayerNorm 的区别是什么？\n"
            "A2: BN 在 batch 维度归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN。\n\n"
            "Q3: Transformer 中 Multi-Head Attention 的作用？\n"
            "A3: 让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性。\n\n"
            "Q4: 介绍一下你用 Transformer 做过的项目\n"
            "A4: 我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，F1 达到 0.91。\n\n"
            "Q5: 过拟合的原因和解决方法？\n"
            "A5: 原因：模型容量过大、训练数据不足。方法：Dropout、L2正则、数据增强、早停。\n\n"
        ),
        "output": {
            "company": "unknown",
            "position": "算法工程师",
            "level": None,
            "year": None,
            "turns": [
                {
                    "turn_id": 1,
                    "role": "interviewer",
                    "content": "请先简单介绍一下你自己和你的技术背景",
                    "stage": "intro",
                },
                {
                    "turn_id": 2,
                    "role": "candidate",
                    "content": "我主要从事深度学习方向，有 NLP 和 CV 相关项目经验，熟悉 PyTorch 和 Transformer 架构",
                    "stage": "intro",
                },
                {
                    "turn_id": 3,
                    "role": "interviewer",
                    "content": "介绍一下你用 Transformer 做过的项目",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 4,
                    "role": "candidate",
                    "content": "我用 BERT 做过文本分类任务，在医疗 NER 数据集上微调，最终 F1 达到 0.91",
                    "stage": "project_deep_dive",
                },
                {
                    "turn_id": 5,
                    "role": "interviewer",
                    "content": "什么是梯度消失问题？如何缓解？",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 6,
                    "role": "candidate",
                    "content": "梯度消失是反向传播时梯度指数级衰减，导致浅层参数几乎不更新。可以用 ReLU、残差连接、BatchNorm、梯度裁剪来缓解",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 7,
                    "role": "interviewer",
                    "content": "BatchNorm 和 LayerNorm 有什么区别？",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 8,
                    "role": "candidate",
                    "content": "BN 在 batch 维度做归一化，适合 CNN；LN 在特征维度归一化，适合 Transformer 和 RNN",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 9,
                    "role": "interviewer",
                    "content": "Transformer 中 Multi-Head Attention 的作用是什么？",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 10,
                    "role": "candidate",
                    "content": "让模型从不同子空间捕获不同维度的依赖关系，提升表征多样性",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 11,
                    "role": "interviewer",
                    "content": "过拟合的原因是什么，如何解决？",
                    "stage": "tech_qa",
                },
                {
                    "turn_id": 12,
                    "role": "candidate",
                    "content": "原因是模型容量过大或训练数据不足。方法：Dropout、L2 正则、数据增强、早停",
                    "stage": "tech_qa",
                },
            ],
            "stage_labels": ["intro", "project_deep_dive", "tech_qa"],
            "outcome": "unknown",
            "quality_score": 0.72,
            "quality_reasons": [
                "QA 题库型，已补充 intro 和 project_deep_dive 轮次",
                "公司信息缺失（题库来源）",
                "技术内容完整，阶段覆盖合规",
            ],
        },
    },
]


def build_structurize_messages(
    raw_text: str,
    is_qa_merged: bool = False,
) -> list[dict[str, str]]:
    """
    Assemble OpenAI-style messages list for the structurization call.

    Args:
        raw_text: The raw interview text to structurize.
        is_qa_merged: If True, adds an explicit instruction that the input
            is a merged QA list and rule 2 should apply.
    """
    messages: list[dict[str, str]] = [{"role": "system", "content": STRUCTURIZE_SYSTEM_PROMPT}]

    # Inject all four few-shot examples
    for ex in STRUCTURIZE_FEW_SHOT_EXAMPLES:
        messages.append({"role": "user", "content": ex["raw_text"]})
        messages.append({"role": "assistant", "content": json.dumps(ex["output"], ensure_ascii=False)})

    # Actual input
    user_content = raw_text
    if is_qa_merged:
        user_content = (
            "[输入类型：合并 QA 列表] 请按规则 2 处理：把每对 Q/A 还原成 interviewer/candidate turn，"
            "在开头补一轮 intro，选最涉及系统/项目理解的一轮标为 project_deep_dive。\n\n"
            + raw_text
        )
    messages.append({"role": "user", "content": user_content})
    return messages
