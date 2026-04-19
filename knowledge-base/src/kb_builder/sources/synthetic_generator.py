"""
LLM-based synthetic interview generator — fallback only.

Activated only when total raw records from GitHub + Kaggle + HF falls below
80% of ingestion_targets.total_raw.  Hard cap: synthetic_max (default 80).

Each generated record gets source="synthetic" and is clearly flagged in
DATASETS.md.  The generator uses the same LLM client as llm_annotator.py.
"""

from __future__ import annotations

import asyncio
import hashlib
import random
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog
import yaml

from kb_builder.schema import RawInterview

log = structlog.get_logger()

_DEFAULT_CONFIG = Path("configs/interview_sources.yaml")

_COMPANIES = [
    "字节跳动", "阿里巴巴", "腾讯", "百度", "美团", "京东",
    "网易", "小米", "华为", "Google", "Meta", "Microsoft",
]
_POSITIONS = ["前端", "后端", "算法", "数据", "测试", "产品", "设计"]


_SYNTHETIC_PROMPT_TEMPLATE = """\
请生成一段真实感强的虚构面试经历，要求：
- 公司：{company}
- 岗位：{position}
- 字数：800~2000 字
- 包含：自我介绍、项目深挖（2~3 问）、技术问题（3~5 题）、候选人反问
- 技术问题使用行业公开常识性内容，禁止编造专有业务细节
- 禁止出现真实人名或联系方式
- 技术问题难度梯度：基础 → 进阶 → 场景题
- 用第一人称叙述，自然口语化

只输出面经正文，不要标题，不要额外解释。
"""


class SyntheticInterviewGenerator:
    def __init__(
        self,
        config_path: Path = _DEFAULT_CONFIG,
        llm_client: Any = None,
        model: str = "doubao-pro-4k",
    ) -> None:
        self.config_path = config_path
        self.llm_client = llm_client
        self.model = model

        raw_config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        targets: dict[str, Any] = raw_config.get("ingestion_targets", {})
        self.synthetic_max: int = targets.get("synthetic_max", 80)
        self.total_raw_target: int = targets.get("total_raw", 500)

    def should_generate(self, existing_count: int) -> bool:
        """Return True if fallback generation should be activated."""
        return existing_count < self.total_raw_target * 0.8

    def how_many(self, existing_count: int) -> int:
        """Calculate how many synthetic records to generate."""
        needed = self.total_raw_target - existing_count
        return min(needed, self.synthetic_max)

    async def generate_one(
        self, company: str, position: str, idx: int, seed: int = 42
    ) -> RawInterview | None:
        """Generate a single synthetic interview record."""
        if self.llm_client is None:
            log.error("synthetic.no_llm_client")
            return None

        prompt = _SYNTHETIC_PROMPT_TEMPLATE.format(company=company, position=position)
        try:
            response = await self.llm_client.chat.completions.create(
                model=self.model,
                temperature=0.7,  # slightly higher for creative generation
                messages=[{"role": "user", "content": prompt}],
            )
            text = response.choices[0].message.content or ""
        except Exception as exc:
            log.error("synthetic.llm_error", error=str(exc))
            return None

        if len(text.strip()) < 100:
            return None

        raw_key = f"synthetic|{company}|{position}|{idx}"
        interview_id = hashlib.sha256(raw_key.encode()).hexdigest()[:12]

        return RawInterview(
            interview_id=interview_id,
            source="synthetic",
            source_url=None,
            source_repo=None,
            source_commit=None,
            crawled_at=datetime.now(UTC),
            title=f"{company} {position} 面经（合成）",
            company_hint=company,
            position_hint=position,
            raw_text=text.strip(),
        )

    async def generate_batch(
        self,
        n: int,
        concurrency: int = 3,
        seed: int = 42,
    ) -> list[RawInterview]:
        """Generate n synthetic interviews with consistent sampling."""
        if n <= 0:
            return []
        if n > self.synthetic_max:
            log.warning(
                "synthetic.cap_exceeded",
                requested=n,
                cap=self.synthetic_max,
            )
            n = self.synthetic_max

        rng = random.Random(seed)
        tasks_args = [
            (rng.choice(_COMPANIES), rng.choice(_POSITIONS), i)
            for i in range(n)
        ]

        sem = asyncio.Semaphore(concurrency)
        results: list[RawInterview] = []

        async def _run(company: str, position: str, idx: int) -> None:
            async with sem:
                record = await self.generate_one(company, position, idx, seed)
                if record:
                    results.append(record)

        await asyncio.gather(*[_run(*args) for args in tasks_args])
        log.info("synthetic.generated", count=len(results), requested=n)
        return results
