"""End-to-end ToTailor orchestration pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from totailor.archive.manager import save_application_archive
from totailor.engine.analyzer import analyze_job, detect_gaps
from totailor.engine.tailor import tailor_cv
from totailor.ingestion.job_loader import load_job_auto
from totailor.ingestion.profile_loader import load_master_profile
from totailor.models.job import GapAnalysisReport, JobAnalysis, JobInput, ScoredItem
from totailor.models.profile import MasterProfile
from totailor.models.tailored import GuardrailReport, TailoredCV
from totailor.rendering.pdf_compiler import compile_cv_to_pdf


@dataclass
class PipelineResult:
    """Complete output of a single ToTailor run."""

    profile_path: Path
    profile: MasterProfile
    job_input: JobInput
    job_analysis: JobAnalysis
    gap_report: GapAnalysisReport
    tailored_cv: TailoredCV
    guardrail_report: GuardrailReport
    scored_items: list[ScoredItem]
    rendered_html: str
    pdf_bytes: bytes
    page_count: int
    archive_dir: Path | None = None
    pdf_path: Path | None = None


def run_pipeline(
    job_source: str | JobInput,
    profile_path: str | Path | None = None,
    template_name: str = "editorial_ribbon",
    use_llm: bool = True,
    save_archive: bool = True,
    archive_root: Path | None = None,
) -> PipelineResult:
    """Execute the full Job Posting -> Gap Analysis -> Guardrailed Tailoring -> 1-Page PDF pipeline."""
    profile, resolved_profile = load_master_profile(profile_path)
    job_input = job_source if isinstance(job_source, JobInput) else load_job_auto(job_source)

    job_analysis = analyze_job(job_input, profile, use_llm=use_llm)
    gap_report = detect_gaps(job_analysis, profile)
    tailored_cv, guardrail_report, scored_items = tailor_cv(job_analysis, profile, use_llm=use_llm)

    pdf_bytes, final_cv, rendered_html, page_count = compile_cv_to_pdf(
        tailored_cv,
        template_name=template_name,
    )

    archive_dir: Path | None = None
    pdf_path: Path | None = None
    if save_archive:
        archive_dir, pdf_path = save_application_archive(
            job_input=job_input,
            job_analysis=job_analysis,
            gap_report=gap_report,
            tailored_cv=final_cv,
            guardrail_report=guardrail_report,
            pdf_bytes=pdf_bytes,
            template_name=template_name,
            page_count=page_count,
            archive_root=archive_root,
        )

    return PipelineResult(
        profile_path=resolved_profile,
        profile=profile,
        job_input=job_input,
        job_analysis=job_analysis,
        gap_report=gap_report,
        tailored_cv=final_cv,
        guardrail_report=guardrail_report,
        scored_items=scored_items,
        rendered_html=rendered_html,
        pdf_bytes=pdf_bytes,
        page_count=page_count,
        archive_dir=archive_dir,
        pdf_path=pdf_path,
    )
