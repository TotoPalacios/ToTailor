"""Pydantic schemas for job parsing, relevance scoring, and gap analysis."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class JobInput(BaseModel):
    """Raw job posting input before analysis."""

    raw_text: str = Field(..., min_length=20)
    source_type: Literal["paste", "file", "url", "api"] = "paste"
    source_ref: str = ""


class JobAnalysis(BaseModel):
    """Structured representation of a target job description."""

    company: str = Field(default="TargetCompany", min_length=1, max_length=100)
    role_title: str = Field(default="Target Role", min_length=1, max_length=120)
    seniority_level: Literal["entry", "mid", "senior", "staff", "lead", "executive"] = "senior"
    role_focus: str = Field(default="", max_length=260)
    preferred_angle: str = Field(default="technical", max_length=40)
    pillar_weights: dict[str, float] = Field(default_factory=dict)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    core_keywords: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    analysis_mode: Literal["llm", "deterministic"] = "deterministic"


class MatchedSkill(BaseModel):
    """Skill required/preferred by the job that exists in the Master Profile."""

    job_term: str
    matched_profile_skill: str
    priority: Literal["required", "preferred", "keyword"]
    evidence_sources: list[str] = Field(default_factory=list)


class MissingSkill(BaseModel):
    """Skill or keyword from the job posting absent from the Master Profile."""

    term: str
    priority: Literal["required", "preferred"]
    recommendation: str


class GapAnalysisReport(BaseModel):
    """Comprehensive match and missing-skill report printed before PDF build."""

    overall_match_score: float = Field(..., ge=0.0, le=100.0)
    required_coverage_pct: float = Field(..., ge=0.0, le=100.0)
    preferred_coverage_pct: float = Field(..., ge=0.0, le=100.0)
    matched_skills: list[MatchedSkill] = Field(default_factory=list)
    missing_skills: list[MissingSkill] = Field(default_factory=list)
    pillar_alignment: dict[str, float] = Field(default_factory=dict)
    seniority_fit: str = ""
    actionable_notes: list[str] = Field(default_factory=list)


class ScoredItem(BaseModel):
    """Relevance score record for an experience, project, or skill."""

    item_id: str
    item_type: Literal["experience", "project", "education", "certification"]
    title: str
    score: float
    matched_terms: list[str] = Field(default_factory=list)
    matched_pillars: list[str] = Field(default_factory=list)
    chosen_angle: str = "technical"
