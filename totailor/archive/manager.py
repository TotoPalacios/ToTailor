"""Application History Archive manager saving traceable runs to applications/YYYY-MM_Company_Role/."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from totailor.config import DEFAULT_ARCHIVE_DIR
from totailor.models.job import GapAnalysisReport, JobAnalysis, JobInput
from totailor.models.tailored import GuardrailReport, TailoredCV


def _pascal_slug(value: str, max_len: int = 36) -> str:
    words = re.findall(r"[A-Za-z0-9]+", value or "")
    if not words:
        return "Unknown"
    joined = "".join(w[:1].upper() + w[1:] for w in words)
    return joined[:max_len]


def _folder_slug(value: str, max_len: int = 40) -> str:
    words = re.findall(r"[A-Za-z0-9]+", value or "")
    if not words:
        return "Unknown"
    joined = "_".join(w[:1].upper() + w[1:] for w in words)
    return joined[:max_len].strip("_")


def build_pdf_filename(last_name: str, company: str, role: str) -> str:
    """Return strict CV_LastName_Company_Role.pdf naming convention."""
    ln = _pascal_slug(last_name, 18)
    co = _pascal_slug(company, 20)
    ro = _pascal_slug(role, 24)
    return f"CV_{ln}_{co}_{ro}.pdf"


def build_archive_folder_name(company: str, role: str, when: datetime | None = None) -> str:
    """Return YYYY-MM_Company_Role archive directory name."""
    dt = when or datetime.now()
    ym = dt.strftime("%Y-%m")
    co = _folder_slug(company, 30)
    ro = _folder_slug(role, 36)
    return f"{ym}_{co}_{ro}"


def save_application_archive(
    job_input: JobInput,
    job_analysis: JobAnalysis,
    gap_report: GapAnalysisReport,
    tailored_cv: TailoredCV,
    guardrail_report: GuardrailReport,
    pdf_bytes: bytes,
    template_name: str,
    page_count: int,
    archive_root: Path | None = None,
) -> tuple[Path, Path]:
    """Persist full traceable run folder and return (folder_path, pdf_path)."""
    root = archive_root or DEFAULT_ARCHIVE_DIR
    root.mkdir(parents=True, exist_ok=True)

    base_name = build_archive_folder_name(job_analysis.company, job_analysis.role_title)
    target_dir = root / base_name
    if target_dir.exists():
        # Preserve previous runs in the same month without overwriting
        stamp = datetime.now().strftime("%d_%H%M%S")
        target_dir = root / f"{base_name}_{stamp}"
    target_dir.mkdir(parents=True, exist_ok=True)

    last_name = tailored_cv.personal.get("last_name", "Candidate")
    pdf_name = build_pdf_filename(last_name, job_analysis.company, job_analysis.role_title)
    pdf_path = target_dir / pdf_name

    (target_dir / "job_description.txt").write_text(job_input.raw_text, encoding="utf-8")
    (target_dir / "job_analysis.json").write_text(
        job_analysis.model_dump_json(indent=2), encoding="utf-8"
    )
    (target_dir / "gap_analysis.json").write_text(
        gap_report.model_dump_json(indent=2), encoding="utf-8"
    )
    (target_dir / "tailored_cv.json").write_text(
        tailored_cv.model_dump_json(indent=2), encoding="utf-8"
    )
    (target_dir / "guardrail_report.json").write_text(
        guardrail_report.model_dump_json(indent=2), encoding="utf-8"
    )
    pdf_path.write_bytes(pdf_bytes)

    metadata = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "company": job_analysis.company,
        "role_title": job_analysis.role_title,
        "template": template_name,
        "page_count": page_count,
        "pdf_filename": pdf_name,
        "source_type": job_input.source_type,
        "source_ref": job_input.source_ref,
        "match_score": gap_report.overall_match_score,
        "tailoring_mode": tailored_cv.tailoring_mode,
        "guardrail_passed": guardrail_report.passed,
    }
    (target_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    return target_dir, pdf_path


def list_archived_applications(archive_root: Path | None = None) -> list[dict[str, Any]]:
    """List saved application archives newest-first for CLI and Web UI."""
    root = archive_root or DEFAULT_ARCHIVE_DIR
    if not root.exists():
        return []

    records: list[dict[str, Any]] = []
    for entry in sorted(root.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if not entry.is_dir():
            continue
        meta_file = entry / "metadata.json"
        if meta_file.exists():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
                meta["folder_name"] = entry.name
                meta["folder_path"] = str(entry)
                records.append(meta)
            except Exception:
                continue
    return records
