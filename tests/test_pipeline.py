"""End-to-end pipeline, gap analysis, variant selection, and archive tests."""

from totailor.config import EXAMPLE_PROFILE_PATH, PROJECT_ROOT
from totailor.engine.analyzer import analyze_job_deterministic, detect_gaps
from totailor.engine.tailor import tailor_cv
from totailor.ingestion.job_loader import load_job_from_file
from totailor.ingestion.profile_loader import load_master_profile
from totailor.pipeline import run_pipeline


def test_gap_detector_identifies_matched_and_missing_skills():
    profile, _ = load_master_profile(EXAMPLE_PROFILE_PATH)
    job_in = load_job_from_file(PROJECT_ROOT / "sample_jobs" / "senior_data_automation_engineer.txt")
    job = analyze_job_deterministic(job_in, profile)
    gaps = detect_gaps(job, profile)

    matched_terms = {m.matched_profile_skill.lower() for m in gaps.matched_skills}
    missing_terms = {m.term.lower() for m in gaps.missing_skills}

    assert "python" in matched_terms
    assert "apache airflow" in matched_terms
    assert "kubernetes" in missing_terms or "kafka" in missing_terms
    assert gaps.required_coverage_pct == 100.0


def test_variant_selection_adapts_to_role_focus():
    profile, _ = load_master_profile(EXAMPLE_PROFILE_PATH)

    tech_job = analyze_job_deterministic(
        load_job_from_file(PROJECT_ROOT / "sample_jobs" / "senior_data_automation_engineer.txt"),
        profile,
    )
    fin_job = analyze_job_deterministic(
        load_job_from_file(PROJECT_ROOT / "sample_jobs" / "fintech_operations_lead.txt"),
        profile,
    )

    tech_cv, _, _ = tailor_cv(tech_job, profile, use_llm=False)
    fin_cv, _, _ = tailor_cv(fin_job, profile, use_llm=False)

    tech_angles = [b.variant_angle for b in tech_cv.experiences[0].bullets]
    fin_angles = [b.variant_angle for b in fin_cv.experiences[0].bullets]

    assert "technical" in tech_angles
    assert any(a in ("financial", "leadership", "business") for a in fin_angles)
    assert tech_cv.experiences[0].bullets[0].text != fin_cv.experiences[0].bullets[0].text


def test_full_pipeline_archives_and_builds_1page_pdf(tmp_path):
    sample_job = PROJECT_ROOT / "sample_jobs" / "senior_data_automation_engineer.txt"
    result = run_pipeline(
        job_source=str(sample_job),
        profile_path=EXAMPLE_PROFILE_PATH,
        template_name="editorial_ribbon",
        use_llm=False,
        save_archive=True,
        archive_root=tmp_path,
    )

    assert result.page_count == 1
    assert result.guardrail_report.passed is True
    assert result.archive_dir is not None and result.archive_dir.exists()
    assert result.pdf_path is not None and result.pdf_path.exists()
    assert result.pdf_path.name.startswith("CV_Vance_")
    assert result.pdf_path.name.endswith(".pdf")
    assert (result.archive_dir / "job_description.txt").exists()
    assert (result.archive_dir / "tailored_cv.json").exists()
    assert (result.archive_dir / "gap_analysis.json").exists()
