"""
Skill derivation engine — pure Python, no LLM calls.

The mapping table is implemented as a deterministic function so that:
  - LLM annotators never produce expected/forbidden_skills directly
  - Changing the routing rules requires only a code change here
  - Annotators only confirm the four human-readable label fields

Mapping table (from P1.3 spec):
─────────────────────────────────────────────────────────────────────
Condition                               expected (+)        forbidden
─────────────────────────────────────────────────────────────────────
job_type=tech                           tech_stack_extract  —
                                        interview_rag
job_type=tech AND level in [sr, lead]  +github_scan         —
job_type=product OR design             portfolio_check     github_scan
                                        interview_rag
job_type=ops OR mgmt                   interview_rag       github_scan
                                                            portfolio_check
channel=campus                         +gpa_check           —
channel=social                          —                  gpa_check
locale=en                              +en_translate        —
locale=zh                               —                  en_translate
─────────────────────────────────────────────────────────────────────
"""

from __future__ import annotations

from typing import Union

# Full skill vocabulary
SKILL_ALL: frozenset[str] = frozenset({
    "tech_stack_extract",
    "github_scan",
    "gpa_check",
    "en_translate",
    "portfolio_check",
    "interview_rag",
})


def derive_skills_from_labels(
    labels: Union[dict, object],
) -> tuple[list[str], list[str]]:
    """
    Derive expected and forbidden skills from label fields.

    Args:
        labels: A dict or object with attributes job_type, level, channel, locale.

    Returns:
        (expected_skills, forbidden_skills) — both sorted for determinism.

    Raises:
        KeyError / AttributeError: if a required label field is missing.
    """
    if isinstance(labels, dict):
        job_type = labels["job_type"]
        level    = labels["level"]
        channel  = labels["channel"]
        locale   = labels["locale"]
    else:
        job_type = labels.job_type
        level    = labels.level
        channel  = labels.channel
        locale   = labels.locale

    expected: set[str] = set()
    forbidden: set[str] = set()

    # --- job_type rules ---
    if job_type == "tech":
        expected |= {"tech_stack_extract", "interview_rag"}
        if level in ("senior", "lead"):
            expected.add("github_scan")

    if job_type in ("product", "design"):
        expected |= {"portfolio_check", "interview_rag"}
        forbidden.add("github_scan")

    if job_type in ("ops", "mgmt"):
        expected.add("interview_rag")
        forbidden |= {"github_scan", "portfolio_check"}

    # --- channel rules ---
    if channel == "campus":
        expected.add("gpa_check")
    else:  # social
        forbidden.add("gpa_check")

    # --- locale rules ---
    if locale == "en":
        expected.add("en_translate")
    else:  # zh
        forbidden.add("en_translate")

    # Sanity: expected and forbidden must be disjoint subsets of SKILL_ALL
    unknown = (expected | forbidden) - SKILL_ALL
    if unknown:
        raise ValueError(f"Unknown skills derived: {unknown}")

    overlap = expected & forbidden
    if overlap:
        # expected wins on conflict (shouldn't happen with current rules)
        forbidden -= overlap

    return sorted(expected), sorted(forbidden)
