"""Controlled CV tailoring engine with Pydantic anti-hallucination & 1-page compaction."""

from __future__ import annotations

import json

from totailor.config import DEFAULT_LIMITS
from totailor.engine.llm_client import LLMClient
from totailor.engine.prompts import TAILOR_CV_SYSTEM_PROMPT
from totailor.engine.scorer import score_profile
from totailor.models.job import JobAnalysis, ScoredItem
from totailor.models.profile import MasterProfile, SkillItem
from totailor.models.tailored import (
    GuardrailReport,
    TailoredBullet,
    TailoredCertification,
    TailoredCV,
    TailoredEducation,
    TailoredExperience,
    TailoredProject,
    TailoredSkillGroup,
    verify_against_master,
)


def _select_skill_groups(job: JobAnalysis, profile: MasterProfile) -> list[TailoredSkillGroup]:
    """Select and order up to 24 verified skills prioritized by JD relevance."""
    req_terms = {s.lower() for s in job.required_skills}
    pref_terms = {s.lower() for s in job.preferred_skills}

    def skill_priority(skill: SkillItem) -> float:
        terms = skill.match_terms()
        score = 0.0
        if terms & req_terms or any(any(t in r or r in t for r in req_terms) for t in terms if len(t) >= 3):
            score += 10.0
        if terms & pref_terms or any(any(t in p or p in t for p in pref_terms) for t in terms if len(t) >= 3):
            score += 5.0
        score += sum(job.pillar_weights.get(p, 0.0) for p in skill.pillars) * 2.0
        if skill.proficiency.lower() == "expert":
            score += 1.0
        return score

    ranked_skills = sorted(profile.skills, key=skill_priority, reverse=True)
    selected = ranked_skills[: DEFAULT_LIMITS["max_total_skills"]]

    grouped: dict[str, list[str]] = {}
    for s in selected:
        cat = s.category or "Core"
        grouped.setdefault(cat, [])
        if len(grouped[cat]) < DEFAULT_LIMITS["max_skills_per_group"]:
            grouped[cat].append(s.name)

    groups = [
        TailoredSkillGroup(category=cat, skills=skills)
        for cat, skills in list(grouped.items())[: DEFAULT_LIMITS["max_skill_groups"]]
        if skills
    ]
    return groups


def _build_tailored_headline(job: JobAnalysis, profile: MasterProfile) -> str:
    """Craft a crisp, grounded headline aligned with the target role."""
    base_role = job.role_title.strip()
    top_pillars = [
        p.title() for p, _ in sorted(job.pillar_weights.items(), key=lambda kv: kv[1], reverse=True)[:2]
    ]
    suffix = " & ".join(top_pillars) if top_pillars else "Systems & Operations"
    if len(base_role) <= 58:
        candidate = f"{base_role}  |  {suffix}"
    else:
        candidate = base_role
    if len(candidate) > DEFAULT_LIMITS["max_headline_chars"]:
        return profile.personal.headline[: DEFAULT_LIMITS["max_headline_chars"]]
    return candidate


def _build_tailored_summary(job: JobAnalysis, profile: MasterProfile) -> str:
    """Select the best verified summary angle without introducing ungrounded numbers."""
    angle = job.preferred_angle.lower()
    angle_aliases = {
        "financial": "finance",
        "leadership": "business",
        "operations": "business",
    }
    candidates = [angle]
    if angle in angle_aliases:
        candidates.append(angle_aliases[angle])
    for key in candidates:
        if key in profile.summary_angles:
            return profile.summary_angles[key].strip()
    for fallback_key in ("technical", "business", "finance", "default"):
        if fallback_key in profile.summary_angles:
            return profile.summary_angles[fallback_key].strip()
    if profile.summary_angles:
        return next(iter(profile.summary_angles.values())).strip()
    return f"{profile.personal.headline} delivering measurable impact across {', '.join(profile.pillars[:3])}."


def _build_deterministic_tailored_cv(
    job: JobAnalysis,
    profile: MasterProfile,
    scored_items: list[ScoredItem],
    ranked_achievements: dict,
) -> TailoredCV:
    exp_scores = {s.item_id: s.score for s in scored_items if s.item_type == "experience"}
    proj_scores = {s.item_id: s.score for s in scored_items if s.item_type == "project"}
    cert_scores = {s.item_id: s.score for s in scored_items if s.item_type == "certification"}

    exp_map = {e.id: e for e in profile.experiences}
    proj_map = {p.id: p for p in profile.projects}

    # Keep top-scoring experiences, then sort chronologically (most recent first)
    top_exp_ids = sorted(exp_scores.keys(), key=lambda eid: exp_scores[eid], reverse=True)[
        : DEFAULT_LIMITS["max_experiences"]
    ]
    profile_order = {e.id: idx for idx, e in enumerate(profile.experiences)}
    top_exp_ids.sort(key=lambda eid: profile_order.get(eid, 999))

    tailored_exps: list[TailoredExperience] = []
    for idx, eid in enumerate(top_exp_ids):
        src = exp_map[eid]
        # Give recent/top roles up to 3-4 bullets, older roles 2 bullets to preserve 1-page breathing room
        bullet_cap = 4 if idx == 0 else (3 if idx == 1 else 2)
        ach_list = ranked_achievements.get(eid, [])[:bullet_cap]
        bullets = [
            TailoredBullet(
                achievement_id=ach.id,
                variant_angle=var.angle,
                text=var.text,
                relevance_score=score,
            )
            for score, ach, var in ach_list
        ]
        tailored_exps.append(
            TailoredExperience(
                source_id=src.id,
                company=src.company,
                role=src.role,
                location=src.location,
                start_date=src.start_date,
                end_date=src.end_date,
                relevance_score=exp_scores[eid],
                bullets=bullets,
            )
        )

    top_proj_ids = sorted(proj_scores.keys(), key=lambda pid: proj_scores[pid], reverse=True)[
        : DEFAULT_LIMITS["max_projects"]
    ]
    tailored_projs: list[TailoredProject] = []
    for pid in top_proj_ids:
        src_p = proj_map[pid]
        ach_list = ranked_achievements.get(pid, [])[:1]
        bullets = [
            TailoredBullet(
                achievement_id=ach.id,
                variant_angle=var.angle,
                text=var.text,
                relevance_score=score,
            )
            for score, ach, var in ach_list
        ]
        tailored_projs.append(
            TailoredProject(
                source_id=src_p.id,
                name=src_p.name,
                role=src_p.role,
                date=src_p.date,
                url=src_p.url,
                technologies=src_p.technologies[:6],
                relevance_score=proj_scores[pid],
                bullets=bullets,
            )
        )

    tailored_edu = [
        TailoredEducation(
            source_id=e.id,
            institution=e.institution,
            degree=e.degree,
            field=e.field,
            graduation_date=e.graduation_date,
            gpa=e.gpa,
            honors=e.honors,
        )
        for e in profile.education[: DEFAULT_LIMITS["max_education"]]
    ]

    sorted_certs = sorted(
        profile.certifications, key=lambda c: cert_scores.get(c.id, 0.0), reverse=True
    )[: DEFAULT_LIMITS["max_certifications"]]
    tailored_certs = [
        TailoredCertification(
            source_id=c.id,
            name=c.name,
            issuer=c.issuer,
            date=c.date,
        )
        for c in sorted_certs
    ]

    personal_dict = {
        "full_name": profile.personal.full_name,
        "first_name": profile.personal.first_name,
        "last_name": profile.personal.last_name,
        "email": profile.personal.email,
        "phone": profile.personal.phone,
        "location": profile.personal.location,
        "linkedin": profile.personal.linkedin,
        "github": profile.personal.github,
        "website": profile.personal.website,
        "work_authorization": profile.personal.work_authorization,
    }

    top_pillars = [
        p for p, _ in sorted(job.pillar_weights.items(), key=lambda kv: kv[1], reverse=True)[:4]
    ]

    return TailoredCV(
        target_company=job.company,
        target_role=job.role_title,
        headline=_build_tailored_headline(job, profile),
        professional_summary=_build_tailored_summary(job, profile),
        personal=personal_dict,
        skill_groups=_select_skill_groups(job, profile),
        experiences=tailored_exps,
        projects=tailored_projs,
        education=tailored_edu,
        certifications=tailored_certs,
        languages=profile.languages[:4],
        selected_pillars=top_pillars,
        tailoring_mode="deterministic",
    )


def tailor_cv(
    job: JobAnalysis,
    profile: MasterProfile,
    use_llm: bool = True,
) -> tuple[TailoredCV, GuardrailReport, list[ScoredItem]]:
    """Produce a validated, 1-page-bounded TailoredCV with strict anti-hallucination checks."""
    scored_items, ranked_achievements = score_profile(job, profile)
    baseline_cv = _build_deterministic_tailored_cv(job, profile, scored_items, ranked_achievements)

    if use_llm:
        client = LLMClient()
        if client.is_available():
            try:
                user_prompt = (
                    f"Target Job Analysis:\n{job.model_dump_json(indent=2)}\n\n"
                    f"Candidate Master Profile (verified source of truth):\n"
                    f"{profile.model_dump_json(indent=2)}\n\n"
                    f"Deterministic Baseline Selection (refine summary & bullet alignment cleanly without violating guardrails):\n"
                    f"{baseline_cv.model_dump_json(indent=2)}"
                )
                llm_cv = client.generate_structured(TAILOR_CV_SYSTEM_PROMPT, user_prompt, TailoredCV)
                if llm_cv is not None:
                    # Restore exact personal contact info & target metadata
                    llm_cv.personal = baseline_cv.personal
                    llm_cv.target_company = job.company
                    llm_cv.target_role = job.role_title
                    llm_cv.tailoring_mode = "llm"
                    report = verify_against_master(llm_cv, profile)
                    if report.passed:
                        return llm_cv, report, scored_items
            except Exception:
                pass

    report = verify_against_master(baseline_cv, profile)
    if not report.passed:
        raise ValueError(f"Baseline CV failed guardrail check: {report.violations}")
    return baseline_cv, report, scored_items


def compact_cv_for_single_page(cv: TailoredCV, step: int = 1) -> TailoredCV:
    """Progressively trim lowest-relevance bullets/sections if rendered PDF exceeds 1 page."""
    data = json.loads(cv.model_dump_json())
    compacted = TailoredCV.model_validate(data)

    if step == 1:
        # Trim extra bullets from older roles (keep >= 2 on recent, >= 1 on older)
        for idx, exp in enumerate(compacted.experiences):
            cap = 3 if idx == 0 else (2 if idx == 1 else 1)
            if len(exp.bullets) > cap:
                exp.bullets = exp.bullets[:cap]
    elif step == 2:
        # Keep max 3 experiences and 2 projects
        compacted.experiences = compacted.experiences[:3]
        for idx, exp in enumerate(compacted.experiences):
            cap = 3 if idx == 0 else 2
            exp.bullets = exp.bullets[:cap]
        compacted.projects = compacted.projects[:2]
    elif step >= 3:
        # Tightest fit: max 3 experiences (2 bullets each), 1 project, max 2 certs
        compacted.experiences = compacted.experiences[:3]
        for exp in compacted.experiences:
            exp.bullets = exp.bullets[:2]
        compacted.projects = compacted.projects[:1]
        compacted.certifications = compacted.certifications[:2]

    return compacted
