"""FastAPI backend for the ToTailor Studio Desktop App & Preview Dashboard."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from totailor.archive.manager import build_pdf_filename, list_archived_applications
from totailor.config import (
    DEFAULT_ARCHIVE_DIR,
    EXAMPLE_PROFILE_PATH,
    PROJECT_ROOT,
    WEB_STATIC_DIR,
    resolve_default_profile_path,
)
from totailor.engine.llm_client import LLMClient
from totailor.ingestion.job_loader import load_job_from_text, load_job_from_url
from totailor.ingestion.profile_loader import load_master_profile
from totailor.models.profile import MasterProfile
from totailor.models.tailored import TailoredCV, verify_against_master
from totailor.pipeline import run_pipeline
from totailor.rendering.pdf_compiler import compile_cv_to_pdf, list_templates, render_cv_html

app = FastAPI(title="ToTailor Studio — Automated Tailored CV Generator", version="0.2.0")

WEB_DIST_DIR = Path(__file__).resolve().parent / "dist"
if (WEB_DIST_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(WEB_DIST_DIR / "assets")), name="assets")
if WEB_STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_STATIC_DIR)), name="static")


class GenerateRequest(BaseModel):
    job_text: str = ""
    job_url: str = ""
    profile_path: str | None = None
    template_name: str = Field(default="editorial_ribbon")
    use_llm: bool = True
    save_archive: bool = True


class RecompileRequest(BaseModel):
    profile_path: str | None = None
    template_name: str = Field(default="editorial_ribbon")
    tailored_cv: dict[str, Any]
    bullet_angles: dict[str, str] = Field(default_factory=dict)
    summary_angle: str | None = None
    folder_name: str = ""


class SaveProfileRequest(BaseModel):
    profile_data: dict[str, Any]
    target_filename: str = "master_profile.yaml"


@app.get("/", response_class=HTMLResponse)
@app.get("/studio", response_class=HTMLResponse)
@app.get("/studio/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    dist_index = WEB_DIST_DIR / "index.html"
    if not dist_index.exists():
        raise HTTPException(
            status_code=404,
            detail="Frontend production build not found. Run 'npm run build' inside frontend/.",
        )
    return HTMLResponse(dist_index.read_text(encoding="utf-8"))


@app.get("/api/meta")
def get_meta() -> dict[str, Any]:
    default_profile = resolve_default_profile_path()
    profiles: list[dict[str, str]] = []
    for candidate in (
        PROJECT_ROOT / "master_profile.yaml",
        PROJECT_ROOT / "master_profile.yml",
        PROJECT_ROOT / "master_profile.json",
        EXAMPLE_PROFILE_PATH,
    ):
        if candidate.exists():
            profiles.append(
                {
                    "name": candidate.name,
                    "path": str(candidate),
                    "is_private": str(candidate.name != "example_profile.yaml"),
                }
            )
    if str(default_profile) not in {p["path"] for p in profiles} and default_profile.exists():
        profiles.insert(
            0,
            {"name": default_profile.name, "path": str(default_profile), "is_private": "True"},
        )

    sample_dir = PROJECT_ROOT / "sample_jobs"
    samples: list[dict[str, str]] = []
    if sample_dir.exists():
        for f in sorted(sample_dir.glob("*.txt")):
            samples.append(
                {
                    "id": f.stem,
                    "label": f.stem.replace("_", " ").title(),
                    "content": f.read_text(encoding="utf-8"),
                }
            )

    llm = LLMClient()
    return {
        "default_profile": str(default_profile),
        "profiles": profiles,
        "templates": list_templates(),
        "llm_available": llm.is_available(),
        "llm_provider": llm.active_provider(),
        "samples": samples,
    }


@app.get("/api/profile-summary")
def get_profile_summary(profile_path: str | None = None) -> dict[str, Any]:
    try:
        profile, resolved = load_master_profile(profile_path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "path": str(resolved),
        "is_example": resolved.name == "example_profile.yaml",
        "full_name": profile.personal.full_name,
        "headline": profile.personal.headline,
        "pillars": profile.pillars,
        "counts": {
            "experiences": len(profile.experiences),
            "achievements": sum(len(e.achievements) for e in profile.experiences)
            + sum(len(p.achievements) for p in profile.projects),
            "projects": len(profile.projects),
            "skills": len(profile.skills),
        },
    }


@app.get("/api/profile-detail")
def get_profile_detail(profile_path: str | None = None) -> dict[str, Any]:
    try:
        profile, resolved = load_master_profile(profile_path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "path": str(resolved),
        "filename": resolved.name,
        "is_example": resolved.name == "example_profile.yaml",
        "profile": profile.model_dump(),
    }


@app.post("/api/profile-save")
def save_profile(req: SaveProfileRequest) -> dict[str, Any]:
    """Validate and save a private master_profile.yaml (never overwrites example_profile.yaml)."""
    filename = Path(req.target_filename).name
    if filename == "example_profile.yaml":
        filename = "master_profile.yaml"
    if not filename.endswith((".yaml", ".yml", ".json")):
        filename = f"{filename}.yaml"

    try:
        validated = MasterProfile.model_validate(req.profile_data)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Schema validation failed: {exc}") from exc

    out_path = (PROJECT_ROOT / filename).resolve()
    if not str(out_path).startswith(str(PROJECT_ROOT.resolve())):
        raise HTTPException(status_code=400, detail="Invalid target path.")

    if out_path.suffix.lower() == ".json":
        out_path.write_text(validated.model_dump_json(indent=2), encoding="utf-8")
    else:
        dumped = yaml.safe_dump(
            validated.model_dump(), sort_keys=False, allow_unicode=True, width=100
        )
        out_path.write_text(dumped, encoding="utf-8")

    return {"saved": True, "path": str(out_path), "filename": out_path.name}


def _build_achievement_lookup(profile: MasterProfile) -> dict[str, dict[str, str]]:
    """Map achievement_id -> {angle: text}."""
    mapping: dict[str, dict[str, str]] = {}
    for exp in profile.experiences:
        for ach in exp.achievements:
            mapping[ach.id] = {v.angle: v.text for v in ach.variants}
    for proj in profile.projects:
        for ach in proj.achievements:
            mapping[ach.id] = {v.angle: v.text for v in ach.variants}
    return mapping


@app.post("/api/generate")
async def generate_cv(req: GenerateRequest) -> dict[str, Any]:
    if not req.job_text.strip() and not req.job_url.strip():
        raise HTTPException(status_code=400, detail="Provide either job_text or job_url.")

    try:
        if req.job_url.strip():
            job_input = await asyncio.to_thread(load_job_from_url, req.job_url.strip())
        else:
            job_input = load_job_from_text(req.job_text, source_type="api")

        result = await asyncio.to_thread(
            run_pipeline,
            job_input,
            req.profile_path,
            req.template_name,
            req.use_llm,
            req.save_archive,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    folder_name = result.archive_dir.name if result.archive_dir else ""
    pdf_filename = result.pdf_path.name if result.pdf_path else "CV_Tailored.pdf"

    return {
        "company": result.job_analysis.company,
        "role_title": result.job_analysis.role_title,
        "page_count": result.page_count,
        "folder_name": folder_name,
        "pdf_filename": pdf_filename,
        "pdf_url": f"/api/history/{folder_name}/pdf" if folder_name else "",
        "job_analysis": result.job_analysis.model_dump(),
        "gap_report": result.gap_report.model_dump(),
        "guardrail_report": result.guardrail_report.model_dump(),
        "tailored_cv": result.tailored_cv.model_dump(),
        "scored_items": [s.model_dump() for s in result.scored_items],
        "achievement_variants": _build_achievement_lookup(result.profile),
        "summary_angles": result.profile.summary_angles,
        "rendered_html": result.rendered_html,
    }


@app.post("/api/recompile")
async def recompile_cv(req: RecompileRequest) -> dict[str, Any]:
    """Swap achievement framing angles, summary angle, or template live with full guardrail re-check."""
    try:
        profile, _ = load_master_profile(req.profile_path)
        cv = TailoredCV.model_validate(req.tailored_cv)
        variants_map = _build_achievement_lookup(profile)

        # Apply any requested bullet variant swaps from verified MasterProfile
        for exp in cv.experiences:
            for b in exp.bullets:
                chosen_angle = req.bullet_angles.get(b.achievement_id)
                if chosen_angle and chosen_angle in variants_map.get(b.achievement_id, {}):
                    b.variant_angle = chosen_angle
                    b.text = variants_map[b.achievement_id][chosen_angle]
        for proj in cv.projects:
            for b in proj.bullets:
                chosen_angle = req.bullet_angles.get(b.achievement_id)
                if chosen_angle and chosen_angle in variants_map.get(b.achievement_id, {}):
                    b.variant_angle = chosen_angle
                    b.text = variants_map[b.achievement_id][chosen_angle]

        if req.summary_angle and req.summary_angle in profile.summary_angles:
            cv.professional_summary = profile.summary_angles[req.summary_angle].strip()

        report = verify_against_master(cv, profile)
        if not report.passed:
            raise ValueError(f"Guardrail check failed: {'; '.join(report.violations)}")

        pdf_bytes, final_cv, rendered_html, page_count = await asyncio.to_thread(
            compile_cv_to_pdf, cv, req.template_name
        )

        pdf_filename = build_pdf_filename(
            final_cv.personal.get("last_name", "Candidate"),
            final_cv.target_company,
            final_cv.target_role,
        )
        if req.folder_name:
            safe_dir = (DEFAULT_ARCHIVE_DIR / req.folder_name).resolve()
            if str(safe_dir).startswith(str(DEFAULT_ARCHIVE_DIR.resolve())) and safe_dir.exists():
                (safe_dir / "tailored_cv.json").write_text(
                    final_cv.model_dump_json(indent=2), encoding="utf-8"
                )
                (safe_dir / "guardrail_report.json").write_text(
                    report.model_dump_json(indent=2), encoding="utf-8"
                )
                (safe_dir / pdf_filename).write_bytes(pdf_bytes)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "page_count": page_count,
        "pdf_filename": pdf_filename,
        "pdf_url": f"/api/history/{req.folder_name}/pdf" if req.folder_name else "",
        "tailored_cv": final_cv.model_dump(),
        "guardrail_report": report.model_dump(),
        "rendered_html": rendered_html,
    }


@app.get("/api/history")
def get_history() -> dict[str, Any]:
    return {"applications": list_archived_applications()}


@app.get("/api/history/{folder_name}/pdf")
def download_history_pdf(folder_name: str) -> Response:
    safe_dir = (DEFAULT_ARCHIVE_DIR / folder_name).resolve()
    if not str(safe_dir).startswith(str(DEFAULT_ARCHIVE_DIR.resolve())) or not safe_dir.exists():
        raise HTTPException(status_code=404, detail="Application archive not found.")

    pdfs = list(safe_dir.glob("*.pdf"))
    if not pdfs:
        raise HTTPException(status_code=404, detail="PDF file missing in archive.")
    return FileResponse(
        path=pdfs[0],
        media_type="application/pdf",
        filename=pdfs[0].name,
    )


@app.post("/api/history/{folder_name}/open-folder")
def open_history_folder(folder_name: str) -> dict[str, Any]:
    safe_dir = (DEFAULT_ARCHIVE_DIR / folder_name).resolve()
    if not str(safe_dir).startswith(str(DEFAULT_ARCHIVE_DIR.resolve())) or not safe_dir.exists():
        raise HTTPException(status_code=404, detail="Application archive not found.")

    if os.name == "nt":
        os.startfile(str(safe_dir))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(safe_dir)])
    else:
        subprocess.Popen(["xdg-open", str(safe_dir)])
    return {"opened": str(safe_dir)}


@app.get("/api/history/{folder_name}")
def get_history_detail(folder_name: str) -> dict[str, Any]:
    safe_dir = (DEFAULT_ARCHIVE_DIR / folder_name).resolve()
    if not str(safe_dir).startswith(str(DEFAULT_ARCHIVE_DIR.resolve())) or not safe_dir.exists():
        raise HTTPException(status_code=404, detail="Application archive not found.")

    def _load_json(name: str) -> Any:
        p = safe_dir / name
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    meta = _load_json("metadata.json")
    tailored_data = _load_json("tailored_cv.json")
    rendered_html = ""
    if tailored_data:
        try:
            cv = TailoredCV.model_validate(tailored_data)
            rendered_html = render_cv_html(cv, template_name=meta.get("template", "editorial_ribbon"))
        except Exception:
            rendered_html = ""

    return {
        "metadata": meta,
        "job_description": (safe_dir / "job_description.txt").read_text(encoding="utf-8")
        if (safe_dir / "job_description.txt").exists()
        else "",
        "job_analysis": _load_json("job_analysis.json"),
        "gap_report": _load_json("gap_analysis.json"),
        "guardrail_report": _load_json("guardrail_report.json"),
        "tailored_cv": tailored_data,
        "rendered_html": rendered_html,
        "pdf_url": f"/api/history/{folder_name}/pdf",
    }
