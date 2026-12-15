"""Tests for MasterProfile loading, validation, and job ingestion."""

from pathlib import Path

import pytest

from totailor.config import EXAMPLE_PROFILE_PATH, PROJECT_ROOT
from totailor.ingestion.job_loader import load_job_auto, load_job_from_file, load_job_from_text
from totailor.ingestion.profile_loader import load_master_profile
from totailor.models.profile import MasterProfile


def test_load_example_profile_yaml():
    profile, path = load_master_profile(EXAMPLE_PROFILE_PATH)
    assert path == EXAMPLE_PROFILE_PATH.resolve()
    assert profile.personal.full_name == "Elena Vance"
    assert len(profile.experiences) >= 4
    assert len(profile.projects) >= 3
    for exp in profile.experiences:
        for ach in exp.achievements:
            assert len(ach.variants) >= 2


def test_duplicate_achievement_id_rejected():
    data = {
        "personal": {
            "first_name": "Jane",
            "last_name": "Doe",
            "headline": "Engineer",
            "email": "jane@example.com",
        },
        "experiences": [
            {
                "id": "e1",
                "company": "Acme",
                "role": "Dev",
                "start_date": "2022",
                "end_date": "Present",
                "achievements": [
                    {
                        "id": "dup_id",
                        "variants": {"technical": "Built API cutting latency by 20%."},
                    }
                ],
            },
            {
                "id": "e2",
                "company": "Beta",
                "role": "Dev",
                "start_date": "2020",
                "end_date": "2022",
                "achievements": [
                    {
                        "id": "dup_id",
                        "variants": {"technical": "Scaled worker queue by 3x."},
                    }
                ],
            },
        ],
    }
    with pytest.raises(ValueError, match="Duplicate achievement id"):
        MasterProfile.model_validate(data)


def test_job_loader_file_and_text():
    sample_file = PROJECT_ROOT / "sample_jobs" / "senior_data_automation_engineer.txt"
    job = load_job_from_file(sample_file)
    assert job.source_type == "file"
    assert "StripeFlow Technologies" in job.raw_text

    auto_job = load_job_auto(str(sample_file))
    assert auto_job.source_type == "file"

    pasted = load_job_from_text("Company: DemoCo\nRole: Python Automation Engineer\nRequirements: Python, SQL, Airflow.")
    assert pasted.source_type == "paste"


def test_gitignore_protects_private_master_profile():
    gitignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "master_profile.yaml" in gitignore
    assert "master_profile.json" in gitignore
    assert "applications/" in gitignore
