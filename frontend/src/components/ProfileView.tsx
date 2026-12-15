import { useEffect, useMemo, useState } from "react";
import {
  Award,
  BookOpen,
  Briefcase,
  Calendar,
  CheckCircle2,
  ChevronRight,
  Code2,
  FolderGit2,
  GraduationCap,
  Layers,
  Lock,
  MapPin,
  Save,
  Search,
  Sparkles,
  X,
} from "lucide-react";
import { api, ProfileDetailResponse } from "@/api/client";
import { SpotlightCard } from "@/components/magic/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Textarea } from "@/components/ui/form";

interface ProfileViewProps {
  selectedProfile: string;
  onProfileSaved: () => void;
}

const ANGLE_DOT_COLOR: Record<string, string> = {
  technical: "bg-sky-500",
  business: "bg-amber-500",
  financial: "bg-emerald-500",
  finance: "bg-emerald-500",
  leadership: "bg-primary",
  default: "bg-stone",
};

export function ProfileView({ selectedProfile, onProfileSaved }: ProfileViewProps) {
  const [detail, setDetail] = useState<ProfileDetailResponse | null>(null);
  const [pillarFilter, setPillarFilter] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedId, setSelectedId] = useState<string>("__overview__");
  const [editing, setEditing] = useState(false);
  const [jsonText, setJsonText] = useState("");
  const [saveStatus, setSaveStatus] = useState<{ ok: boolean; msg: string } | null>(null);

  useEffect(() => {
    api
      .getProfileDetail(selectedProfile)
      .then((res) => {
        setDetail(res);
        if (res.profile.experiences.length > 0 && selectedId === "") {
          setSelectedId(res.profile.experiences[0].id);
        }
      })
      .catch(() => setDetail(null));
  }, [selectedProfile]);

  const jsonValid = useMemo(() => {
    if (!editing) return true;
    try {
      JSON.parse(jsonText);
      return true;
    } catch {
      return false;
    }
  }, [editing, jsonText]);

  async function handleSave() {
    setSaveStatus(null);
    try {
      const parsed = JSON.parse(jsonText);
      const res = await api.saveProfile(parsed);
      setSaveStatus({ ok: true, msg: `Saved & validated private profile to ${res.filename}` });
      onProfileSaved();
      const refreshed = await api.getProfileDetail(selectedProfile);
      setDetail(refreshed);
    } catch (err) {
      setSaveStatus({
        ok: false,
        msg: err instanceof Error ? err.message : "Schema validation failed",
      });
    }
  }

  const pillars = ["all", ...(detail?.profile.pillars || [])];
  const q = searchQuery.trim().toLowerCase();

  const filteredExps = useMemo(() => {
    return (detail?.profile.experiences || []).filter((e) => {
      const pillarMatch = pillarFilter === "all" || (e.pillars || []).includes(pillarFilter);
      if (!pillarMatch) return false;
      if (!q) return true;
      const blob = `${e.role} ${e.company} ${(e.technologies || []).join(" ")} ${e.achievements
        .map((a) => a.variants.map((v) => v.text).join(" "))
        .join(" ")}`.toLowerCase();
      return blob.includes(q);
    });
  }, [detail, pillarFilter, q]);

  const filteredProjs = useMemo(() => {
    return (detail?.profile.projects || []).filter((p) => {
      const pillarMatch = pillarFilter === "all" || (p.pillars || []).includes(pillarFilter);
      if (!pillarMatch) return false;
      if (!q) return true;
      const blob = `${p.name} ${p.technologies.join(" ")} ${p.achievements
        .map((a) => a.variants.map((v) => v.text).join(" "))
        .join(" ")}`.toLowerCase();
      return blob.includes(q);
    });
  }, [detail, pillarFilter, q]);

  const activeExp = filteredExps.find((e) => e.id === selectedId) || null;
  const activeProj = filteredProjs.find((p) => p.id === selectedId) || null;

  const groupedSkills = useMemo(() => {
    const map = new Map<string, NonNullable<MasterProfileSkillList>>();
    type MasterProfileSkillList = typeof detail extends null
      ? never
      : NonNullable<NonNullable<typeof detail>["profile"]["skills"]>;
    for (const s of detail?.profile.skills || []) {
      if (pillarFilter !== "all" && !(s.pillars || []).includes(pillarFilter)) continue;
      const arr = map.get(s.category) || [];
      arr.push(s);
      map.set(s.category, arr);
    }
    return Array.from(map.entries());
  }, [detail, pillarFilter]);

  return (
    <div className="flex-1 flex flex-col min-w-0 min-h-0">
      {/* TOP LINEAR CONTEXTUAL HEADER BAR */}
      <header className="h-11 px-4 border-b border-border flex items-center justify-between gap-4 shrink-0 bg-workspace">
        <div className="flex items-center gap-2 min-w-0 text-[12.5px]">
          <span className="text-subtle-foreground font-medium shrink-0">Master Profile</span>
          <ChevronRight className="w-3.5 h-3.5 text-subtle-foreground/60 shrink-0" />
          <span className="font-semibold text-foreground truncate">
            {detail
              ? `${detail.profile.personal.first_name || ""} ${
                  detail.profile.personal.last_name || ""
                }`.trim()
              : "Loading..."}
          </span>
          {detail && (
            <Badge variant="stone" className="ml-1 font-mono text-[10.5px] shrink-0">
              {!detail.is_example && <Lock className="w-2.5 h-2.5 text-emerald-500" />}
              {detail.filename}
            </Badge>
          )}
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {/* Pillar Segmented Filter */}
          <div className="hidden md:flex items-center p-0.5 rounded-md bg-surface-1 border border-border">
            {pillars.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPillarFilter(p)}
                className={`px-2 py-0.5 rounded-[4px] text-[11px] font-medium capitalize transition-colors cursor-pointer ${
                  pillarFilter === p
                    ? "bg-surface-3 text-foreground font-semibold"
                    : "text-subtle-foreground hover:text-foreground"
                }`}
              >
                {p}
              </button>
            ))}
          </div>

          {!editing ? (
            <Button
              variant="secondary"
              size="xs"
              onClick={() => {
                if (!detail) return;
                setJsonText(JSON.stringify(detail.profile, null, 2));
                setSaveStatus(null);
                setEditing(true);
              }}
            >
              <Code2 className="w-3.5 h-3.5" />
              Edit Source
            </Button>
          ) : (
            <div className="flex items-center gap-1.5">
              <Button size="xs" disabled={!jsonValid} onClick={handleSave}>
                <Save className="w-3.5 h-3.5" />
                Validate &amp; Save
              </Button>
              <Button variant="ghost" size="xs" onClick={() => setEditing(false)}>
                <X className="w-3.5 h-3.5" />
                Close
              </Button>
            </div>
          )}
        </div>
      </header>

      {/* NOTION / LINEAR MASTER-DETAIL WORKSPACE */}
      <div className="flex-1 flex flex-col lg:flex-row min-h-0 overflow-hidden">
        {/* LEFT OUTLINE TREE */}
        <aside className="w-full lg:w-[276px] border-b lg:border-b-0 lg:border-r border-border bg-surface-1/35 flex flex-col shrink-0 min-h-0">
          <div className="p-3 border-b border-border-subtle">
            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.25 text-subtle-foreground" />
              <Input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Filter roles, tech, variants..."
                className="pl-8 h-7.5 text-[12px]"
              />
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-2.5 space-y-4">
            {/* Overview Node */}
            <div className="space-y-0.5">
              <button
                type="button"
                onClick={() => {
                  setSelectedId("__overview__");
                  setEditing(false);
                }}
                className={`w-full flex items-center justify-between px-2.5 py-2 rounded-md text-left text-[12.5px] transition-colors cursor-pointer ${
                  selectedId === "__overview__" && !editing
                    ? "bg-surface-2 text-foreground font-semibold"
                    : "text-muted-foreground hover:text-foreground hover:bg-surface-2/50"
                }`}
              >
                <span className="flex items-center gap-2 truncate">
                  <BookOpen className="w-3.5 h-3.5 text-primary shrink-0" />
                  <span className="truncate">Overview &amp; Skills</span>
                </span>
                <span className="font-mono text-[10.5px] text-subtle-foreground">
                  {detail?.profile.skills?.length || 0}
                </span>
              </button>
            </div>

            {/* Work Experience Tree */}
            <div className="space-y-1">
              <div className="px-2.5 flex items-center justify-between text-[10.5px] font-medium text-subtle-foreground">
                <span className="flex items-center gap-1.5">
                  <Briefcase className="w-3 h-3" /> Work Experience
                </span>
                <span className="font-mono">{filteredExps.length}</span>
              </div>
              {filteredExps.map((exp) => {
                const active = selectedId === exp.id && !editing;
                return (
                  <button
                    key={exp.id}
                    type="button"
                    onClick={() => {
                      setSelectedId(exp.id);
                      setEditing(false);
                    }}
                    className={`w-full text-left px-2.5 py-2 rounded-md transition-colors cursor-pointer ${
                      active
                        ? "bg-surface-2 text-foreground shadow-[inset_2px_0_0_var(--brand)]"
                        : "text-muted-foreground hover:text-foreground hover:bg-surface-2/50"
                    }`}
                  >
                    <div className="text-[12.5px] font-medium truncate text-foreground">
                      {exp.role}
                    </div>
                    <div className="flex items-center justify-between gap-2 mt-0.5 text-[11px] text-subtle-foreground">
                      <span className="truncate">{exp.company}</span>
                      <span className="font-mono text-[10px] shrink-0">
                        {exp.achievements.length} ach
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Projects Tree */}
            <div className="space-y-1">
              <div className="px-2.5 flex items-center justify-between text-[10.5px] font-medium text-subtle-foreground">
                <span className="flex items-center gap-1.5">
                  <FolderGit2 className="w-3 h-3" /> Selected Projects
                </span>
                <span className="font-mono">{filteredProjs.length}</span>
              </div>
              {filteredProjs.map((proj) => {
                const active = selectedId === proj.id && !editing;
                return (
                  <button
                    key={proj.id}
                    type="button"
                    onClick={() => {
                      setSelectedId(proj.id);
                      setEditing(false);
                    }}
                    className={`w-full text-left px-2.5 py-2 rounded-md transition-colors cursor-pointer ${
                      active
                        ? "bg-surface-2 text-foreground shadow-[inset_2px_0_0_var(--brand)]"
                        : "text-muted-foreground hover:text-foreground hover:bg-surface-2/50"
                    }`}
                  >
                    <div className="text-[12.5px] font-medium truncate text-foreground">
                      {proj.name}
                    </div>
                    <div className="text-[11px] text-subtle-foreground truncate mt-0.5">
                      {proj.technologies.slice(0, 3).join(" · ")}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </aside>

        {/* RIGHT NOTION EDITORIAL DOCUMENT CANVAS */}
        <section className="flex-1 overflow-y-auto px-6 lg:px-10 py-7 bg-workspace">
          {editing ? (
            <div className="max-w-4xl mx-auto space-y-3">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <h2 className="text-[16px] font-semibold tracking-tight">
                    Private Profile Schema Editor
                  </h2>
                  <p className="text-[12px] text-subtle-foreground">
                    Saves directly to gitignored{" "}
                    <code className="font-mono text-foreground">master_profile.yaml</code> after
                    Pydantic validation (never overwrites{" "}
                    <code className="font-mono">example_profile.yaml</code>).
                  </p>
                </div>
                <Badge variant={jsonValid ? "emerald" : "default"}>
                  {jsonValid ? "Valid JSON" : "Syntax Error"}
                </Badge>
              </div>

              {saveStatus && (
                <div
                  className={`px-3 py-2 rounded-lg border text-[12px] flex items-center gap-2 ${
                    saveStatus.ok
                      ? "bg-emerald-500/10 border-emerald-500/25 text-emerald-500"
                      : "bg-[var(--brand-soft)] border-primary/30 text-foreground"
                  }`}
                >
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>{saveStatus.msg}</span>
                </div>
              )}

              <Textarea
                rows={25}
                value={jsonText}
                onChange={(e) => setJsonText(e.target.value)}
                className="font-mono text-[11.5px] leading-[1.6] bg-surface-1"
              />
            </div>
          ) : selectedId === "__overview__" && detail ? (
            <div className="max-w-4xl mx-auto space-y-7">
              {/* Candidate Editorial Header */}
              <div className="pb-5 border-b border-border space-y-2">
                <div className="flex items-center gap-2">
                  <Badge variant="stone">Career Source of Truth</Badge>
                  {detail.is_example ? (
                    <Badge variant="mono">Demo Dataset</Badge>
                  ) : (
                    <Badge variant="emerald">Private Local File</Badge>
                  )}
                </div>
                <h1 className="text-[22px] font-bold tracking-tight">
                  {detail.profile.personal.first_name} {detail.profile.personal.last_name}
                </h1>
                <p className="text-[13.5px] text-muted-foreground">
                  {detail.profile.personal.headline}
                </p>
                <div className="flex flex-wrap gap-x-4 gap-y-1 pt-1 text-[12px] text-subtle-foreground font-mono">
                  {detail.profile.personal.location && (
                    <span>{detail.profile.personal.location}</span>
                  )}
                  {detail.profile.personal.email && <span>{detail.profile.personal.email}</span>}
                  {detail.profile.personal.github && <span>{detail.profile.personal.github}</span>}
                </div>
              </div>

              {/* Summary Narrative Angles */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-[13.5px] font-semibold text-foreground flex items-center gap-2">
                    <Sparkles className="w-3.5 h-3.5 text-primary" />
                    Executive Summary Framing Angles
                  </h2>
                  <span className="text-[11px] font-mono text-subtle-foreground">
                    Max 360 chars
                  </span>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {Object.entries(detail.profile.summary_angles || {}).map(([angle, text]) => (
                    <SpotlightCard key={angle} className="p-4 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="inline-flex items-center gap-1.5 text-[11.5px] font-semibold capitalize">
                          <span
                            className={`w-2 h-2 rounded-full ${
                              ANGLE_DOT_COLOR[angle.toLowerCase()] || "bg-primary"
                            }`}
                          />
                          {angle}
                        </span>
                        <span className="font-mono text-[10.5px] text-subtle-foreground">
                          {text.trim().length}/360c
                        </span>
                      </div>
                      <p className="text-[12px] leading-relaxed text-muted-foreground">
                        {text.trim()}
                      </p>
                    </SpotlightCard>
                  ))}
                </div>
              </div>

              {/* Categorized Skills Matrix */}
              {groupedSkills.length > 0 && (
                <div className="space-y-3">
                  <h2 className="text-[13.5px] font-semibold text-foreground flex items-center gap-2">
                    <Layers className="w-3.5 h-3.5 text-primary" />
                    Verified Capabilities &amp; Aliases
                  </h2>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {groupedSkills.map(([category, skills]) => (
                      <div
                        key={category}
                        className="p-4 rounded-lg border border-border bg-surface-1 space-y-2.5"
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-[12px] font-semibold text-foreground">
                            {category}
                          </span>
                          <span className="font-mono text-[10.5px] text-subtle-foreground">
                            {skills.length} items
                          </span>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {skills.map((s) => (
                            <span
                              key={s.name}
                              title={`Proficiency: ${s.proficiency} | Aliases: ${
                                s.aliases.join(", ") || "none"
                              }`}
                              className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md bg-surface-2 border border-border text-[11.5px] text-foreground"
                            >
                              <span>{s.name}</span>
                              {s.proficiency === "expert" && (
                                <span className="w-1.5 h-1.5 rounded-full bg-primary" />
                              )}
                            </span>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Education & Certifications */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {detail.profile.education && detail.profile.education.length > 0 && (
                  <div className="p-4 rounded-lg border border-border bg-surface-1 space-y-2.5">
                    <div className="text-[12.5px] font-semibold flex items-center gap-2">
                      <GraduationCap className="w-4 h-4 text-subtle-foreground" />
                      Education
                    </div>
                    {detail.profile.education.map((edu) => (
                      <div key={edu.id} className="space-y-0.5 text-[12px]">
                        <div className="font-medium text-foreground">
                          {edu.degree} {edu.field ? `in ${edu.field}` : ""}
                        </div>
                        <div className="text-muted-foreground">{edu.institution}</div>
                        <div className="text-[11px] font-mono text-subtle-foreground">
                          {edu.graduation_date}
                          {edu.gpa ? ` · GPA ${edu.gpa}` : ""}
                          {edu.honors ? ` · ${edu.honors}` : ""}
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {detail.profile.certifications && detail.profile.certifications.length > 0 && (
                  <div className="p-4 rounded-lg border border-border bg-surface-1 space-y-2.5">
                    <div className="text-[12.5px] font-semibold flex items-center gap-2">
                      <Award className="w-4 h-4 text-subtle-foreground" />
                      Certifications
                    </div>
                    <div className="space-y-2">
                      {detail.profile.certifications.map((c) => (
                        <div key={c.id} className="flex items-baseline justify-between gap-2 text-[12px]">
                          <span className="font-medium text-foreground truncate">{c.name}</span>
                          <span className="font-mono text-[11px] text-subtle-foreground shrink-0">
                            {c.date}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ) : activeExp ? (
            <div className="max-w-4xl mx-auto space-y-6">
              {/* Role Document Header */}
              <div className="pb-5 border-b border-border space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap gap-1.5">
                    {(activeExp.pillars || []).map((p) => (
                      <Badge key={p} variant="stone" className="capitalize">
                        {p}
                      </Badge>
                    ))}
                  </div>
                  {activeExp.seniority_level && (
                    <Badge variant="mono" className="capitalize">
                      {activeExp.seniority_level} level
                    </Badge>
                  )}
                </div>

                <h1 className="text-[21px] font-bold tracking-tight text-foreground">
                  {activeExp.role}
                </h1>

                <div className="flex flex-wrap items-center gap-4 text-[12.5px] text-muted-foreground">
                  <span className="font-semibold text-foreground">{activeExp.company}</span>
                  <span className="inline-flex items-center gap-1.5 font-mono text-[11.5px] text-subtle-foreground">
                    <Calendar className="w-3.5 h-3.5" />
                    {activeExp.start_date} &ndash; {activeExp.end_date}
                  </span>
                  {activeExp.location && (
                    <span className="inline-flex items-center gap-1 text-[12px] text-subtle-foreground">
                      <MapPin className="w-3.5 h-3.5" />
                      {activeExp.location}
                    </span>
                  )}
                </div>

                {activeExp.summary && (
                  <p className="text-[12.5px] text-muted-foreground leading-relaxed pt-0.5">
                    {activeExp.summary}
                  </p>
                )}

                {activeExp.technologies && activeExp.technologies.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {activeExp.technologies.map((tech) => (
                      <span
                        key={tech}
                        className="px-2 py-0.5 rounded bg-surface-2 border border-border font-mono text-[11px] text-muted-foreground"
                      >
                        {tech}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* Achievement Framing Matrix */}
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-[13px] font-semibold text-foreground">
                    Accomplishments &amp; Framing Variants ({activeExp.achievements.length})
                  </h2>
                  <span className="text-[11px] font-mono text-subtle-foreground">
                    Guardrail cap: 210 chars / variant
                  </span>
                </div>

                {activeExp.achievements.map((ach) => (
                  <SpotlightCard key={ach.id} className="p-4 space-y-3">
                    <div className="flex items-center justify-between gap-2 flex-wrap pb-2 border-b border-border-subtle">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-[11.5px] font-semibold text-foreground">
                          {ach.id}
                        </span>
                        {ach.impact_score && (
                          <Badge variant="mono">Impact {ach.impact_score.toFixed(1)}</Badge>
                        )}
                      </div>
                      <div className="flex flex-wrap gap-1">
                        {(ach.pillars || []).map((p) => (
                          <span
                            key={p}
                            className="text-[10.5px] px-1.5 py-0.2 rounded bg-surface-2 text-subtle-foreground capitalize"
                          >
                            {p}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                      {ach.variants.map((v) => (
                        <div
                          key={v.angle}
                          className="p-3 rounded-md bg-surface-2/60 border border-border-subtle flex flex-col justify-between gap-2"
                        >
                          <div className="space-y-1.5">
                            <div className="flex items-center justify-between">
                              <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold capitalize text-foreground">
                                <span
                                  className={`w-1.5 h-1.5 rounded-full ${
                                    ANGLE_DOT_COLOR[v.angle.toLowerCase()] || "bg-primary"
                                  }`}
                                />
                                {v.angle}
                              </span>
                              <span className="font-mono text-[10px] text-subtle-foreground tabular-nums">
                                {v.text.length}/210c
                              </span>
                            </div>
                            <p className="text-[12px] leading-[1.55] text-muted-foreground">
                              {v.text}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </SpotlightCard>
                ))}
              </div>
            </div>
          ) : activeProj ? (
            <div className="max-w-4xl mx-auto space-y-6">
              <div className="pb-5 border-b border-border space-y-2">
                <div className="flex flex-wrap gap-1.5">
                  {(activeProj.pillars || []).map((p) => (
                    <Badge key={p} variant="stone" className="capitalize">
                      {p}
                    </Badge>
                  ))}
                </div>
                <h1 className="text-[21px] font-bold tracking-tight">{activeProj.name}</h1>
                {activeProj.summary && (
                  <p className="text-[12.5px] text-muted-foreground leading-relaxed">
                    {activeProj.summary}
                  </p>
                )}
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {activeProj.technologies.map((t) => (
                    <span
                      key={t}
                      className="px-2 py-0.5 rounded bg-surface-2 border border-border font-mono text-[11px] text-muted-foreground"
                    >
                      {t}
                    </span>
                  ))}
                </div>
              </div>

              <div className="space-y-4">
                {activeProj.achievements.map((ach) => (
                  <SpotlightCard key={ach.id} className="p-4 space-y-3">
                    <div className="font-mono text-[11.5px] font-semibold pb-2 border-b border-border-subtle">
                      {ach.id}
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                      {ach.variants.map((v) => (
                        <div
                          key={v.angle}
                          className="p-3 rounded-md bg-surface-2/60 border border-border-subtle space-y-1.5"
                        >
                          <div className="flex items-center justify-between">
                            <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold capitalize">
                              <span
                                className={`w-1.5 h-1.5 rounded-full ${
                                  ANGLE_DOT_COLOR[v.angle.toLowerCase()] || "bg-primary"
                                }`}
                              />
                              {v.angle}
                            </span>
                            <span className="font-mono text-[10px] text-subtle-foreground">
                              {v.text.length}/210c
                            </span>
                          </div>
                          <p className="text-[12px] leading-[1.55] text-muted-foreground">
                            {v.text}
                          </p>
                        </div>
                      ))}
                    </div>
                  </SpotlightCard>
                ))}
              </div>
            </div>
          ) : (
            <div className="py-20 text-center text-[12.5px] text-subtle-foreground">
              Select an entry from the outline to inspect its verified records.
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
