"""Tests for executive_split template compilation and FastAPI Web UI endpoints."""

from fastapi.testclient import TestClient

from totailor.app_launcher import ensure_app_icon
from totailor.config import EXAMPLE_PROFILE_PATH, PROJECT_ROOT
from totailor.pipeline import run_pipeline
from totailor.web.app import app


def test_executive_split_template_compiles_to_1_page(tmp_path):
    sample_job = PROJECT_ROOT / "sample_jobs" / "fintech_operations_lead.txt"
    result = run_pipeline(
        job_source=str(sample_job),
        profile_path=EXAMPLE_PROFILE_PATH,
        template_name="executive_split",
        use_llm=False,
        save_archive=True,
        archive_root=tmp_path,
    )
    assert result.page_count == 1
    assert result.pdf_path is not None and result.pdf_path.exists()


def test_web_api_meta_and_generate():
    client = TestClient(app)

    home = client.get("/")
    assert home.status_code == 200
    assert "ToTailor Studio" in home.text

    meta = client.get("/api/meta")
    assert meta.status_code == 200
    meta_json = meta.json()
    assert "editorial_ribbon" in meta_json["templates"]
    assert "executive_split" in meta_json["templates"]

    sample_text = (PROJECT_ROOT / "sample_jobs" / "senior_data_automation_engineer.txt").read_text(
        encoding="utf-8"
    )
    gen = client.post(
        "/api/generate",
        json={
            "job_text": sample_text,
            "profile_path": str(EXAMPLE_PROFILE_PATH),
            "template_name": "editorial_ribbon",
            "use_llm": False,
            "save_archive": False,
        },
    )
    assert gen.status_code == 200
    payload = gen.json()
    assert payload["page_count"] == 1
    assert payload["guardrail_report"]["passed"] is True
    assert "Elena" in payload["rendered_html"]

    # Verify profile-detail and live recompile endpoints
    prof = client.get("/api/profile-detail", params={"profile_path": str(EXAMPLE_PROFILE_PATH)})
    assert prof.status_code == 200
    assert prof.json()["profile"]["personal"]["first_name"] == "Elena"

    recomp = client.post(
        "/api/recompile",
        json={
            "profile_path": str(EXAMPLE_PROFILE_PATH),
            "template_name": "executive_split",
            "tailored_cv": payload["tailored_cv"],
            "summary_angle": "business",
        },
    )
    assert recomp.status_code == 200
    assert recomp.json()["page_count"] == 1
    assert recomp.json()["guardrail_report"]["passed"] is True

    ico = ensure_app_icon()
    assert ico.exists()
