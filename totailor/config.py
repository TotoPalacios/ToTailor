"""Configuration and paths for ToTailor."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

TEMPLATES_DIR = Path(__file__).resolve().parent / "rendering" / "templates"
WEB_STATIC_DIR = Path(__file__).resolve().parent / "web" / "static"
DEFAULT_ARCHIVE_DIR = PROJECT_ROOT / "applications"
EXAMPLE_PROFILE_PATH = PROJECT_ROOT / "example_profile.yaml"

# Guardrail defaults for strict 1-page density
DEFAULT_LIMITS = {
    "max_headline_chars": 95,
    "max_summary_chars": 360,
    "max_experiences": 4,
    "max_bullets_per_experience": 4,
    "max_bullet_chars": 210,
    "max_projects": 2,
    "max_project_bullets": 2,
    "max_education": 2,
    "max_certifications": 3,
    "max_skill_groups": 4,
    "max_skills_per_group": 7,
    "max_total_skills": 24,
}

# Brand Visual Identity Palette
BRAND_PALETTE = {
    "primary_red": "#E31B23",
    "pure_white": "#FFFFFF",
    "rich_black": "#111111",
    "deep_crimson": "#7C0808",
    "warm_stone_grey": "#BFBFA8",
    "dark_olive_charcoal": "#2B2B1F",
}


def resolve_default_profile_path() -> Path:
    """Resolve the active master profile path, preferring private paths over example_profile.yaml."""
    env_path = os.getenv("TOTAILOR_PROFILE_PATH")
    if env_path:
        candidate = Path(env_path).expanduser().resolve()
        if candidate.exists():
            return candidate

    for name in ("master_profile.yaml", "master_profile.yml", "master_profile.json"):
        candidate = PROJECT_ROOT / name
        if candidate.exists():
            return candidate

    return EXAMPLE_PROFILE_PATH
