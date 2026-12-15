"""Pydantic schemas for the decoupled Master Profile database."""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


def extract_numeric_tokens(text: str) -> set[str]:
    """Extract normalized numeric/metric tokens (percentages, numbers, currencies, multipliers)."""
    if not text:
        return set()
    matches = re.findall(r"(?<![A-Za-z0-9_])[$€£]?\d+(?:[.,]\d+)?[%xXkKmMbB+]?", text)
    normalized: set[str] = set()
    for m in matches:
        clean = m.strip().lower().replace(",", "")
        normalized.add(clean)
        # Also include bare digits so "40%" matches "40" if rephrased cleanly
        digits_only = re.sub(r"[^0-9.]", "", clean)
        if digits_only:
            normalized.add(digits_only)
    return normalized


class PersonalInfo(BaseModel):
    """Candidate identity and contact information."""

    first_name: str = Field(..., min_length=1, max_length=60)
    last_name: str = Field(..., min_length=1, max_length=60)
    headline: str = Field(..., min_length=3, max_length=120)
    email: str = Field(..., min_length=3, max_length=120)
    phone: str = Field(default="", max_length=40)
    location: str = Field(default="", max_length=80)
    linkedin: str = Field(default="", max_length=160)
    github: str = Field(default="", max_length=160)
    website: str = Field(default="", max_length=160)
    work_authorization: str = Field(default="", max_length=80)

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


class AchievementVariant(BaseModel):
    """Single framing variant of a verified accomplishment."""

    angle: str = Field(..., min_length=1, max_length=40)
    text: str = Field(..., min_length=10, max_length=450)


class Achievement(BaseModel):
    """Verified accomplishment with pillar tags and 2-3 framing variants."""

    id: str = Field(..., min_length=1, max_length=80)
    pillars: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    impact_score: float = Field(default=1.0, ge=0.1, le=5.0)
    variants: list[AchievementVariant] = Field(..., min_length=1)

    @field_validator("variants", mode="before")
    @classmethod
    def _coerce_variants(cls, value: Any) -> list[dict[str, str]]:
        if isinstance(value, dict):
            return [{"angle": str(k), "text": str(v)} for k, v in value.items()]
        return value

    @field_validator("pillars", "keywords", mode="before")
    @classmethod
    def _normalize_tags(cls, value: Any) -> list[str]:
        if not value:
            return []
        return [str(v).strip().lower() for v in value if str(v).strip()]

    def all_variant_texts(self) -> list[str]:
        return [v.text for v in self.variants]

    def get_variant(self, angle: str) -> AchievementVariant | None:
        angle_norm = angle.strip().lower()
        for v in self.variants:
            if v.angle.strip().lower() == angle_norm:
                return v
        return None

    def verified_numbers(self) -> set[str]:
        nums: set[str] = set()
        for v in self.variants:
            nums.update(extract_numeric_tokens(v.text))
        return nums


class SkillItem(BaseModel):
    """Skill entry tagged by thematic pillar and aliases."""

    name: str = Field(..., min_length=1, max_length=60)
    category: str = Field(default="Core", max_length=50)
    pillars: list[str] = Field(default_factory=list)
    proficiency: str = Field(default="proficient", max_length=30)
    aliases: list[str] = Field(default_factory=list)

    @field_validator("pillars", "aliases", mode="before")
    @classmethod
    def _normalize_list(cls, value: Any) -> list[str]:
        if not value:
            return []
        return [str(v).strip().lower() for v in value if str(v).strip()]

    def match_terms(self) -> set[str]:
        terms = {self.name.strip().lower()}
        terms.update(self.aliases)
        return terms


class ExperienceItem(BaseModel):
    """Work history role with unfiltered achievements."""

    id: str = Field(..., min_length=1, max_length=80)
    company: str = Field(..., min_length=1, max_length=100)
    role: str = Field(..., min_length=1, max_length=120)
    location: str = Field(default="", max_length=80)
    start_date: str = Field(..., min_length=2, max_length=30)
    end_date: str = Field(..., min_length=2, max_length=30)
    pillars: list[str] = Field(default_factory=list)
    seniority_level: str = Field(default="mid", max_length=30)
    technologies: list[str] = Field(default_factory=list)
    summary: str = Field(default="", max_length=400)
    achievements: list[Achievement] = Field(default_factory=list)

    @field_validator("pillars", mode="before")
    @classmethod
    def _normalize_pillars(cls, value: Any) -> list[str]:
        if not value:
            return []
        return [str(v).strip().lower() for v in value if str(v).strip()]


class ProjectItem(BaseModel):
    """Technical or strategic project with pillar tags and achievement variants."""

    id: str = Field(..., min_length=1, max_length=80)
    name: str = Field(..., min_length=1, max_length=120)
    role: str = Field(default="Lead Builder", max_length=100)
    date: str = Field(default="", max_length=30)
    url: str = Field(default="", max_length=200)
    pillars: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    summary: str = Field(default="", max_length=350)
    achievements: list[Achievement] = Field(default_factory=list)

    @field_validator("pillars", mode="before")
    @classmethod
    def _normalize_pillars(cls, value: Any) -> list[str]:
        if not value:
            return []
        return [str(v).strip().lower() for v in value if str(v).strip()]


class EducationItem(BaseModel):
    """Academic credential."""

    id: str = Field(..., min_length=1, max_length=80)
    institution: str = Field(..., min_length=1, max_length=120)
    degree: str = Field(..., min_length=1, max_length=120)
    field: str = Field(default="", max_length=120)
    location: str = Field(default="", max_length=80)
    graduation_date: str = Field(default="", max_length=30)
    gpa: str = Field(default="", max_length=20)
    honors: str = Field(default="", max_length=120)
    pillars: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)

    @field_validator("pillars", mode="before")
    @classmethod
    def _normalize_pillars(cls, value: Any) -> list[str]:
        if not value:
            return []
        return [str(v).strip().lower() for v in value if str(v).strip()]


class CertificationItem(BaseModel):
    """Professional certification or license."""

    id: str = Field(..., min_length=1, max_length=80)
    name: str = Field(..., min_length=1, max_length=120)
    issuer: str = Field(default="", max_length=100)
    date: str = Field(default="", max_length=30)
    pillars: list[str] = Field(default_factory=list)

    @field_validator("pillars", mode="before")
    @classmethod
    def _normalize_pillars(cls, value: Any) -> list[str]:
        if not value:
            return []
        return [str(v).strip().lower() for v in value if str(v).strip()]


class MasterProfile(BaseModel):
    """Root decoupled Master Profile database schema."""

    schema_version: str = Field(default="1.0")
    personal: PersonalInfo
    summary_angles: dict[str, str] = Field(default_factory=dict)
    pillars: list[str] = Field(default_factory=list)
    skills: list[SkillItem] = Field(default_factory=list)
    experiences: list[ExperienceItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    certifications: list[CertificationItem] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_unique_ids(self) -> "MasterProfile":
        seen_ach: set[str] = set()
        for exp in self.experiences:
            for ach in exp.achievements:
                if ach.id in seen_ach:
                    raise ValueError(f"Duplicate achievement id detected: {ach.id}")
                seen_ach.add(ach.id)
        for proj in self.projects:
            for ach in proj.achievements:
                if ach.id in seen_ach:
                    raise ValueError(f"Duplicate achievement id detected: {ach.id}")
                seen_ach.add(ach.id)
        return self

    def all_verified_numbers(self) -> set[str]:
        nums: set[str] = set()
        for text in self.summary_angles.values():
            nums.update(extract_numeric_tokens(text))
        for exp in self.experiences:
            nums.update(extract_numeric_tokens(exp.summary))
            nums.update(extract_numeric_tokens(exp.start_date))
            nums.update(extract_numeric_tokens(exp.end_date))
            for ach in exp.achievements:
                nums.update(ach.verified_numbers())
        for proj in self.projects:
            nums.update(extract_numeric_tokens(proj.summary))
            for ach in proj.achievements:
                nums.update(ach.verified_numbers())
        for edu in self.education:
            nums.update(extract_numeric_tokens(edu.gpa))
            nums.update(extract_numeric_tokens(edu.graduation_date))
        return nums

    def verified_skill_lookup(self) -> dict[str, SkillItem]:
        lookup: dict[str, SkillItem] = {}
        for s in self.skills:
            for term in s.match_terms():
                lookup[term] = s
        return lookup

    def verified_technologies_set(self) -> set[str]:
        techs: set[str] = set()
        for s in self.skills:
            techs.add(s.name.strip().lower())
            techs.update(s.aliases)
        for exp in self.experiences:
            techs.update(t.strip().lower() for t in exp.technologies)
        for proj in self.projects:
            techs.update(t.strip().lower() for t in proj.technologies)
        return techs
