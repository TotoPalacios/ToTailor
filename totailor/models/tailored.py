"""Pydantic schemas for the tailored 1-page CV with anti-hallucination & length guardrails."""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field, field_validator

from totailor.config import DEFAULT_LIMITS
from totailor.models.profile import MasterProfile, extract_numeric_tokens


def _sanitize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _truncate_clean(text: str, limit: int) -> str:
    clean = _sanitize_text(text)
    if len(clean) <= limit:
        return clean
    sliced = clean[: limit - 1]
    if " " in sliced:
        sliced = sliced.rsplit(" ", 1)[0]
    return sliced.rstrip(" ,;:-") + "…"


class TailoredBullet(BaseModel):
    """Single tailored bullet point strictly linked to a source achievement & variant."""

    achievement_id: str = Field(..., min_length=1, max_length=80)
    variant_angle: str = Field(..., min_length=1, max_length=40)
    text: str = Field(..., min_length=10, max_length=DEFAULT_LIMITS["max_bullet_chars"])
    relevance_score: float = Field(default=1.0, ge=0.0)

    @field_validator("text", mode="before")
    @classmethod
    def _clean_text(cls, value: Any) -> str:
        return _truncate_clean(str(value), DEFAULT_LIMITS["max_bullet_chars"])


class TailoredExperience(BaseModel):
    """Selected work experience block with reordered/tailored bullets."""

    source_id: str = Field(..., min_length=1, max_length=80)
    company: str = Field(..., min_length=1, max_length=100)
    role: str = Field(..., min_length=1, max_length=120)
    location: str = Field(default="", max_length=80)
    start_date: str = Field(..., min_length=2, max_length=30)
    end_date: str = Field(..., min_length=2, max_length=30)
    relevance_score: float = Field(default=0.0)
    bullets: list[TailoredBullet] = Field(
        default_factory=list,
        max_length=DEFAULT_LIMITS["max_bullets_per_experience"],
    )


class TailoredProject(BaseModel):
    """Selected project block."""

    source_id: str = Field(..., min_length=1, max_length=80)
    name: str = Field(..., min_length=1, max_length=120)
    role: str = Field(default="", max_length=100)
    date: str = Field(default="", max_length=30)
    url: str = Field(default="", max_length=200)
    technologies: list[str] = Field(default_factory=list, max_length=8)
    relevance_score: float = Field(default=0.0)
    bullets: list[TailoredBullet] = Field(
        default_factory=list,
        max_length=DEFAULT_LIMITS["max_project_bullets"],
    )


class TailoredSkillGroup(BaseModel):
    """Grouped skills for crisp scannable display."""

    category: str = Field(..., min_length=1, max_length=45)
    skills: list[str] = Field(
        default_factory=list,
        max_length=DEFAULT_LIMITS["max_skills_per_group"],
    )


class TailoredEducation(BaseModel):
    """Selected education record."""

    source_id: str = Field(..., min_length=1, max_length=80)
    institution: str = Field(..., min_length=1, max_length=120)
    degree: str = Field(..., min_length=1, max_length=120)
    field: str = Field(default="", max_length=120)
    graduation_date: str = Field(default="", max_length=30)
    gpa: str = Field(default="", max_length=20)
    honors: str = Field(default="", max_length=120)


class TailoredCertification(BaseModel):
    """Selected certification record."""

    source_id: str = Field(..., min_length=1, max_length=80)
    name: str = Field(..., min_length=1, max_length=120)
    issuer: str = Field(default="", max_length=100)
    date: str = Field(default="", max_length=30)


class GuardrailReport(BaseModel):
    """Audit result of anti-hallucination and length verification."""

    passed: bool
    violations: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    total_characters: int = 0
    bullet_count: int = 0
    verified_achievement_ids: list[str] = Field(default_factory=list)


class TailoredCV(BaseModel):
    """Validated, length-bounded 1-page CV payload ready for Jinja2 rendering."""

    target_company: str = Field(..., min_length=1, max_length=100)
    target_role: str = Field(..., min_length=1, max_length=120)
    headline: str = Field(..., min_length=3, max_length=DEFAULT_LIMITS["max_headline_chars"])
    professional_summary: str = Field(
        ...,
        min_length=20,
        max_length=DEFAULT_LIMITS["max_summary_chars"],
    )
    personal: dict[str, str] = Field(default_factory=dict)
    skill_groups: list[TailoredSkillGroup] = Field(
        default_factory=list,
        max_length=DEFAULT_LIMITS["max_skill_groups"],
    )
    experiences: list[TailoredExperience] = Field(
        default_factory=list,
        max_length=DEFAULT_LIMITS["max_experiences"],
    )
    projects: list[TailoredProject] = Field(
        default_factory=list,
        max_length=DEFAULT_LIMITS["max_projects"],
    )
    education: list[TailoredEducation] = Field(
        default_factory=list,
        max_length=DEFAULT_LIMITS["max_education"],
    )
    certifications: list[TailoredCertification] = Field(
        default_factory=list,
        max_length=DEFAULT_LIMITS["max_certifications"],
    )
    languages: list[str] = Field(default_factory=list, max_length=5)
    selected_pillars: list[str] = Field(default_factory=list)
    tailoring_mode: str = Field(default="deterministic")

    @field_validator("headline", mode="before")
    @classmethod
    def _bound_headline(cls, value: Any) -> str:
        return _truncate_clean(str(value), DEFAULT_LIMITS["max_headline_chars"])

    @field_validator("professional_summary", mode="before")
    @classmethod
    def _bound_summary(cls, value: Any) -> str:
        return _truncate_clean(str(value), DEFAULT_LIMITS["max_summary_chars"])

    def total_character_count(self) -> int:
        total = len(self.headline) + len(self.professional_summary)
        for exp in self.experiences:
            total += len(exp.role) + len(exp.company) + sum(len(b.text) for b in exp.bullets)
        for proj in self.projects:
            total += len(proj.name) + sum(len(b.text) for b in proj.bullets)
        for sg in self.skill_groups:
            total += len(sg.category) + sum(len(s) for s in sg.skills)
        return total

    def total_bullet_count(self) -> int:
        return sum(len(e.bullets) for e in self.experiences) + sum(
            len(p.bullets) for p in self.projects
        )


def verify_against_master(tailored: TailoredCV, master: MasterProfile) -> GuardrailReport:
    """Enforce strict anti-hallucination and length guardrails against MasterProfile."""
    violations: list[str] = []
    warnings: list[str] = []
    verified_ids: list[str] = []

    exp_map = {e.id: e for e in master.experiences}
    proj_map = {p.id: p for p in master.projects}
    edu_map = {e.id: e for e in master.education}
    cert_map = {c.id: c for c in master.certifications}
    verified_skills = master.verified_technologies_set()
    all_master_numbers = master.all_verified_numbers()

    # 1. Verify Personal Identity wasn't altered
    if tailored.personal.get("full_name", "") != master.personal.full_name:
        violations.append(
            f"Candidate name mismatch: '{tailored.personal.get('full_name')}' != '{master.personal.full_name}'"
        )

    # 2. Verify Summary numbers are grounded in master profile
    summary_nums = extract_numeric_tokens(tailored.professional_summary)
    ungrounded_summary_nums = summary_nums - all_master_numbers
    if ungrounded_summary_nums:
        violations.append(
            f"Summary contains ungrounded numeric claims not in master profile: {sorted(ungrounded_summary_nums)}"
        )

    # 3. Verify Experiences & Bullets
    for exp in tailored.experiences:
        src = exp_map.get(exp.source_id)
        if not src:
            violations.append(f"Fabricated experience source_id: '{exp.source_id}'")
            continue
        if exp.company != src.company or exp.role != src.role:
            violations.append(
                f"Experience metadata altered for '{exp.source_id}': "
                f"({exp.company} / {exp.role}) != ({src.company} / {src.role})"
            )
        if exp.start_date != src.start_date or exp.end_date != src.end_date:
            violations.append(
                f"Experience dates altered for '{exp.source_id}': "
                f"{exp.start_date}-{exp.end_date} != {src.start_date}-{src.end_date}"
            )

        ach_map = {a.id: a for a in src.achievements}
        for b in exp.bullets:
            ach = ach_map.get(b.achievement_id)
            if not ach:
                violations.append(
                    f"Bullet references unknown achievement_id '{b.achievement_id}' in '{exp.source_id}'"
                )
                continue
            variant = ach.get_variant(b.variant_angle)
            if not variant:
                violations.append(
                    f"Bullet references unknown variant_angle '{b.variant_angle}' in '{b.achievement_id}'"
                )
                continue

            # Numeric grounding: no invented metrics/percentages
            allowed_nums = ach.verified_numbers() | extract_numeric_tokens(src.start_date + " " + src.end_date)
            bullet_nums = extract_numeric_tokens(b.text)
            extra_nums = bullet_nums - allowed_nums
            if extra_nums:
                violations.append(
                    f"Bullet '{b.achievement_id}' introduced ungrounded numbers {sorted(extra_nums)}"
                )

            # Lexical overlap sanity check (prevent unrelated rewrite)
            src_words = set(re.findall(r"[a-z0-9]{3,}", variant.text.lower()))
            bul_words = set(re.findall(r"[a-z0-9]{3,}", b.text.lower()))
            overlap = len(src_words & bul_words) / max(1, min(len(src_words), len(bul_words)))
            if overlap < 0.35:
                violations.append(
                    f"Bullet '{b.achievement_id}' drifted too far from source variant (overlap={overlap:.2f})"
                )
            verified_ids.append(f"{b.achievement_id}:{b.variant_angle}")

    # 4. Verify Projects & Bullets
    for proj in tailored.projects:
        src_p = proj_map.get(proj.source_id)
        if not src_p:
            violations.append(f"Fabricated project source_id: '{proj.source_id}'")
            continue
        if proj.name != src_p.name:
            violations.append(f"Project name altered: '{proj.name}' != '{src_p.name}'")

        ach_map = {a.id: a for a in src_p.achievements}
        for b in proj.bullets:
            ach = ach_map.get(b.achievement_id)
            if not ach:
                violations.append(
                    f"Project bullet references unknown achievement_id '{b.achievement_id}' in '{proj.source_id}'"
                )
                continue
            variant = ach.get_variant(b.variant_angle)
            if not variant:
                violations.append(
                    f"Project bullet references unknown variant_angle '{b.variant_angle}'"
                )
                continue
            extra_nums = extract_numeric_tokens(b.text) - ach.verified_numbers()
            if extra_nums:
                violations.append(
                    f"Project bullet '{b.achievement_id}' introduced ungrounded numbers {sorted(extra_nums)}"
                )
            src_words = set(re.findall(r"[a-z0-9]{3,}", variant.text.lower()))
            bul_words = set(re.findall(r"[a-z0-9]{3,}", b.text.lower()))
            overlap = len(src_words & bul_words) / max(1, min(len(src_words), len(bul_words)))
            if overlap < 0.35:
                violations.append(
                    f"Project bullet '{b.achievement_id}' drifted too far from source variant (overlap={overlap:.2f})"
                )
            verified_ids.append(f"{b.achievement_id}:{b.variant_angle}")

    # 5. Verify Education & Certifications
    for edu in tailored.education:
        src_e = edu_map.get(edu.source_id)
        if not src_e or edu.institution != src_e.institution or edu.degree != src_e.degree:
            violations.append(f"Education record ungrounded or altered: '{edu.source_id}'")

    for cert in tailored.certifications:
        src_c = cert_map.get(cert.source_id)
        if not src_c or cert.name != src_c.name:
            violations.append(f"Certification record ungrounded or altered: '{cert.source_id}'")

    # 6. Verify Skills Grounding & Total Skill Cap
    total_skills = 0
    for sg in tailored.skill_groups:
        for skill in sg.skills:
            total_skills += 1
            if skill.strip().lower() not in verified_skills:
                violations.append(f"Skill '{skill}' does not exist in master profile")
    if total_skills > DEFAULT_LIMITS["max_total_skills"]:
        violations.append(
            f"Total skills ({total_skills}) exceeds 1-page guardrail ({DEFAULT_LIMITS['max_total_skills']})"
        )

    # 7. Advisory Density Warnings
    total_chars = tailored.total_character_count()
    if total_chars > 3200:
        warnings.append(f"High character density ({total_chars} chars); compaction recommended.")

    return GuardrailReport(
        passed=len(violations) == 0,
        violations=violations,
        warnings=warnings,
        total_characters=total_chars,
        bullet_count=tailored.total_bullet_count(),
        verified_achievement_ids=verified_ids,
    )
