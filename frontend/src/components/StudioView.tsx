import { ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { motion } from "framer-motion";
import {
  AlertCircle,
  ArrowUpRight,
  Check,
  CheckCircle2,
  ChevronRight,
  Download,
  FileText,
  FolderOpen,
  Link2,
  Loader2,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { api, GenerateResponse, MetaResponse } from "@/api/client";
import { BorderBeam, NumberTicker } from "@/components/magic/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Select, Textarea } from "@/components/ui/form";
import { Kbd } from "@/components/ui/kbd";

interface StudioViewProps {
  meta: MetaResponse | null;
  selectedProfile: string;
  onSelectProfile: (path: string) => void;
  templateName: string;
  onTemplateNameChange: (tpl: string) => void;
  generation: GenerateResponse | null;
  onGenerationChange: (data: GenerateResponse) => void;
  jobText: string;
  onJobTextChange: (text: string) => void;
  registerCompileTrigger?: (fn: () => void) => void;
}

type InspectorTab = "brief" | "telemetry" | "tuner" | "guardrails";
type ZoomMode = "fit" | "90" | "100" | "110";

const TEMPLATE_META: Record<string, { name: string; desc: string; svg: ReactNode }> = {
  editorial_ribbon: {
    name: "Editorial Ribbon",
    desc: "2-col sidebar rail",
    svg: (
      <svg
        className="w-7 h-9 shrink-0 rounded-[3px] border border-black/15 bg-white shadow-2xs"
        viewBox="0 0 34 44"
      >
        <rect width="34" height="44" fill="#ffffff" />
        <rect width="34" height="9" fill="#111111" />
        <polygon points="21,0 34,0 34,9 18,9" fill="#E31B23" />
        <polygon points="26,0 27.5,0 24.5,9 23,9" fill="#ffffff" />
        <rect x="0" y="9" width="11" height="35" fill="#BFBFA8" opacity="0.38" />
        <rect x="13.5" y="12.5" width="17" height="1.8" fill="#E31B23" />
        <rect x="13.5" y="16.5" width="16" height="1.3" fill="#111111" opacity="0.8" />
        <rect x="13.5" y="19.5" width="14" height="1.3" fill="#111111" opacity="0.55" />
        <rect x="13.5" y="24" width="16" height="1.3" fill="#111111" opacity="0.8" />
        <rect x="13.5" y="27" width="13" height="1.3" fill="#111111" opacity="0.55" />
      </svg>
    ),
  },
  executive_split: {
    name: "Executive Split",
    desc: "Single-column flow",
    svg: (
      <svg
        className="w-7 h-9 shrink-0 rounded-[3px] border border-black/15 bg-white shadow-2xs"
        viewBox="0 0 34 44"
      >
        <rect width="34" height="44" fill="#ffffff" />
        <rect width="34" height="9" fill="#111111" />
        <polygon points="0,0 21,0 17.5,9 0,9" fill="#E31B23" />
        <rect x="0" y="9" width="34" height="5.5" fill="#BFBFA8" opacity="0.35" />
        <rect x="3.5" y="18" width="27" height="1.6" fill="#E31B23" />
        <rect x="3.5" y="21.5" width="25" height="1.3" fill="#111111" opacity="0.8" />
        <rect x="3.5" y="24.5" width="23" height="1.3" fill="#111111" opacity="0.55" />
        <rect x="3.5" y="29" width="25" height="1.3" fill="#111111" opacity="0.8" />
      </svg>
    ),
  },
};

export function StudioView({
  meta,
  selectedProfile,
  onSelectProfile,
  templateName,
  onTemplateNameChange,
  generation,
  onGenerationChange,
  jobText,
  onJobTextChange,
  registerCompileTrigger,
}: StudioViewProps) {
  const [tab, setTab] = useState<InspectorTab>("brief");
  const [inputMode, setInputMode] = useState<"paste" | "url" | "samples">("paste");
  const [jobUrl, setJobUrl] = useState("");
  const [engineMode, setEngineMode] = useState<"auto" | "offline">("auto");
  const [zoomMode, setZoomMode] = useState<ZoomMode>("fit");

  const [loading, setLoading] = useState(false);
  const [recompiling, setRecompiling] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [bulletAngles, setBulletAngles] = useState<Record<string, string>>({});
  const [summaryAngle, setSummaryAngle] = useState<string | null>(null);

  const stageRef = useRef<HTMLDivElement>(null);
  const [fitScale, setFitScale] = useState(0.74);

  useEffect(() => {
    const el = stageRef.current;
    if (!el) return;
    const update = () => {
      const availW = Math.max(320, el.clientWidth - 56);
      const availH = Math.max(380, el.clientHeight - 40);
      const scaleW = availW / 816;
      const scaleH = availH / 1056;
      setFitScale(Math.min(0.95, Math.max(0.38, Math.min(scaleW, scaleH))));
    };
    update();
    const ro = new ResizeObserver(update);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const activeScale = useMemo(() => {
    if (zoomMode === "fit") return fitScale;
    return Number(zoomMode) / 100;
  }, [zoomMode, fitScale]);

  const deduplicatedMatches = useMemo(() => {
    if (!generation) return [];
    const map = new Map<string, { skill: string; terms: Set<string>; evidence: Set<string> }>();
    for (const m of generation.gap_report.matched_skills) {
      const existing = map.get(m.matched_profile_skill);
      if (!existing) {
        map.set(m.matched_profile_skill, {
          skill: m.matched_profile_skill,
          terms: new Set([m.job_term]),
          evidence: new Set(m.evidence_sources),
        });
      } else {
        existing.terms.add(m.job_term);
        m.evidence_sources.forEach((e) => existing.evidence.add(e));
      }
    }
    return Array.from(map.values());
  }, [generation]);

  const handleGenerate = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const data = await api.generate({
        job_text: inputMode === "url" ? "" : jobText,
        job_url: inputMode === "url" ? jobUrl : "",
        profile_path: selectedProfile,
        template_name: templateName,
        use_llm: engineMode === "auto",
        save_archive: true,
      });
      setBulletAngles({});
      setSummaryAngle(null);
      onGenerationChange(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed");
    } finally {
      setLoading(false);
    }
  }, [inputMode, jobText, jobUrl, selectedProfile, templateName, engineMode, onGenerationChange]);

  useEffect(() => {
    registerCompileTrigger?.(handleGenerate);
  }, [registerCompileTrigger, handleGenerate]);

  // Bind Ctrl+Enter / Cmd+Enter inside Studio
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !loading) {
        e.preventDefault();
        handleGenerate();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [handleGenerate, loading]);

  async function handleRecompile(
    nextTemplate = templateName,
    nextBullets = bulletAngles,
    nextSummary = summaryAngle
  ) {
    if (!generation) return;
    setRecompiling(true);
    setError(null);
    try {
      const res = await api.recompile({
        profile_path: selectedProfile,
        template_name: nextTemplate,
        tailored_cv: generation.tailored_cv,
        bullet_angles: nextBullets,
        summary_angle: nextSummary,
        folder_name: generation.folder_name || "",
      });
      onGenerationChange({
        ...generation,
        tailored_cv: res.tailored_cv,
        guardrail_report: res.guardrail_report,
        rendered_html: res.rendered_html,
        page_count: res.page_count,
        pdf_filename: res.pdf_filename,
        pdf_url: res.pdf_url || generation.pdf_url,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Recompile failed");
    } finally {
      setRecompiling(false);
    }
  }

  // Trigger live recompile if templateName changed externally (e.g. from Command Palette)
  const prevTplRef = useRef(templateName);
  useEffect(() => {
    if (prevTplRef.current !== templateName) {
      prevTplRef.current = templateName;
      if (generation) {
        handleRecompile(templateName, bulletAngles, summaryAngle);
      }
    }
  }, [templateName]);

  const inspectorTabs: { id: InspectorTab; label: string; count?: string }[] = [
    { id: "brief", label: "Brief" },
    {
      id: "telemetry",
      label: "Telemetry",
      count: generation ? `${Math.round(generation.gap_report.overall_match_score)}%` : undefined,
    },
    {
      id: "tuner",
      label: "Tuner",
      count: generation
        ? `${generation.guardrail_report.verified_achievement_ids.length}`
        : undefined,
    },
    { id: "guardrails", label: "Audit" },
  ];

  const charBudgetPct = generation
    ? Math.min(100, Math.round((generation.guardrail_report.total_characters / 3200) * 100))
    : 0;

  return (
    <div className="flex-1 flex flex-col min-w-0 min-h-0">
      {/* TOP LINEAR CONTEXTUAL HEADER BAR */}
      <header className="h-11 px-4 border-b border-border flex items-center justify-between gap-4 shrink-0 bg-workspace">
        <div className="flex items-center gap-2 min-w-0 text-[12.5px]">
          <span className="text-subtle-foreground font-medium shrink-0">Studio</span>
          <ChevronRight className="w-3.5 h-3.5 text-subtle-foreground/60 shrink-0" />
          <span className="font-semibold text-foreground truncate">
            {generation
              ? `${generation.company} — ${generation.role_title}`
              : "New Tailoring Specification"}
          </span>
          {generation && (
            <Badge variant="emerald" className="ml-1 shrink-0">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
              <span className="tabular-nums">{generation.page_count}</span> Page Verified
            </Badge>
          )}
          {recompiling && (
            <span className="inline-flex items-center gap-1 text-[11px] text-subtle-foreground ml-1 shrink-0">
              <Loader2 className="w-3 h-3 animate-spin text-primary" />
              Updating...
            </span>
          )}
        </div>

        {/* Canvas Zoom & Export Actions */}
        <div className="flex items-center gap-2 shrink-0">
          <div className="hidden sm:flex items-center p-0.5 rounded-md bg-surface-1 border border-border">
            {(["fit", "90", "100", "110"] as ZoomMode[]).map((z) => (
              <button
                key={z}
                type="button"
                onClick={() => setZoomMode(z)}
                className={`px-2 py-0.5 rounded-[4px] font-mono text-[10.5px] transition-colors cursor-pointer ${
                  zoomMode === z
                    ? "bg-surface-3 text-foreground font-semibold"
                    : "text-subtle-foreground hover:text-foreground"
                }`}
              >
                {z === "fit" ? "Fit" : `${z}%`}
              </button>
            ))}
          </div>

          {generation?.folder_name && (
            <Button
              variant="ghost"
              size="xs"
              onClick={() => api.openHistoryFolder(generation.folder_name)}
              title="Reveal archive folder in Explorer"
            >
              <FolderOpen className="w-3.5 h-3.5" />
              <span className="hidden md:inline">Folder</span>
            </Button>
          )}

          <a
            href={generation?.pdf_url || "#"}
            target="_blank"
            rel="noreferrer"
            download={generation?.pdf_filename}
            className={!generation?.pdf_url ? "pointer-events-none opacity-40" : ""}
          >
            <Button variant="secondary" size="xs">
              <Download className="w-3.5 h-3.5 text-primary" />
              Export PDF
            </Button>
          </a>
        </div>
      </header>

      {/* SPLIT WORKSPACE BODY */}
      <div className="flex-1 flex flex-col lg:flex-row min-h-0 overflow-hidden">
        {/* LEFT INSPECTOR PANE */}
        <aside className="w-full lg:w-[396px] xl:w-[416px] border-b lg:border-b-0 lg:border-r border-border bg-workspace flex flex-col shrink-0 min-h-0">
          {/* Linear Underline Tabs */}
          <div className="h-9.5 px-4 border-b border-border flex items-center gap-4 shrink-0 bg-surface-1/35">
            {inspectorTabs.map((t) => {
              const active = tab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id)}
                  className={`relative h-full flex items-center gap-1.5 text-[12px] font-medium transition-colors cursor-pointer ${
                    active ? "text-foreground" : "text-subtle-foreground hover:text-foreground"
                  }`}
                >
                  <span>{t.label}</span>
                  {t.count && (
                    <span
                      className={`font-mono text-[10px] px-1.5 py-0.1 rounded tabular-nums ${
                        active && t.id === "telemetry"
                          ? "bg-[var(--brand-soft)] text-[var(--brand-text)] font-semibold"
                          : "bg-surface-2 text-subtle-foreground"
                      }`}
                    >
                      {t.count}
                    </span>
                  )}
                  {active && (
                    <motion.span
                      layoutId="studio-tab-underline"
                      className="absolute left-0 right-0 bottom-0 h-[2px] bg-primary rounded-t-full"
                      transition={{ type: "spring", stiffness: 450, damping: 35 }}
                    />
                  )}
                </button>
              );
            })}
          </div>

          {/* Scrollable Inspector Content */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {tab === "brief" && (
              <>
                {/* Target Job Source & Editor */}
                <section className="space-y-2">
                  <div className="flex items-center justify-between">
                    <label className="text-[12px] font-medium text-foreground">
                      Job Description
                    </label>
                    <div className="inline-flex p-0.5 rounded-md bg-surface-2 border border-border">
                      {(
                        [
                          { id: "paste", label: "Text" },
                          { id: "url", label: "URL" },
                          { id: "samples", label: "Presets" },
                        ] as const
                      ).map((mode) => (
                        <button
                          key={mode.id}
                          type="button"
                          onClick={() => setInputMode(mode.id)}
                          className={`px-2 py-0.5 rounded-[4px] text-[11px] font-medium transition-colors cursor-pointer ${
                            inputMode === mode.id
                              ? "bg-surface-1 text-foreground shadow-2xs"
                              : "text-subtle-foreground hover:text-foreground"
                          }`}
                        >
                          {mode.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  {inputMode === "paste" && (
                    <div
                      onDragOver={(e) => {
                        e.preventDefault();
                        setDragOver(true);
                      }}
                      onDragLeave={() => setDragOver(false)}
                      onDrop={(e) => {
                        e.preventDefault();
                        setDragOver(false);
                        const file = e.dataTransfer.files?.[0];
                        if (file) file.text().then(onJobTextChange);
                      }}
                      className={`relative rounded-lg transition-all ${
                        dragOver ? "ring-2 ring-primary/40 bg-primary/5" : ""
                      }`}
                    >
                      <Textarea
                        rows={8}
                        value={jobText}
                        onChange={(e) => onJobTextChange(e.target.value)}
                        placeholder="Paste job posting responsibilities & qualifications, or drop a .txt / .md file..."
                        className="rounded-lg text-[12px] leading-[1.55]"
                      />
                      <div className="mt-1.5 flex items-center justify-between text-[11px] text-subtle-foreground">
                        <span className="flex items-center gap-1.5">
                          <UploadCloud className="w-3 h-3" />
                          Drop <code className="font-mono">.txt</code> or edit inline
                        </span>
                        <span className="font-mono tabular-nums">
                          {jobText.trim().length.toLocaleString()} chars
                        </span>
                      </div>
                    </div>
                  )}

                  {inputMode === "url" && (
                    <div className="space-y-1.5 p-3 rounded-lg border border-border bg-surface-1">
                      <div className="flex items-center gap-1.5 text-[11.5px] font-medium text-muted-foreground mb-1">
                        <Link2 className="w-3.5 h-3.5" /> Public Job Posting URL
                      </div>
                      <Input
                        type="url"
                        value={jobUrl}
                        onChange={(e) => setJobUrl(e.target.value)}
                        placeholder="https://company.com/careers/role"
                      />
                      <p className="text-[11px] text-subtle-foreground leading-relaxed pt-0.5">
                        Extracts main posting copy automatically. For login-protected boards, switch
                        to Text mode.
                      </p>
                    </div>
                  )}

                  {inputMode === "samples" && (
                    <div className="space-y-1.5">
                      {(meta?.samples || []).map((s) => (
                        <button
                          key={s.id}
                          type="button"
                          onClick={() => {
                            onJobTextChange(s.content);
                            setInputMode("paste");
                          }}
                          className="group w-full flex items-center justify-between gap-2 px-3 py-2.5 rounded-lg border border-border bg-surface-1 hover:bg-surface-2 hover:border-border-strong text-left transition-colors cursor-pointer"
                        >
                          <div className="min-w-0">
                            <div className="text-[12.5px] font-medium text-foreground truncate">
                              {s.label}
                            </div>
                            <div className="text-[11px] text-subtle-foreground truncate mt-0.5">
                              {s.content.split("\n")[0]}
                            </div>
                          </div>
                          <ArrowUpRight className="w-3.5 h-3.5 text-subtle-foreground group-hover:text-primary shrink-0 transition-colors" />
                        </button>
                      ))}
                    </div>
                  )}
                </section>

                {/* Template Selection Cards */}
                <section className="space-y-2 pt-1">
                  <div className="flex items-center justify-between">
                    <label className="text-[12px] font-medium text-foreground">
                      Document Layout
                    </label>
                    <span className="text-[11px] font-mono text-subtle-foreground">
                      US Letter · 1p
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    {(meta?.templates || ["editorial_ribbon", "executive_split"]).map((tpl) => {
                      const info = TEMPLATE_META[tpl] || {
                        name: tpl.replaceAll("_", " "),
                        desc: "1-page editorial PDF",
                        svg: <div className="w-7 h-9 bg-white border border-border" />,
                      };
                      const isActive = templateName === tpl;
                      return (
                        <button
                          key={tpl}
                          type="button"
                          onClick={() => {
                            onTemplateNameChange(tpl);
                            if (generation) handleRecompile(tpl, bulletAngles, summaryAngle);
                          }}
                          className="relative flex items-center gap-2.5 p-2.5 rounded-lg border border-border bg-surface-1 hover:bg-surface-2/70 text-left transition-colors cursor-pointer"
                        >
                          <BorderBeam active={isActive} />
                          {info.svg}
                          <div className="min-w-0 flex-1">
                            <div className="flex items-center justify-between gap-1">
                              <span className="text-[12px] font-semibold truncate">
                                {info.name}
                              </span>
                              {isActive && <Check className="w-3 h-3 text-primary shrink-0" />}
                            </div>
                            <div className="text-[10.5px] text-subtle-foreground truncate mt-0.5">
                              {info.desc}
                            </div>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </section>

                {/* Linear Properties Group: Profile & Engine */}
                <section className="rounded-lg border border-border bg-surface-1 divide-y divide-border-subtle">
                  <div className="px-3 py-2 flex items-center justify-between gap-3">
                    <span className="text-[12px] text-muted-foreground shrink-0">Profile</span>
                    <Select
                      value={selectedProfile}
                      onChange={(e) => onSelectProfile(e.target.value)}
                      className="h-7 max-w-[215px] bg-surface-2 border-border text-[11.5px]"
                    >
                      {(meta?.profiles || []).map((p) => (
                        <option key={p.path} value={p.path}>
                          {p.name} {p.is_private === "True" ? "(Private)" : "(Demo)"}
                        </option>
                      ))}
                    </Select>
                  </div>

                  <div className="px-3 py-2 flex items-center justify-between gap-3">
                    <span className="text-[12px] text-muted-foreground shrink-0">Scoring Mode</span>
                    <div className="inline-flex p-0.5 rounded-md bg-surface-2 border border-border">
                      {(
                        [
                          { id: "auto", label: "Auto" },
                          { id: "offline", label: "Deterministic" },
                        ] as const
                      ).map((m) => (
                        <button
                          key={m.id}
                          type="button"
                          onClick={() => setEngineMode(m.id)}
                          className={`px-2.5 py-0.5 rounded-[4px] text-[11px] font-medium transition-colors cursor-pointer ${
                            engineMode === m.id
                              ? "bg-surface-1 text-foreground shadow-2xs"
                              : "text-subtle-foreground hover:text-foreground"
                          }`}
                        >
                          {m.label}
                        </button>
                      ))}
                    </div>
                  </div>
                </section>

                {error && (
                  <div className="p-2.5 rounded-lg bg-[var(--brand-soft)] border border-primary/30 text-[12px] text-foreground flex items-start gap-2">
                    <AlertCircle className="w-4 h-4 text-primary shrink-0 mt-0.5" />
                    <span>{error}</span>
                  </div>
                )}
              </>
            )}

            {tab === "telemetry" && (
              <>
                {!generation ? (
                  <div className="py-14 text-center space-y-2">
                    <FileText className="w-7 h-7 mx-auto text-subtle-foreground/50" />
                    <p className="text-[12.5px] text-muted-foreground">No active telemetry yet</p>
                    <p className="text-[11.5px] text-subtle-foreground max-w-[240px] mx-auto">
                      Compile a resume from the Brief tab to inspect fit metrics, pillar weights,
                      and missing skill gaps.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {/* Vercel-style 3-Cell Telemetry Strip */}
                    <div className="grid grid-cols-3 divide-x divide-border-subtle rounded-lg border border-border bg-surface-1 overflow-hidden">
                      <div className="p-3 space-y-1">
                        <div className="text-[11px] text-subtle-foreground">Overall Fit</div>
                        <div className="text-[18px] font-semibold tracking-tight leading-none tabular-nums">
                          <NumberTicker value={generation.gap_report.overall_match_score} />
                        </div>
                        <div className="h-1 w-full rounded-full bg-surface-3 overflow-hidden mt-1.5">
                          <div
                            className="h-full bg-primary rounded-full"
                            style={{
                              width: `${Math.min(100, generation.gap_report.overall_match_score)}%`,
                            }}
                          />
                        </div>
                      </div>

                      <div className="p-3 space-y-1">
                        <div className="text-[11px] text-subtle-foreground">Required</div>
                        <div className="text-[18px] font-semibold font-mono tabular-nums tracking-tight leading-none">
                          {generation.gap_report.required_coverage_pct}%
                        </div>
                        <div className="text-[10.5px] text-subtle-foreground pt-0.5">
                          Coverage rate
                        </div>
                      </div>

                      <div className="p-3 space-y-1">
                        <div className="text-[11px] text-subtle-foreground">Framing</div>
                        <div className="text-[14px] font-semibold capitalize leading-tight pt-0.5 truncate">
                          {generation.job_analysis.preferred_angle}
                        </div>
                        <div className="text-[10.5px] font-mono text-subtle-foreground capitalize">
                          {generation.job_analysis.seniority_level} level
                        </div>
                      </div>
                    </div>

                    {/* Seniority Fit Advisory */}
                    <div className="px-3 py-2 rounded-lg border border-border bg-surface-1/70 text-[11.5px] text-muted-foreground leading-relaxed">
                      {generation.gap_report.seniority_fit}
                    </div>

                    {/* Pillar Weight Distribution */}
                    <div className="p-3.5 rounded-lg border border-border bg-surface-1 space-y-2.5">
                      <div className="flex items-center justify-between">
                        <span className="text-[12px] font-medium text-foreground">
                          Pillar Relevance Distribution
                        </span>
                        <span className="text-[10.5px] font-mono text-subtle-foreground">
                          JD Weight
                        </span>
                      </div>
                      <div className="space-y-2">
                        {Object.entries(generation.job_analysis.pillar_weights || {})
                          .sort((a, b) => b[1] - a[1])
                          .slice(0, 5)
                          .map(([pillar, weight]) => (
                            <div
                              key={pillar}
                              className="grid grid-cols-[88px_1fr_36px] items-center gap-2.5 text-[12px]"
                            >
                              <span className="capitalize text-muted-foreground truncate">
                                {pillar}
                              </span>
                              <div className="h-1.5 rounded-full bg-surface-3 overflow-hidden">
                                <div
                                  className="h-full rounded-full bg-gradient-to-r from-crimson to-primary"
                                  style={{ width: `${Math.round(weight * 100)}%` }}
                                />
                              </div>
                              <span className="text-right font-mono text-[11px] tabular-nums text-muted-foreground">
                                {Math.round(weight * 100)}%
                              </span>
                            </div>
                          ))}
                      </div>
                    </div>

                    {/* Verified Skill Evidence */}
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-[12px]">
                        <span className="font-medium text-foreground">Verified in Profile</span>
                        <span className="font-mono text-[11px] text-subtle-foreground">
                          {deduplicatedMatches.length} matched
                        </span>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {deduplicatedMatches.map((m) => (
                          <span
                            key={m.skill}
                            title={`JD terms: ${Array.from(m.terms).join(
                              ", "
                            )}\nEvidence: ${Array.from(m.evidence).join(", ")}`}
                            className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md bg-surface-1 border border-border text-[11.5px] text-foreground hover:border-border-strong transition-colors"
                          >
                            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 shrink-0" />
                            {m.skill}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* Gap Detector */}
                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-[12px]">
                        <span className="font-medium text-foreground">Detected Skill Gaps</span>
                        <span className="font-mono text-[11px] text-subtle-foreground">
                          {generation.gap_report.missing_skills.length} missing
                        </span>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {generation.gap_report.missing_skills.length === 0 ? (
                          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-emerald-500/10 border border-emerald-500/25 text-[11.5px] text-emerald-500">
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            All extracted requirements covered
                          </span>
                        ) : (
                          generation.gap_report.missing_skills.map((ms) => (
                            <span
                              key={ms.term}
                              title={ms.recommendation}
                              className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md bg-[var(--brand-soft)] border border-primary/25 text-[11.5px] text-foreground"
                            >
                              <span className="w-1.5 h-1.5 rounded-full bg-primary shrink-0" />
                              <span>{ms.term}</span>
                              <span className="text-[10px] font-mono text-subtle-foreground">
                                {ms.priority === "required" ? "req" : "pref"}
                              </span>
                            </span>
                          ))
                        )}
                      </div>
                    </div>
                  </div>
                )}
              </>
            )}

            {tab === "tuner" && (
              <>
                {!generation ? (
                  <div className="py-14 text-center space-y-2">
                    <SlidersHorizontal className="w-7 h-7 mx-auto text-subtle-foreground/50" />
                    <p className="text-[12.5px] text-muted-foreground">Angle Tuner inactive</p>
                    <p className="text-[11.5px] text-subtle-foreground max-w-[240px] mx-auto">
                      Generate a tailored resume first to interactively swap summary and achievement
                      framing angles.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {/* Summary Angle Switcher */}
                    <div className="p-3 rounded-lg border border-border bg-surface-1 space-y-2">
                      <div className="flex items-center justify-between gap-2 flex-wrap">
                        <span className="text-[12px] font-medium text-foreground">
                          Executive Summary Angle
                        </span>
                        <div className="inline-flex flex-wrap gap-0.5 p-0.5 rounded-md bg-surface-2 border border-border">
                          {Object.keys(generation.summary_angles || {}).map((key) => {
                            const isAct = summaryAngle
                              ? summaryAngle === key
                              : generation.tailored_cv.professional_summary.startsWith(
                                  (generation.summary_angles[key] || "").slice(0, 24)
                                );
                            return (
                              <button
                                key={key}
                                type="button"
                                onClick={() => {
                                  setSummaryAngle(key);
                                  handleRecompile(templateName, bulletAngles, key);
                                }}
                                className={`px-2 py-0.5 rounded-[4px] text-[10.5px] font-medium capitalize transition-colors cursor-pointer ${
                                  isAct
                                    ? "bg-primary text-white font-semibold"
                                    : "text-subtle-foreground hover:text-foreground"
                                }`}
                              >
                                {key}
                              </button>
                            );
                          })}
                        </div>
                      </div>
                      <p className="text-[11.5px] leading-relaxed text-muted-foreground">
                        {generation.tailored_cv.professional_summary}
                      </p>
                    </div>

                    {/* Per-Bullet Framing Switcher */}
                    <div className="space-y-2">
                      <div className="text-[11.5px] font-medium text-subtle-foreground">
                        Selected Accomplishments
                      </div>
                      {generation.tailored_cv.experiences.flatMap((exp) =>
                        exp.bullets.map((b) => {
                          const avail = Object.keys(
                            generation.achievement_variants?.[b.achievement_id] || {}
                          );
                          return (
                            <div
                              key={b.achievement_id}
                              className="p-3 rounded-lg border border-border bg-surface-1 space-y-2"
                            >
                              <div className="flex items-center justify-between gap-2 flex-wrap">
                                <div className="min-w-0">
                                  <div className="text-[11.5px] font-semibold text-foreground truncate">
                                    {exp.company}
                                  </div>
                                  <div className="text-[10px] font-mono text-subtle-foreground truncate">
                                    {b.achievement_id}
                                  </div>
                                </div>
                                {avail.length > 0 && (
                                  <div className="inline-flex flex-wrap gap-0.5 p-0.5 rounded-md bg-surface-2 border border-border">
                                    {avail.map((ang) => (
                                      <button
                                        key={ang}
                                        type="button"
                                        onClick={() => {
                                          const next = {
                                            ...bulletAngles,
                                            [b.achievement_id]: ang,
                                          };
                                          setBulletAngles(next);
                                          handleRecompile(templateName, next, summaryAngle);
                                        }}
                                        className={`px-2 py-0.5 rounded-[4px] text-[10.5px] font-medium capitalize transition-colors cursor-pointer ${
                                          b.variant_angle === ang
                                            ? "bg-primary text-white font-semibold"
                                            : "text-subtle-foreground hover:text-foreground"
                                        }`}
                                      >
                                        {ang}
                                      </button>
                                    ))}
                                  </div>
                                )}
                              </div>
                              <p className="text-[11.5px] leading-relaxed text-muted-foreground">
                                {b.text}
                              </p>
                            </div>
                          );
                        })
                      )}
                    </div>
                  </div>
                )}
              </>
            )}

            {tab === "guardrails" && (
              <>
                {!generation ? (
                  <div className="py-14 text-center space-y-2">
                    <ShieldCheck className="w-7 h-7 mx-auto text-subtle-foreground/50" />
                    <p className="text-[12.5px] text-muted-foreground">No audit log yet</p>
                    <p className="text-[11.5px] text-subtle-foreground max-w-[240px] mx-auto">
                      Anti-hallucination verification and 1-page character budget checks run on
                      every compile.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    <div className="rounded-lg border border-border bg-surface-1 divide-y divide-border-subtle">
                      <div className="p-3 flex items-center justify-between text-[12px]">
                        <span className="flex items-center gap-2 font-medium">
                          <ShieldCheck className="w-4 h-4 text-emerald-500" />
                          Anti-Hallucination Schema
                        </span>
                        <Badge variant={generation.guardrail_report.passed ? "emerald" : "default"}>
                          {generation.guardrail_report.passed ? "Passed" : "Violation"}
                        </Badge>
                      </div>
                      <div className="p-3 flex items-center justify-between text-[12px]">
                        <span className="text-muted-foreground">Page Count Enforcement</span>
                        <span className="font-mono font-semibold tabular-nums">
                          {generation.page_count} / 1 page
                        </span>
                      </div>
                      <div className="p-3 flex items-center justify-between text-[12px]">
                        <span className="text-muted-foreground">Tailoring Engine</span>
                        <span className="font-mono capitalize">
                          {generation.tailored_cv.tailoring_mode}
                        </span>
                      </div>
                      <div className="p-3 space-y-1.5">
                        <div className="flex items-center justify-between text-[12px]">
                          <span className="text-muted-foreground">1-Page Density Budget</span>
                          <span className="font-mono text-[11px] tabular-nums">
                            {generation.guardrail_report.total_characters.toLocaleString()} / 3,200
                            chars
                          </span>
                        </div>
                        <div className="h-1.5 rounded-full bg-surface-3 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-emerald-500"
                            style={{ width: `${charBudgetPct}%` }}
                          />
                        </div>
                      </div>
                    </div>

                    <div className="space-y-2">
                      <div className="text-[11.5px] font-medium text-subtle-foreground">
                        Grounded Achievement Trace (
                        {generation.guardrail_report.verified_achievement_ids.length})
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {generation.guardrail_report.verified_achievement_ids.map((id) => (
                          <span
                            key={id}
                            className="px-2 py-0.5 rounded bg-surface-1 border border-border font-mono text-[10.5px] text-muted-foreground"
                          >
                            {id}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>

          {/* PINNED COMPILE FOOTER */}
          <div className="p-3 border-t border-border bg-surface-1/50 shrink-0">
            {tab === "brief" || !generation ? (
              <Button
                className="w-full justify-between px-3.5"
                size="lg"
                disabled={loading}
                onClick={handleGenerate}
              >
                <span className="flex items-center gap-2">
                  {loading ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Sparkles className="w-4 h-4" />
                  )}
                  <span>
                    {loading ? "Scoring & Compiling PDF..." : "Tailor & Compile 1-Page CV"}
                  </span>
                </span>
                {!loading && (
                  <Kbd className="bg-black/25 border-white/20 text-white/90">Ctrl ↵</Kbd>
                )}
              </Button>
            ) : (
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-mono text-subtle-foreground truncate">
                  {generation.pdf_filename}
                </span>
                <Button
                  variant="secondary"
                  size="xs"
                  disabled={loading}
                  onClick={handleGenerate}
                >
                  {loading ? (
                    <Loader2 className="w-3 h-3 animate-spin" />
                  ) : (
                    <Sparkles className="w-3 h-3 text-primary" />
                  )}
                  Recompile
                </Button>
              </div>
            )}
          </div>
        </aside>

        {/* RIGHT ARCHITECTURAL DRAFTING STAGE - ISOLATED PRINT CANVAS */}
        <section
          ref={stageRef}
          className="flex-1 stage-grid overflow-auto flex items-center justify-center p-5 min-w-0 min-h-0"
        >
          <div
            style={{
              width: `${Math.round(816 * activeScale)}px`,
              height: `${Math.round(1056 * activeScale)}px`,
              boxShadow: "var(--paper-shadow)",
            }}
            className="stage-paper rounded-[2px] relative overflow-hidden shrink-0 transition-craft"
          >
            {!generation ? (
              <div className="absolute inset-0 flex flex-col items-center justify-center text-center p-10 text-foreground bg-white">
                {/* Architectural Registration Marks */}
                <span className="absolute top-5 left-5 w-4 h-4 border-t border-l border-border" />
                <span className="absolute top-5 right-5 w-4 h-4 border-t border-r border-border" />
                <span className="absolute bottom-5 left-5 w-4 h-4 border-b border-l border-border" />
                <span className="absolute bottom-5 right-5 w-4 h-4 border-b border-r border-border" />

                <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center mb-4 shadow-sm overflow-hidden specular-primary">
                  <svg viewBox="0 0 24 24" className="w-full h-full">
                    <rect width="24" height="24" fill="#111111" />
                    <polygon points="13,0 24,0 24,24 7,24" fill="#7C0808" />
                    <polygon points="16.5,0 24,0 24,24 10.5,24" fill="#E31B23" />
                    <path d="M4 6H12.5V8.4H9.4V18.5H6.9V8.4H4V6Z" fill="#FFFFFF" />
                  </svg>
                </div>
                <div className="text-[11px] font-mono uppercase tracking-widest text-primary mb-1 tabular-nums">
                  US Letter &middot; 8.5 &times; 11 in
                </div>
                <h3 className="text-[17px] font-bold tracking-tight text-foreground">
                  Ready to Compile 1-Page Resume
                </h3>
                <p className="text-[12.5px] text-muted-foreground max-w-[300px] mt-1.5 leading-relaxed">
                  Review or paste a target job description in the left inspector, then press{" "}
                  <span className="font-mono font-semibold text-foreground tabular-nums">Ctrl+Enter</span> to
                  generate a guardrailed PDF.
                </p>
              </div>
            ) : (
              <iframe
                title="Live Tailored CV Preview"
                srcDoc={generation.rendered_html}
                style={{ transform: `scale(${activeScale})` }}
                className="w-[816px] h-[1056px] border-0 origin-top-left bg-white"
              />
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
