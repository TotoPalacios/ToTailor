"""Flexible job description ingestion: terminal paste, local file, or URL."""

from __future__ import annotations

import re
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

from totailor.models.job import JobInput


def load_job_from_file(path: str | Path) -> JobInput:
    """Read a job description from a local .txt or .md file."""
    file_path = Path(path).expanduser().resolve()
    if not file_path.exists():
        raise FileNotFoundError(f"Job description file not found: {file_path}")
    text = file_path.read_text(encoding="utf-8").strip()
    if len(text) < 20:
        raise ValueError(f"Job description file '{file_path}' is too short or empty.")
    return JobInput(raw_text=text, source_type="file", source_ref=str(file_path))


def load_job_from_url(url: str, timeout: float = 15.0) -> JobInput:
    """Fetch and clean text from a job posting URL."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }
    with httpx.Client(follow_redirects=True, timeout=timeout, headers=headers) as client:
        response = client.get(url)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "nav", "footer", "header", "aside"]):
        tag.decompose()

    # Prefer main job container if recognizable
    main_node = (
        soup.find("main")
        or soup.find(attrs={"role": "main"})
        or soup.find(class_=re.compile(r"(job|posting|description|content)", re.I))
        or soup.body
        or soup
    )

    lines = [line.strip() for line in main_node.get_text("\n").splitlines()]
    cleaned_lines = [line for line in lines if line and len(line) > 1]
    text = "\n".join(cleaned_lines)

    if len(text) < 40:
        raise ValueError(
            "Fetched page did not contain enough readable job text (site may require JS rendering or auth). "
            "Paste the job text or save it to a .txt file instead."
        )

    return JobInput(raw_text=text[:18000], source_type="url", source_ref=url)


def load_job_from_text(text: str, source_type: str = "paste", source_ref: str = "") -> JobInput:
    """Wrap raw pasted or API-submitted job description text."""
    clean = (text or "").strip()
    if len(clean) < 20:
        raise ValueError("Job description text is too short (minimum 20 characters).")
    return JobInput(raw_text=clean, source_type=source_type, source_ref=source_ref)  # type: ignore[arg-type]


def load_job_auto(source: str) -> JobInput:
    """Auto-detect whether source is a URL, existing file path, or raw job text."""
    stripped = (source or "").strip()
    if stripped.startswith(("http://", "https://")):
        return load_job_from_url(stripped)
    candidate_path = Path(stripped)
    if len(stripped) < 260 and candidate_path.exists() and candidate_path.is_file():
        return load_job_from_file(candidate_path)
    return load_job_from_text(stripped, source_type="paste")
