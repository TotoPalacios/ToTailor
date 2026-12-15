"""Relevance scoring across pillars, skills, and achievement variants."""

from __future__ import annotations

import re

from totailor.models.job import JobAnalysis, ScoredItem
from totailor.models.profile import Achievement, AchievementVariant, MasterProfile


def _keyword_hits(text: str, terms: list[str]) -> list[str]:
    lower = text.lower()
    hits: list[str] = []
    for term in terms:
        t = term.strip().lower()
        if not t:
            continue
        if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", lower):
            hits.append(term)
    return hits


def select_best_variant(
    achievement: Achievement,
    job: JobAnalysis,
) -> tuple[AchievementVariant, float]:
    """Choose the framing variant best aligned with the job's focus and angle."""
    all_terms = job.required_skills + job.preferred_skills + job.core_keywords
    best_variant = achievement.variants[0]
    best_score = -1.0

    preferred = job.preferred_angle.lower()
    for variant in achievement.variants:
        angle = variant.angle.lower()
        angle_bonus = 2.0 if angle == preferred else (1.0 if preferred in angle or angle in preferred else 0.0)
        # Business/financial & leadership affinity
        if preferred == "leadership" and angle in ("leadership", "business"):
            angle_bonus = max(angle_bonus, 1.5)
        if preferred == "financial" and angle in ("financial", "business"):
            angle_bonus = max(angle_bonus, 1.5)

        kw_hits = len(_keyword_hits(variant.text, all_terms))
        score = angle_bonus + kw_hits * 1.4
        if score > best_score:
            best_score = score
            best_variant = variant

    return best_variant, best_score


def score_achievement(
    achievement: Achievement,
    job: JobAnalysis,
) -> tuple[float, AchievementVariant]:
    """Score a single achievement by pillar weights, keyword overlap, and impact score."""
    pillar_score = sum(job.pillar_weights.get(p, 0.1) for p in achievement.pillars) * 2.5
    best_variant, var_score = select_best_variant(achievement, job)
    all_terms = job.required_skills + job.preferred_skills + job.core_keywords
    kw_blob = " ".join(achievement.keywords) + " " + best_variant.text
    kw_hits = len(_keyword_hits(kw_blob, all_terms))
    total = pillar_score + var_score + kw_hits * 1.2 + achievement.impact_score * 0.9
    return round(total, 3), best_variant


def score_profile(
    job: JobAnalysis,
    profile: MasterProfile,
) -> tuple[list[ScoredItem], dict[str, list[tuple[float, Achievement, AchievementVariant]]]]:
    """Rank experiences, projects, education, and certifications for the target job."""
    scored_items: list[ScoredItem] = []
    ranked_achievements: dict[str, list[tuple[float, Achievement, AchievementVariant]]] = {}
    all_terms = job.required_skills + job.preferred_skills + job.core_keywords

    # Experiences
    for idx, exp in enumerate(profile.experiences):
        pillar_score = sum(job.pillar_weights.get(p, 0.05) for p in exp.pillars) * 3.0
        matched_pillars = [p for p in exp.pillars if p in job.pillar_weights]
        tech_hits = _keyword_hits(" ".join(exp.technologies) + " " + exp.role + " " + exp.summary, all_terms)

        ach_tuples: list[tuple[float, Achievement, AchievementVariant]] = []
        for ach in exp.achievements:
            a_score, best_var = score_achievement(ach, job)
            ach_tuples.append((a_score, ach, best_var))
        ach_tuples.sort(key=lambda x: x[0], reverse=True)
        ranked_achievements[exp.id] = ach_tuples

        top_ach_sum = sum(x[0] for x in ach_tuples[:3])
        recency_bonus = max(0.0, 2.0 - idx * 0.45)
        if exp.end_date.lower() in ("present", "current"):
            recency_bonus += 1.2

        total_score = round(pillar_score + len(tech_hits) * 1.4 + top_ach_sum * 0.45 + recency_bonus, 2)
        scored_items.append(
            ScoredItem(
                item_id=exp.id,
                item_type="experience",
                title=f"{exp.role} @ {exp.company}",
                score=total_score,
                matched_terms=tech_hits,
                matched_pillars=matched_pillars,
                chosen_angle=ach_tuples[0][2].angle if ach_tuples else job.preferred_angle,
            )
        )

    # Projects
    for proj in profile.projects:
        pillar_score = sum(job.pillar_weights.get(p, 0.05) for p in proj.pillars) * 2.5
        matched_pillars = [p for p in proj.pillars if p in job.pillar_weights]
        tech_hits = _keyword_hits(" ".join(proj.technologies) + " " + proj.summary + " " + proj.name, all_terms)

        ach_tuples = []
        for ach in proj.achievements:
            a_score, best_var = score_achievement(ach, job)
            ach_tuples.append((a_score, ach, best_var))
        ach_tuples.sort(key=lambda x: x[0], reverse=True)
        ranked_achievements[proj.id] = ach_tuples

        top_ach_sum = sum(x[0] for x in ach_tuples[:2])
        total_score = round(pillar_score + len(tech_hits) * 1.6 + top_ach_sum * 0.5, 2)
        scored_items.append(
            ScoredItem(
                item_id=proj.id,
                item_type="project",
                title=proj.name,
                score=total_score,
                matched_terms=tech_hits,
                matched_pillars=matched_pillars,
                chosen_angle=ach_tuples[0][2].angle if ach_tuples else job.preferred_angle,
            )
        )

    # Certifications
    for cert in profile.certifications:
        pillar_score = sum(job.pillar_weights.get(p, 0.05) for p in cert.pillars) * 2.0
        hits = _keyword_hits(cert.name + " " + cert.issuer, all_terms)
        scored_items.append(
            ScoredItem(
                item_id=cert.id,
                item_type="certification",
                title=cert.name,
                score=round(pillar_score + len(hits) * 2.0, 2),
                matched_terms=hits,
                matched_pillars=[p for p in cert.pillars if p in job.pillar_weights],
            )
        )

    return scored_items, ranked_achievements
