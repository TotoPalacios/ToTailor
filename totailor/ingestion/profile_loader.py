"""Load and validate decoupled Master Profile YAML/JSON files."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from totailor.config import resolve_default_profile_path
from totailor.models.profile import MasterProfile


def load_master_profile(path: str | Path | None = None) -> tuple[MasterProfile, Path]:
    """Load MasterProfile from YAML or JSON, validating against strict Pydantic schema."""
    resolved = Path(path).expanduser().resolve() if path else resolve_default_profile_path()
    if not resolved.exists():
        raise FileNotFoundError(f"Master profile not found at: {resolved}")

    raw_text = resolved.read_text(encoding="utf-8")
    suffix = resolved.suffix.lower()
    if suffix == ".json":
        data = json.loads(raw_text)
    elif suffix in (".yaml", ".yml"):
        data = yaml.safe_load(raw_text)
    else:
        # Try YAML first, then JSON
        try:
            data = yaml.safe_load(raw_text)
        except yaml.YAMLError:
            data = json.loads(raw_text)

    if not isinstance(data, dict):
        raise ValueError(f"Profile at {resolved} must deserialize to a mapping/object.")

    profile = MasterProfile.model_validate(data)
    return profile, resolved
