"""Ingestion utilities for Master Profiles and Job Descriptions."""

from totailor.ingestion.job_loader import (
    load_job_auto,
    load_job_from_file,
    load_job_from_text,
    load_job_from_url,
)
from totailor.ingestion.profile_loader import load_master_profile

__all__ = [
    "load_job_auto",
    "load_job_from_file",
    "load_job_from_text",
    "load_job_from_url",
    "load_master_profile",
]
