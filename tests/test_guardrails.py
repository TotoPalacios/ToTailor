"""Tests for anti-hallucination guardrails and strict length enforcement."""

from totailor.config import EXAMPLE_PROFILE_PATH
from totailor.engine.analyzer import analyze_job_deterministic
from totailor.engine.tailor import tailor_cv
from totailor.ingestion.job_loader import load_job_from_text
from totailor.ingestion.profile_loader import load_master_profile
from totailor.models.tailored import verify_against_master


def _sample_tailored():
    profile, _ = load_master_profile(EXAMPLE_PROFILE_PATH)
    job_input = load_job_from_text(
        "Company: FinScale\nRole: Lead Data Engineer\nRequired: Python, SQL, Apache Airflow, Snowflake, dbt."
    )
    job = analyze_job_deterministic(job_input, profile)
    cv, report, _ = tailor_cv(job, profile, use_llm=False)
    return profile, cv, report


def test_baseline_tailoring_passes_guardrails():
    _, _, report = _sample_tailored()
    assert report.passed is True
    assert report.violations == []
    assert len(report.verified_achievement_ids) >= 4


def test_guardrail_catches_invented_metric():
    profile, cv, _ = _sample_tailored()
    # Inject a fabricated percentage into an existing bullet
    cv.experiences[0].bullets[0].text += " boosting revenue by 999%"
    report = verify_against_master(cv, profile)
    assert report.passed is False
    assert any("ungrounded numbers" in v for v in report.violations)


def test_guardrail_catches_fabricated_company():
    profile, cv, _ = _sample_tailored()
    cv.experiences[0].company = "Google DeepMind"
    report = verify_against_master(cv, profile)
    assert report.passed is False
    assert any("Experience metadata altered" in v for v in report.violations)


def test_guardrail_catches_invented_skill():
    profile, cv, _ = _sample_tailored()
    cv.skill_groups[0].skills.append("QuantumRustDB")
    report = verify_against_master(cv, profile)
    assert report.passed is False
    assert any("does not exist in master profile" in v for v in report.violations)


def test_guardrail_catches_ungrounded_summary_number():
    profile, cv, _ = _sample_tailored()
    cv.professional_summary = "Engineer with 25 years leading 800-person teams across global banks."
    report = verify_against_master(cv, profile)
    assert report.passed is False
    assert any("ungrounded numeric claims" in v for v in report.violations)
