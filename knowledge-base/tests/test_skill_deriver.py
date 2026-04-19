"""
Tests for kb_builder.labeling.skill_deriver.

15+ parametrized cases covering all label combinations.
"""

import pytest

from kb_builder.labeling.skill_deriver import SKILL_ALL, derive_skills_from_labels


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def derive(job_type, level, channel, locale):
    return derive_skills_from_labels(
        {"job_type": job_type, "level": level, "channel": channel, "locale": locale}
    )


# ---------------------------------------------------------------------------
# Parametrized test cases
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("job_type,level,channel,locale,exp_expected,exp_forbidden", [
    # --- tech ---
    ("tech", "junior", "social", "zh",
     ["interview_rag", "tech_stack_extract"],
     ["en_translate", "gpa_check"]),

    ("tech", "middle", "social", "zh",
     ["interview_rag", "tech_stack_extract"],
     ["en_translate", "gpa_check"]),

    ("tech", "senior", "social", "zh",
     ["github_scan", "interview_rag", "tech_stack_extract"],
     ["en_translate", "gpa_check"]),

    ("tech", "lead", "social", "zh",
     ["github_scan", "interview_rag", "tech_stack_extract"],
     ["en_translate", "gpa_check"]),

    # tech + campus
    ("tech", "junior", "campus", "zh",
     ["gpa_check", "interview_rag", "tech_stack_extract"],
     ["en_translate"]),

    # tech + en
    ("tech", "senior", "social", "en",
     ["en_translate", "github_scan", "interview_rag", "tech_stack_extract"],
     ["gpa_check"]),

    # --- product ---
    ("product", "middle", "social", "zh",
     ["interview_rag", "portfolio_check"],
     ["en_translate", "gpa_check", "github_scan"]),

    ("product", "junior", "campus", "zh",
     ["gpa_check", "interview_rag", "portfolio_check"],
     ["en_translate", "github_scan"]),

    # --- design ---
    ("design", "junior", "social", "zh",
     ["interview_rag", "portfolio_check"],
     ["en_translate", "gpa_check", "github_scan"]),

    ("design", "middle", "campus", "en",
     ["en_translate", "gpa_check", "interview_rag", "portfolio_check"],
     ["github_scan"]),

    # --- ops ---
    ("ops", "middle", "social", "zh",
     ["interview_rag"],
     ["en_translate", "gpa_check", "github_scan", "portfolio_check"]),

    ("ops", "junior", "campus", "zh",
     ["gpa_check", "interview_rag"],
     ["en_translate", "github_scan", "portfolio_check"]),

    # --- mgmt ---
    ("mgmt", "lead", "social", "zh",
     ["interview_rag"],
     ["en_translate", "gpa_check", "github_scan", "portfolio_check"]),

    ("mgmt", "senior", "social", "en",
     ["en_translate", "interview_rag"],
     ["gpa_check", "github_scan", "portfolio_check"]),

    # --- mgmt + campus ---
    ("mgmt", "middle", "campus", "zh",
     ["gpa_check", "interview_rag"],
     ["en_translate", "github_scan", "portfolio_check"]),
])
def test_derive_skills(job_type, level, channel, locale, exp_expected, exp_forbidden):
    expected, forbidden = derive(job_type, level, channel, locale)
    assert expected == sorted(exp_expected), f"Expected mismatch for {job_type}/{level}/{channel}/{locale}"
    assert forbidden == sorted(exp_forbidden), f"Forbidden mismatch for {job_type}/{level}/{channel}/{locale}"


def test_derive_skills_object_input():
    """derive_skills_from_labels also accepts objects with attribute access."""
    from kb_builder.labeling.schema import Labels  # noqa: PLC0415

    labels = Labels(job_type="tech", sub_type="backend", level="senior",
                    locale="zh", channel="social")
    expected, forbidden = derive_skills_from_labels(labels)
    assert "github_scan" in expected
    assert "en_translate" in forbidden


def test_derive_skills_coverage():
    """Every derived skill belongs to SKILL_ALL; no unknown values leak through."""
    combos = [
        ("tech", "junior", "social", "zh"),
        ("product", "middle", "campus", "en"),
        ("design", "senior", "social", "zh"),
        ("ops", "lead", "campus", "en"),
        ("mgmt", "junior", "social", "zh"),
    ]
    for combo in combos:
        exp, forb = derive(*combo)
        assert set(exp).issubset(SKILL_ALL), f"Unknown skills in expected: {set(exp) - SKILL_ALL}"
        assert set(forb).issubset(SKILL_ALL), f"Unknown skills in forbidden: {set(forb) - SKILL_ALL}"


def test_derive_skills_no_overlap():
    """expected and forbidden must be disjoint for all combinations."""
    job_types = ["tech", "product", "design", "ops", "mgmt"]
    levels = ["junior", "middle", "senior", "lead"]
    channels = ["social", "campus"]
    locales = ["zh", "en"]
    for jt in job_types:
        for lv in levels:
            for ch in channels:
                for lo in locales:
                    exp, forb = derive(jt, lv, ch, lo)
                    overlap = set(exp) & set(forb)
                    assert not overlap, (
                        f"Overlap for {jt}/{lv}/{ch}/{lo}: {overlap}"
                    )


def test_derive_skills_sorted():
    """Both output lists are sorted alphabetically."""
    exp, forb = derive("tech", "senior", "campus", "en")
    assert exp == sorted(exp)
    assert forb == sorted(forb)
