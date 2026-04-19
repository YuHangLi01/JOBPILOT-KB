"""
Confidence estimator for LLM annotations.

Week 1 implementation: two heuristic signals.

Signal 1 — Reasoning quality (from LLM self-commentary):
  - Low-confidence hedges in the reasoning string → penalise
  - Very short / empty reasoning → penalise

Signal 2 — JD completeness:
  - Explicit year requirement found in JD text → boost
  - Very short JD text → penalise

Combined score is clipped to [0.0, 1.0].

Future (Week 2+): consistency resampling — call LLM 3× on low-conf samples,
compare majority vote, write result to a separate `consistency_check` field.
"""

from __future__ import annotations

import re

# Hedge words that indicate the LLM is uncertain
_LOW_CONF_WORDS_ZH = ["不明确", "推测", "可能", "不确定", "模糊", "猜测", "不清楚"]
_LOW_CONF_WORDS_EN = ["unclear", "uncertain", "maybe", "possibly", "not sure",
                      "ambiguous", "guess", "hard to tell"]
_LOW_CONF_WORDS = _LOW_CONF_WORDS_ZH + _LOW_CONF_WORDS_EN

# Regex: explicit work-year requirement in the JD body
_RE_YEARS = re.compile(r"\d+\s*[年+]", re.IGNORECASE)
_RE_YEARS_EN = re.compile(r"\d+\+?\s*years?", re.IGNORECASE)

_BASELINE = 0.70
_SHORT_REASONING_THRESHOLD = 10   # chars
_SHORT_JD_THRESHOLD = 250          # chars


def estimate_confidence(
    labels: dict,
    llm_reasoning: str,
    jd_text: str,
) -> float:
    """
    Estimate annotation confidence in [0, 1].

    Args:
        labels: The label dict produced by the LLM (job_type, level, etc.).
                Not currently used but reserved for future signal logic.
        llm_reasoning: The one-sentence reasoning string from the LLM output.
        jd_text: The original cleaned JD text.

    Returns:
        A float in [0.0, 1.0] rounded to 3 decimal places.
    """
    score = _BASELINE

    # --- Signal 1: reasoning quality ---
    reasoning = llm_reasoning or ""
    if any(w in reasoning for w in _LOW_CONF_WORDS):
        score -= 0.15
    if len(reasoning) < _SHORT_REASONING_THRESHOLD:
        score -= 0.10

    # --- Signal 2: JD completeness ---
    if _RE_YEARS.search(jd_text) or _RE_YEARS_EN.search(jd_text):
        score += 0.10
    if len(jd_text) < _SHORT_JD_THRESHOLD:
        score -= 0.10

    return round(max(0.0, min(1.0, score)), 3)
