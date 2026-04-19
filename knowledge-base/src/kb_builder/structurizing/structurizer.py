"""
LLM-based interview structurizer.

Converts RawInterview records into StructuredInterview records using the
LLM client from llm_annotator.py.  Saves checkpoints every 50 records.

Key behaviours:
  - JSON mode + few-shot prompt
  - Pydantic validation with one retry on ValidationError
  - On second failure: records quality_score=0, skips
  - Selects "narrative" vs "qa_merged" prompt variant based on raw.source
  - Checkpoint writes to output path every CHECKPOINT_EVERY records
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import structlog
from pydantic import ValidationError
from tqdm.asyncio import tqdm

from kb_builder.labeling.llm_annotator import _make_client  # reuse existing client factory
from kb_builder.prompts.interview_structurize_prompt import build_structurize_messages
from kb_builder.schema import RawInterview, StructuredInterview, InterviewTurn
from kb_builder.structurizing.company_normalizer import normalize_company

log = structlog.get_logger()
CHECKPOINT_EVERY = 50

_QA_SOURCES = {"kaggle_qa", "hf_qa"}  # always treated as QA-merged


def _is_qa_merged(raw: RawInterview) -> bool:
    """Decide whether to use the qa_merged prompt variant."""
    if raw.source in _QA_SOURCES:
        return True
    # github_md with QA-style raw_text (starts with Q1:)
    if raw.source == "github_md" and raw.raw_text.startswith(("Q1:", "面试题集锦")):
        return True
    return False


def _parse_llm_output(text: str, raw: RawInterview, model: str) -> StructuredInterview | None:
    """Parse and validate LLM JSON output into a StructuredInterview."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # Try to extract JSON from markdown code fence
        import re
        m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if m:
            try:
                data = json.loads(m.group(1))
            except json.JSONDecodeError:
                return None
        else:
            return None

    # Normalize company
    if "company" in data:
        data["company"] = normalize_company(data.get("company", "") or "")

    # Inject required fields from the raw record
    data.setdefault("interview_id", raw.interview_id)
    data.setdefault("source", raw.source)
    data.setdefault("source_url", raw.source_url)
    data.setdefault("crawled_at", raw.crawled_at.isoformat())
    data["structurization_model"] = model

    try:
        return StructuredInterview.model_validate(data)
    except ValidationError:
        return None


class InterviewStructurizer:
    def __init__(
        self,
        llm_client: Any = None,
        model: str | None = None,
        temperature: float = 0.0,
        max_retries: int = 2,
    ) -> None:
        import os
        model = model or os.environ.get("LLM_MODEL", "deepseek-chat")
        self.client = llm_client or _make_client()
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries

    async def structurize_one(self, raw: RawInterview) -> StructuredInterview | None:
        """Structurize a single raw interview; returns None on failure."""
        qa_merged = _is_qa_merged(raw)
        messages = build_structurize_messages(raw.raw_text, is_qa_merged=qa_merged)
        last_error: str = ""

        for attempt in range(self.max_retries):
            if attempt > 0 and last_error:
                # Append error feedback for retry
                messages = messages[:-1]  # remove last user msg
                retry_content = (
                    f"上一次输出解析失败，错误信息：{last_error}\n"
                    "请严格按照 JSON 格式重新输出，不要包含任何解释文字。\n\n"
                    + messages[-1]["content"]
                )
                messages.append({"role": "user", "content": retry_content})

            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    temperature=self.temperature,
                    response_format={"type": "json_object"},
                    messages=messages,
                )
                raw_text = response.choices[0].message.content or ""
            except Exception as exc:
                log.error("structurizer.api_error", id=raw.interview_id, error=str(exc))
                last_error = str(exc)
                continue

            result = _parse_llm_output(raw_text, raw, self.model)
            if result is not None:
                return result

            last_error = f"JSON 解析或 Pydantic 校验失败：{raw_text[:200]}"
            log.warning(
                "structurizer.parse_failed",
                id=raw.interview_id,
                attempt=attempt + 1,
            )

        log.error("structurizer.exhausted_retries", id=raw.interview_id)
        return None

    async def structurize_batch(
        self,
        raws: list[RawInterview],
        concurrency: int = 3,
        output_path: Path | None = None,
    ) -> list[StructuredInterview]:
        """Structurize a batch with semaphore concurrency + checkpointing."""
        sem = asyncio.Semaphore(concurrency)
        results: list[StructuredInterview] = []
        checkpoint_buf: list[StructuredInterview] = []

        async def _run(raw: RawInterview) -> None:
            async with sem:
                record = await self.structurize_one(raw)
                if record:
                    results.append(record)
                    checkpoint_buf.append(record)
                    if output_path and len(checkpoint_buf) >= CHECKPOINT_EVERY:
                        _append_jsonl(checkpoint_buf, output_path)
                        checkpoint_buf.clear()

        tasks = [_run(r) for r in raws]
        for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="Structurizing"):
            await coro

        # Flush remaining
        if output_path and checkpoint_buf:
            _append_jsonl(checkpoint_buf, output_path)

        log.info(
            "structurizer.batch_done",
            total_in=len(raws),
            total_out=len(results),
            pass_rate=round(len(results) / max(len(raws), 1), 3),
        )
        return results


def _append_jsonl(records: list[StructuredInterview], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        for r in records:
            f.write(r.model_dump_json() + "\n")


def load_raw_jsonl(path: Path) -> list[RawInterview]:
    records = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(RawInterview.model_validate_json(line))
    return records


def write_structured_jsonl(records: list[StructuredInterview], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(r.model_dump_json() + "\n")
