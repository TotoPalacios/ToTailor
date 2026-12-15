"""ToTailor analysis, scoring, and adaptation engine."""

from totailor.engine.analyzer import analyze_job, analyze_job_deterministic, detect_gaps
from totailor.engine.llm_client import LLMClient
from totailor.engine.scorer import score_profile
from totailor.engine.tailor import compact_cv_for_single_page, tailor_cv

__all__ = [
    "LLMClient",
    "analyze_job",
    "analyze_job_deterministic",
    "compact_cv_for_single_page",
    "detect_gaps",
    "score_profile",
    "tailor_cv",
]
