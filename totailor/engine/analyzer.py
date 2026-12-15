"""Job description parser and Gap Analysis Detector."""

from __future__ import annotations

import re

from totailor.engine.llm_client import LLMClient
from totailor.engine.prompts import JOB_ANALYSIS_SYSTEM_PROMPT
from totailor.models.job import (
    GapAnalysisReport,
    JobAnalysis,
    JobInput,
    MatchedSkill,
    MissingSkill,
)
from totailor.models.profile import MasterProfile

# Curated cross-domain skill & keyword vocabulary for deterministic extraction
KNOWN_SKILL_PATTERNS: list[tuple[str, str]] = [
    ("Python", r"\bpython\b"),
    ("SQL", r"\bsql\b"),
    ("PostgreSQL", r"\bpostgres(?:ql)?\b"),
    ("Snowflake", r"\bsnowflake\b"),
    ("Apache Airflow", r"\b(?:apache\s+)?airflow\b"),
    ("dbt", r"\bdbt\b"),
    ("FastAPI", r"\bfastapi\b"),
    ("Docker", r"\bdocker\b"),
    ("Kubernetes", r"\bkubernetes|\bk8s\b"),
    ("Kafka", r"\bkafka\b"),
    ("Terraform", r"\bterraform\b"),
    ("AWS", r"\baws\b|\bamazon web services\b"),
    ("AWS Lambda", r"\blambda\b"),
    ("GCP", r"\bgcp\b|\bgoogle cloud\b"),
    ("BigQuery", r"\bbigquery\b"),
    ("Spark", r"\b(?:py)?spark\b"),
    ("DuckDB", r"\bduckdb\b"),
    ("Pydantic", r"\bpydantic\b"),
    ("Pandas", r"\bpandas\b"),
    ("GitHub Actions", r"\bgithub actions\b"),
    ("CI/CD", r"\bci/cd\b|\bcicd\b"),
    ("Looker", r"\blooker\b"),
    ("Tableau", r"\btableau\b"),
    ("Power BI", r"\bpower\s*bi\b"),
    ("NetSuite", r"\bnetsuite\b"),
    ("Stripe", r"\bstripe\b"),
    ("Payment Rails", r"\bpayment\s+rails\b|\bach\b|\bsepa\b"),
    ("Financial Reconciliation", r"\b(?:financial|ledger|payment)\s+reconciliation\b|\breconciliation\b"),
    ("Month-End Close", r"\bmonth-end\s+close\b|\bfinancial\s+close\b"),
    ("SOX & Audit Compliance", r"\bsox\b|\baudit\s+compliance\b|\baudit\s+lineage\b"),
    ("FP&A & Unit Economics", r"\bfp&a\b|\bunit\s+economics\b|\bfinancial\s+modeling\b"),
    ("FX & Treasury", r"\bfx\b|\btreasury\b|\bmulti-currency\b"),
    ("SLA & Incident Management", r"\bsla\b|\bincident\s+management\b|\brunbooks?\b"),
    ("Vendor & Procurement Ops", r"\bvendor\b|\bprocurement\b"),
    ("Cross-Functional Leadership", r"\bcross-functional\b|\bstakeholder\b|\bmentor(?:ing)?\b"),
    ("Anomaly Detection", r"\banomaly\s+detection\b"),
    ("REST APIs", r"\brest\s*apis?\b|\bmicroservices?\b"),
    ("React", r"\breact\b"),
    ("TypeScript", r"\btypescript\b"),
]

PILLAR_KEYWORDS: dict[str, list[str]] = {
    "data": ["data", "sql", "snowflake", "dbt", "analytics", "warehouse", "pipeline", "etl", "bi", "looker"],
    "automation": ["automation", "automate", "airflow", "ci/cd", "fastapi", "lambda", "workflow", "orchestration", "script"],
    "finance": ["finance", "financial", "reconciliation", "ledger", "revenue", "fp&a", "treasury", "fx", "stripe", "sox", "audit", "close", "finops"],
    "operations": ["operations", "ops", "sla", "incident", "vendor", "procurement", "logistics", "throughput", "runbook"],
    "management": ["lead", "head", "manage", "mentor", "cross-functional", "stakeholder", "executive", "cfo", "strategy", "team"],
}


def _extract_company_and_role(raw_text: str) -> tuple[str, str]:
    company = ""
    role = ""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]

    for ln in lines[:12]:
        m_comp = re.match(r"^(?:company|organization|employer)\s*[:\-]\s*(.+)$", ln, re.I)
        if m_comp and not company:
            company = m_comp.group(1).strip()
        m_role = re.match(r"^(?:role|title|position|job\s*title)\s*[:\-]\s*(.+)$", ln, re.I)
        if m_role and not role:
            role = m_role.group(1).strip()

    if not company:
        at_match = re.search(
            r"(?:at|join)\s+([A-Z][A-Za-z0-9&.\- ]{1,38})(?:\s+is\s+|\s+as\s+|,|\.)",
            raw_text[:700],
        )
        if at_match:
            company = at_match.group(1).strip()
        elif lines and len(lines[0].split()) <= 5 and not re.search(r"(engineer|manager|lead|analyst|head)", lines[0], re.I):
            company = lines[0]
        else:
            company = "TargetCompany"

    if not role:
        for ln in lines[:6]:
            if re.search(
                r"\b(engineer|architect|lead|head|director|manager|specialist|analyst|scientist|developer)\b",
                ln,
                re.I,
            ) and len(ln) <= 90:
                role = re.sub(r"^(?:about\s+the\s+role[:\s]*)", "", ln, flags=re.I).strip(" -–:|")
                break
    if not role:
        role = "Target Role"

    return company[:100], role[:120]


def _detect_seniority(raw_text: str, role_title: str) -> str:
    combined = f"{role_title}\n{raw_text[:800]}".lower()
    if re.search(r"\b(vp|vice president|chief|cfo|cto|coo|executive)\b", combined):
        return "executive"
    if re.search(r"\b(head of|director|principal)\b", combined):
        return "lead"
    if re.search(r"\bstaff\b", combined):
        return "staff"
    if re.search(r"\b(lead|manager)\b", combined):
        return "lead"
    if re.search(r"\b(senior|sr\.?)\b", combined):
        return "senior"
    if re.search(r"\b(junior|jr\.?|entry|intern|associate)\b", combined):
        return "entry"
    return "mid"


def _split_sections(raw_text: str) -> tuple[str, str]:
    """Split text into required vs preferred sections when headers exist."""
    pref_match = re.search(
        r"(?:preferred\s+qualifications|nice\s+to\s+have|bonus\s+points|preferred\s+skills)",
        raw_text,
        re.I,
    )
    if pref_match:
        return raw_text[: pref_match.start()], raw_text[pref_match.start() :]
    return raw_text, ""


def _extract_skills(text_chunk: str, profile: MasterProfile) -> list[str]:
    found: list[str] = []
    seen_lower: set[str] = set()
    lower = text_chunk.lower()

    for label, pattern in KNOWN_SKILL_PATTERNS:
        if re.search(pattern, lower):
            if label.lower() not in seen_lower:
                found.append(label)
                seen_lower.add(label.lower())

    # Also check all profile skills & aliases dynamically so user-specific domains match too
    for skill in profile.skills:
        for term in skill.match_terms():
            if len(term) >= 2 and re.search(rf"(?<!\w){re.escape(term)}(?!\w)", lower):
                if skill.name.lower() not in seen_lower:
                    found.append(skill.name)
                    seen_lower.add(skill.name.lower())
                break
    return found


def analyze_job_deterministic(job_input: JobInput, profile: MasterProfile) -> JobAnalysis:
    """Fast, offline deterministic job parser & pillar scorer."""
    text = job_input.raw_text
    company, role_title = _extract_company_and_role(text)
    seniority = _detect_seniority(text, role_title)
    req_chunk, pref_chunk = _split_sections(text)

    required_skills = _extract_skills(req_chunk, profile)
    preferred_raw = _extract_skills(pref_chunk, profile) if pref_chunk else []
    req_lower = {s.lower() for s in required_skills}
    preferred_skills = [s for s in preferred_raw if s.lower() not in req_lower]

    lower = text.lower()
    pillar_scores: dict[str, float] = {}
    all_pillars = set(PILLAR_KEYWORDS.keys()) | {p.lower() for p in profile.pillars}
    for pillar in sorted(all_pillars):
        kws = PILLAR_KEYWORDS.get(pillar, [pillar])
        hits = sum(len(re.findall(rf"\b{re.escape(k)}\b", lower)) for k in kws)
        if hits > 0:
            pillar_scores[pillar] = float(hits)

    max_hit = max(pillar_scores.values(), default=1.0)
    pillar_weights = {
        k: round(min(1.0, max(0.15, v / max_hit)), 2) for k, v in pillar_scores.items()
    }
    if not pillar_weights:
        pillar_weights = {p: 0.5 for p in (profile.pillars[:3] or ["data", "automation"])}

    # Determine preferred framing angle
    fin_w = pillar_weights.get("finance", 0.0)
    mgmt_w = pillar_weights.get("management", 0.0)
    tech_w = pillar_weights.get("data", 0.0) + pillar_weights.get("automation", 0.0)
    role_lower = role_title.lower()
    is_exec_or_head = bool(re.search(r"\b(head|director|vp|chief|cfo|coo|cto)\b", role_lower))
    is_eng_title = bool(re.search(r"\b(engineer|architect|developer|programmer)\b", role_lower))

    if is_exec_or_head or (mgmt_w >= 0.85 and not is_eng_title):
        preferred_angle = "financial" if fin_w >= 0.75 else "leadership"
    elif fin_w > tech_w * 0.85 and not is_eng_title:
        preferred_angle = "financial"
    elif is_eng_title or tech_w >= fin_w:
        preferred_angle = "technical"
    elif pillar_weights.get("operations", 0.0) > 0.75:
        preferred_angle = "business"
    else:
        preferred_angle = "technical"

    top_pillars = sorted(pillar_weights, key=lambda k: pillar_weights[k], reverse=True)[:3]
    role_focus = (
        f"{seniority.title()}-level {' & '.join(top_pillars)} role emphasizing "
        + ", ".join(required_skills[:5])
        if required_skills
        else f"{seniority.title()}-level role focused on {', '.join(top_pillars)}"
    )

    responsibilities = [
        ln.lstrip("-•* ").strip()
        for ln in text.splitlines()
        if ln.strip().startswith(("-", "•", "*")) and len(ln.strip()) > 20
    ][:6]

    core_keywords = list(dict.fromkeys(required_skills + preferred_skills + top_pillars))[:18]

    return JobAnalysis(
        company=company,
        role_title=role_title,
        seniority_level=seniority,  # type: ignore[arg-type]
        role_focus=role_focus[:260],
        preferred_angle=preferred_angle,
        pillar_weights=pillar_weights,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        core_keywords=core_keywords,
        responsibilities=responsibilities,
        analysis_mode="deterministic",
    )


def analyze_job(
    job_input: JobInput,
    profile: MasterProfile,
    use_llm: bool = True,
) -> JobAnalysis:
    """Analyze a job description using LLM Structured Outputs when available, else offline."""
    if use_llm:
        client = LLMClient()
        if client.is_available():
            try:
                user_prompt = (
                    f"Candidate known pillars: {profile.pillars}\n\n"
                    f"Job Description:\n{job_input.raw_text[:12000]}"
                )
                result = client.generate_structured(
                    JOB_ANALYSIS_SYSTEM_PROMPT, user_prompt, JobAnalysis
                )
                if result is not None:
                    result.analysis_mode = "llm"
                    return result
            except Exception:
                pass
    return analyze_job_deterministic(job_input, profile)


def _find_skill_in_profile(term: str, profile: MasterProfile) -> tuple[str | None, list[str]]:
    """Return (matched_profile_skill_name, evidence_sources) if present in MasterProfile."""
    t_lower = term.strip().lower()
    evidence: list[str] = []

    # Direct or alias match in profile.skills
    for s in profile.skills:
        terms = s.match_terms()
        if t_lower in terms or any(
            (len(x) >= 3 and (x in t_lower or t_lower in x)) for x in terms
        ):
            evidence.append(f"Skills ({s.category})")
            # Also collect experience/project evidence
            for exp in profile.experiences:
                blob = " ".join(
                    exp.technologies + [a_v.text for a in exp.achievements for a_v in a.variants]
                ).lower()
                if any(re.search(rf"(?<!\w){re.escape(x)}(?!\w)", blob) for x in terms):
                    evidence.append(f"{exp.company} ({exp.role})")
            for proj in profile.projects:
                blob = " ".join(
                    proj.technologies + [a_v.text for a in proj.achievements for a_v in a.variants]
                ).lower()
                if any(re.search(rf"(?<!\w){re.escape(x)}(?!\w)", blob) for x in terms):
                    evidence.append(f"Project: {proj.name}")
            return s.name, list(dict.fromkeys(evidence))

    # Fallback check across experiences/projects technologies & achievements
    term_tokens = [tok[:6] for tok in re.findall(r"[a-z0-9]+", t_lower) if len(tok) >= 4]
    for exp in profile.experiences:
        blob = " ".join(
            exp.technologies
            + [kw for a in exp.achievements for kw in a.keywords]
            + [a_v.text for a in exp.achievements for a_v in a.variants]
        ).lower()
        if re.search(rf"(?<!\w){re.escape(t_lower)}(?!\w)", blob) or (
            len(term_tokens) >= 2 and all(tok in blob for tok in term_tokens)
        ):
            evidence.append(f"{exp.company} ({exp.role})")
    for proj in profile.projects:
        blob = " ".join(
            proj.technologies
            + [kw for a in proj.achievements for kw in a.keywords]
            + [a_v.text for a in proj.achievements for a_v in a.variants]
        ).lower()
        if re.search(rf"(?<!\w){re.escape(t_lower)}(?!\w)", blob) or (
            len(term_tokens) >= 2 and all(tok in blob for tok in term_tokens)
        ):
            evidence.append(f"Project: {proj.name}")
    for cert in profile.certifications:
        if t_lower in cert.name.lower():
            evidence.append(f"Cert: {cert.name}")

    if evidence:
        return term, list(dict.fromkeys(evidence))
    return None, []


def detect_gaps(job: JobAnalysis, profile: MasterProfile) -> GapAnalysisReport:
    """Compare target job requirements against MasterProfile and surface missing skills."""
    matched: list[MatchedSkill] = []
    missing: list[MissingSkill] = []
    seen: set[str] = set()

    for priority, skill_list in (
        ("required", job.required_skills),
        ("preferred", job.preferred_skills),
    ):
        for term in skill_list:
            key = term.strip().lower()
            if key in seen:
                continue
            seen.add(key)
            matched_name, evidence = _find_skill_in_profile(term, profile)
            if matched_name:
                matched.append(
                    MatchedSkill(
                        job_term=term,
                        matched_profile_skill=matched_name,
                        priority=priority,  # type: ignore[arg-type]
                        evidence_sources=evidence,
                    )
                )
            else:
                rec = (
                    f"Required by JD but absent from master_profile: consider adding verified "
                    f"experience/projects using '{term}' if you have it, or treat as a genuine skill gap."
                    if priority == "required"
                    else f"Nice-to-have skill '{term}' is not listed in master_profile."
                )
                missing.append(
                    MissingSkill(
                        term=term,
                        priority=priority,  # type: ignore[arg-type]
                        recommendation=rec,
                    )
                )

    req_total = max(1, len(job.required_skills))
    req_matched = sum(1 for m in matched if m.priority == "required")
    req_cov = round(100.0 * req_matched / req_total, 1) if job.required_skills else 100.0

    pref_total = max(1, len(job.preferred_skills))
    pref_matched = sum(1 for m in matched if m.priority == "preferred")
    pref_cov = round(100.0 * pref_matched / pref_total, 1) if job.preferred_skills else 100.0

    # Pillar alignment
    profile_pillar_counts: dict[str, int] = {}
    for exp in profile.experiences:
        for p in exp.pillars:
            profile_pillar_counts[p] = profile_pillar_counts.get(p, 0) + 1
    for proj in profile.projects:
        for p in proj.pillars:
            profile_pillar_counts[p] = profile_pillar_counts.get(p, 0) + 1

    pillar_alignment: dict[str, float] = {}
    for pillar, weight in job.pillar_weights.items():
        depth = min(1.0, profile_pillar_counts.get(pillar, 0) / 3.0)
        pillar_alignment[pillar] = round(100.0 * depth * weight / max(weight, 0.01), 1)

    overall = round(min(100.0, 0.72 * req_cov + 0.18 * pref_cov + 0.10 * (sum(pillar_alignment.values()) / max(1, len(pillar_alignment)))), 1)

    # Seniority fit note
    rank_map = {"entry": 1, "mid": 2, "senior": 3, "staff": 4, "lead": 4, "executive": 5}
    max_profile_rank = max((rank_map.get(e.seniority_level.lower(), 2) for e in profile.experiences), default=2)
    job_rank = rank_map.get(job.seniority_level, 3)
    if max_profile_rank >= job_rank:
        seniority_fit = f"Strong seniority match (profile reaches level {max_profile_rank}/5 vs target {job.seniority_level})."
    else:
        seniority_fit = f"Stretch seniority target ({job.seniority_level} vs highest prior level {max_profile_rank}/5); emphasize leadership impact."

    notes: list[str] = []
    req_missing = [m.term for m in missing if m.priority == "required"]
    if req_missing:
        notes.append(f"Missing required keywords ({len(req_missing)}): {', '.join(req_missing)}.")
    else:
        notes.append("100% of extracted required qualifications are backed by verified Master Profile evidence.")
    if job.preferred_angle:
        notes.append(f"Tailoring framing prioritizes '{job.preferred_angle}' achievement variants.")

    return GapAnalysisReport(
        overall_match_score=overall,
        required_coverage_pct=req_cov,
        preferred_coverage_pct=pref_cov,
        matched_skills=matched,
        missing_skills=missing,
        pillar_alignment=pillar_alignment,
        seniority_fit=seniority_fit,
        actionable_notes=notes,
    )
