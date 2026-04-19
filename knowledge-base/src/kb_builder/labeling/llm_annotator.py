"""
LLM-based JD annotator.

Uses any OpenAI-compatible endpoint (Doubao, Azure, local Ollama, etc.).
Configuration via environment variables:
  LLM_BASE_URL   — e.g. "https://ark.cn-beijing.volces.com/api/v3"
  LLM_API_KEY    — API key

Usage:
    import asyncio, os
    from openai import AsyncOpenAI
    from kb_builder.labeling.llm_annotator import LLMAnnotator

    client = AsyncOpenAI(
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
    )
    annotator = LLMAnnotator(client, model="doubao-pro-4k")
    results = asyncio.run(annotator.annotate_batch(clean_jds))
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any

import structlog
from tqdm.asyncio import tqdm as atqdm

from kb_builder.labeling.confidence_estimator import estimate_confidence
from kb_builder.labeling.schema import DEFAULT_LABELS, LabeledJD, Labels
from kb_builder.labeling.skill_deriver import derive_skills_from_labels
from kb_builder.prompts.jd_labeling_prompt import build_labeling_messages
from kb_builder.schema import CleanJD

log = structlog.get_logger(__name__)

_SAFE_DEFAULTS_RAW: dict[str, Any] = {
    "job_type": "ops",
    "sub_type": "other",
    "level": "middle",
    "locale": "zh",
    "channel": "social",
    "reasoning": "",
}


def _make_client():
    """Build an AsyncOpenAI client from environment variables."""
    try:
        from openai import AsyncOpenAI  # noqa: PLC0415
    except ImportError as e:
        raise ImportError(
            "openai package not installed. Run: uv sync --extra label"
        ) from e

    # Support both LLM_BASE_URL (preferred) and LLM_API_BASE_URL (legacy .env key)
    base_url = os.environ.get("LLM_BASE_URL") or os.environ.get("LLM_API_BASE_URL")
    api_key = os.environ.get("LLM_API_KEY", "placeholder")
    return AsyncOpenAI(base_url=base_url, api_key=api_key)


class LLMAnnotator:
    """
    Async LLM annotator with retry, concurrency control, and tqdm progress.
    """

    def __init__(
        self,
        client=None,
        model: str = "doubao-pro-4k",
        temperature: float = 0.0,
        max_retries: int = 2,
    ):
        self._client = client or _make_client()
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries

    # ------------------------------------------------------------------
    # Single-record annotation
    # ------------------------------------------------------------------

    async def annotate_one(self, jd: CleanJD) -> LabeledJD:
        """
        Annotate a single CleanJD record.

        On LLM failure (after retries) returns a record with safe-default
        labels, confidence=0.0, and annotator="llm_only".
        """
        messages = build_labeling_messages(jd.jd_text)
        raw_output: dict[str, Any] = {}
        parsed: dict[str, Any] = {}

        for attempt in range(self.max_retries + 1):
            try:
                response = await self._client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=self.temperature,
                    response_format={"type": "json_object"},
                )
                content = response.choices[0].message.content or ""
                raw_output = json.loads(content)
                parsed = raw_output
                break  # success
            except (json.JSONDecodeError, Exception) as exc:
                log.warning(
                    "annotate_one.retry",
                    jd_id=jd.jd_id,
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt == self.max_retries:
                    log.error(
                        "annotate_one.failed",
                        jd_id=jd.jd_id,
                        error=str(exc),
                    )
                    parsed = _SAFE_DEFAULTS_RAW.copy()
                    confidence = 0.0
                    labels_obj = DEFAULT_LABELS
                    expected, forbidden = derive_skills_from_labels(labels_obj)
                    return LabeledJD(
                        jd_id=jd.jd_id,
                        jd_text=jd.jd_text,
                        labels=labels_obj,
                        expected_skills=expected,
                        forbidden_skills=forbidden,
                        annotator="llm_only",
                        confidence=confidence,
                        llm_raw_output=raw_output,
                        review_notes="LLM annotation failed after retries",
                    )
                await asyncio.sleep(1.0 * (attempt + 1))

        # Parse and validate labels
        try:
            labels_obj = Labels(
                job_type=parsed.get("job_type", "ops"),
                sub_type=parsed.get("sub_type", "other"),
                level=parsed.get("level", "middle"),
                locale=parsed.get("locale", "zh"),
                channel=parsed.get("channel", "social"),
            )
        except Exception as exc:
            log.warning("annotate_one.label_parse_error", jd_id=jd.jd_id, error=str(exc))
            labels_obj = DEFAULT_LABELS

        reasoning = parsed.get("reasoning", "")
        confidence = estimate_confidence(
            labels_obj.model_dump(),
            reasoning,
            jd.jd_text,
        )
        expected, forbidden = derive_skills_from_labels(labels_obj)

        return LabeledJD(
            jd_id=jd.jd_id,
            jd_text=jd.jd_text,
            labels=labels_obj,
            expected_skills=expected,
            forbidden_skills=forbidden,
            annotator="llm_only",
            confidence=confidence,
            llm_raw_output=raw_output,
        )

    # ------------------------------------------------------------------
    # Batch annotation
    # ------------------------------------------------------------------

    async def annotate_batch(
        self,
        jds: list[CleanJD],
        concurrency: int = 5,
    ) -> list[LabeledJD]:
        """
        Annotate a list of CleanJD records with bounded concurrency.

        Args:
            jds: List of CleanJD records to annotate.
            concurrency: Max simultaneous in-flight LLM requests.

        Returns:
            List of LabeledJD records in the same order as input.
        """
        sem = asyncio.Semaphore(concurrency)

        async def _bounded(jd: CleanJD) -> LabeledJD:
            async with sem:
                return await self.annotate_one(jd)

        tasks = [_bounded(jd) for jd in jds]
        results = await atqdm.gather(*tasks, desc="Annotating", unit="jd")
        return list(results)

    # ------------------------------------------------------------------
    # JSONL I/O helpers
    # ------------------------------------------------------------------

    @staticmethod
    def load_clean_jsonl(path) -> list[CleanJD]:
        from pathlib import Path  # noqa: PLC0415

        records = []
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        records.append(CleanJD.model_validate_json(line))
                    except Exception as exc:
                        log.warning("load_clean.parse_error", error=str(exc))
        return records

    @staticmethod
    def write_labeled_jsonl(records: list[LabeledJD], path) -> None:
        from pathlib import Path  # noqa: PLC0415

        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            for r in records:
                f.write(r.model_dump_json() + "\n")
        log.info("labeled_written", path=str(p), count=len(records))
