export interface ProfileOption {
  name: string;
  path: string;
  is_private: string;
}

export interface SampleJob {
  id: string;
  label: string;
  content: string;
}

export interface MetaResponse {
  default_profile: string;
  profiles: ProfileOption[];
  templates: string[];
  llm_available: boolean;
  llm_provider: string | null;
  samples: SampleJob[];
}

export interface ProfileSummaryResponse {
  path: string;
  is_example: boolean;
  full_name: string;
  headline: string;
  pillars: string[];
  counts: {
    experiences: number;
    achievements: number;
    projects: number;
    skills: number;
  };
}

export interface MatchedSkill {
  job_term: string;
  matched_profile_skill: string;
  priority: "required" | "preferred" | "keyword";
  evidence_sources: string[];
}

export interface MissingSkill {
  term: str_or_string;
  priority: "required" | "preferred";
  recommendation: string;
}

type str_or_string = string;

export interface GapAnalysisReport {
  overall_match_score: number;
  required_coverage_pct: number;
  preferred_coverage_pct: number;
  matched_skills: MatchedSkill[];
  missing_skills: MissingSkill[];
  pillar_alignment: Record<string, number>;
  seniority_fit: string;
  actionable_notes: string[];
}

export interface GuardrailReport {
  passed: boolean;
  violations: string[];
  warnings: string[];
  total_characters: number;
  bullet_count: number;
  verified_achievement_ids: string[];
}

export interface JobAnalysis {
  company: string;
  role_title: string;
  seniority_level: string;
  role_focus: string;
  preferred_angle: string;
  pillar_weights: Record<string, number>;
  required_skills?: string[];
  preferred_skills?: string[];
}

export interface ScoredItem {
  item_id: string;
  item_type: "experience" | "project" | "education" | "certification";
  title: string;
  score: number;
  matched_terms: string[];
  matched_pillars: string[];
  chosen_angle: string;
}

export interface TailoredBullet {
  achievement_id: string;
  variant_angle: string;
  text: string;
  relevance_score: number;
}

export interface TailoredExperience {
  source_id: string;
  company: string;
  role: string;
  location: string;
  start_date: string;
  end_date: string;
  bullets: TailoredBullet[];
}

export interface TailoredProject {
  source_id: string;
  name: string;
  bullets: TailoredBullet[];
}

export interface TailoredCV {
  target_company: string;
  target_role: string;
  headline: string;
  professional_summary: string;
  personal: Record<string, string>;
  experiences: TailoredExperience[];
  projects: TailoredProject[];
  tailoring_mode: string;
}

export interface GenerateResponse {
  company: string;
  role_title: string;
  page_count: number;
  folder_name: string;
  pdf_filename: string;
  pdf_url: string;
  job_analysis: JobAnalysis;
  gap_report: GapAnalysisReport;
  guardrail_report: GuardrailReport;
  tailored_cv: TailoredCV;
  scored_items?: ScoredItem[];
  achievement_variants: Record<string, Record<string, string>>;
  summary_angles: Record<string, string>;
  rendered_html: string;
}

export interface RecompileResponse {
  page_count: number;
  pdf_filename: string;
  pdf_url: string;
  tailored_cv: TailoredCV;
  guardrail_report: GuardrailReport;
  rendered_html: string;
}

export interface AchievementVariant {
  angle: string;
  text: string;
}

export interface ProfileAchievement {
  id: string;
  pillars: string[];
  keywords: string[];
  impact_score?: number;
  variants: AchievementVariant[];
}

export interface ProfileExperience {
  id: string;
  company: string;
  role: string;
  location?: string;
  start_date: string;
  end_date: string;
  pillars: string[];
  seniority_level?: string;
  technologies?: string[];
  summary?: string;
  achievements: ProfileAchievement[];
}

export interface ProfileProject {
  id: string;
  name: string;
  role?: string;
  date?: string;
  url?: string;
  summary?: string;
  pillars: string[];
  technologies: string[];
  achievements: ProfileAchievement[];
}

export interface ProfileSkill {
  name: string;
  category: string;
  pillars: string[];
  proficiency: string;
  aliases: string[];
}

export interface ProfileEducation {
  id: string;
  institution: string;
  degree: string;
  field?: string;
  graduation_date?: string;
  gpa?: string;
  honors?: string;
}

export interface ProfileCertification {
  id: string;
  name: string;
  issuer?: string;
  date?: string;
}

export interface MasterProfileData {
  personal: Record<string, string>;
  pillars: string[];
  summary_angles: Record<string, string>;
  skills?: ProfileSkill[];
  experiences: ProfileExperience[];
  projects: ProfileProject[];
  education?: ProfileEducation[];
  certifications?: ProfileCertification[];
  languages?: string[];
  [key: string]: unknown;
}

export interface ProfileDetailResponse {
  path: string;
  filename: string;
  is_example: boolean;
  profile: MasterProfileData;
}

export interface ArchiveEntry {
  folder_name: string;
  created_at: string;
  company: string;
  role_title: string;
  template: string;
  page_count: number;
  pdf_filename: string;
  match_score: number;
  tailoring_mode?: string;
}

async function apiJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, init);
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.detail || `Request failed (${resp.status})`);
  }
  return data as T;
}

export const api = {
  getMeta: () => apiJson<MetaResponse>("/api/meta"),
  getProfileSummary: (profilePath: string) =>
    apiJson<ProfileSummaryResponse>(
      `/api/profile-summary?profile_path=${encodeURIComponent(profilePath)}`
    ),
  getProfileDetail: (profilePath: string) =>
    apiJson<ProfileDetailResponse>(
      `/api/profile-detail?profile_path=${encodeURIComponent(profilePath)}`
    ),
  saveProfile: (profileData: MasterProfileData) =>
    apiJson<{ saved: boolean; filename: string }>("/api/profile-save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ profile_data: profileData, target_filename: "master_profile.yaml" }),
    }),
  generate: (payload: {
    job_text: string;
    job_url: string;
    profile_path: string;
    template_name: string;
    use_llm: boolean;
    save_archive: boolean;
  }) =>
    apiJson<GenerateResponse>("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  recompile: (payload: {
    profile_path: string;
    template_name: string;
    tailored_cv: TailoredCV;
    bullet_angles: Record<string, string>;
    summary_angle: string | null;
    folder_name: string;
  }) =>
    apiJson<RecompileResponse>("/api/recompile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getHistory: () => apiJson<{ applications: ArchiveEntry[] }>("/api/history"),
  getHistoryDetail: (folderName: string) =>
    apiJson<{
      metadata: ArchiveEntry;
      job_description: string;
      job_analysis: JobAnalysis;
      gap_report: GapAnalysisReport;
      guardrail_report: GuardrailReport;
      tailored_cv: TailoredCV;
      rendered_html: string;
      pdf_url: string;
    }>(`/api/history/${encodeURIComponent(folderName)}`),
  openHistoryFolder: (folderName: string) =>
    apiJson<{ opened: string }>(`/api/history/${encodeURIComponent(folderName)}/open-folder`, {
      method: "POST",
    }),
};
