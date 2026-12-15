import { ReactNode, useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Archive,
  Command,
  Layers,
  Lock,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  Sparkles,
  Sun,
  User,
} from "lucide-react";
import {
  api,
  GenerateResponse,
  MetaResponse,
  ProfileSummaryResponse,
  SampleJob,
} from "@/api/client";
import { ArchiveView } from "@/components/ArchiveView";
import { CommandPalette } from "@/components/CommandPalette";
import { ProfileView } from "@/components/ProfileView";
import { StudioView } from "@/components/StudioView";
import { Kbd } from "@/components/ui/kbd";

type ViewName = "studio" | "profile" | "archive";

export function App() {
  const [theme, setTheme] = useState<"dark" | "light">(() => {
    return (localStorage.getItem("totailor-theme") as "dark" | "light") || "dark";
  });
  const [view, setView] = useState<ViewName>("studio");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);

  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [selectedProfile, setSelectedProfile] = useState("");
  const [profileSummary, setProfileSummary] = useState<ProfileSummaryResponse | null>(null);
  const [archiveCount, setArchiveCount] = useState<number>(0);

  const [jobText, setJobText] = useState("");
  const [templateName, setTemplateName] = useState("editorial_ribbon");
  const [generation, setGeneration] = useState<GenerateResponse | null>(null);

  const compileTriggerRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    const root = document.documentElement;
    root.classList.remove("dark", "light");
    root.classList.add(theme);
    localStorage.setItem("totailor-theme", theme);
  }, [theme]);

  const refreshArchiveCount = useCallback(() => {
    api
      .getHistory()
      .then((res) => setArchiveCount(res.applications?.length || 0))
      .catch(() => {});
  }, []);

  const refreshMeta = useCallback(async () => {
    const m = await api.getMeta();
    setMeta(m);
    setSelectedProfile((prev) => prev || m.default_profile);
    setJobText((prev) => (prev || (m.samples.length > 0 ? m.samples[0].content : "")));
    refreshArchiveCount();
  }, [refreshArchiveCount]);

  useEffect(() => {
    refreshMeta();
  }, [refreshMeta]);

  useEffect(() => {
    if (!selectedProfile) return;
    api
      .getProfileSummary(selectedProfile)
      .then(setProfileSummary)
      .catch(() => setProfileSummary(null));
  }, [selectedProfile]);

  // Global Linear/Raycast keyboard shortcuts
  useEffect(() => {
    function handleGlobalKey(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((prev) => !prev);
      } else if (e.altKey && e.key === "1") {
        e.preventDefault();
        setView("studio");
      } else if (e.altKey && e.key === "2") {
        e.preventDefault();
        setView("profile");
      } else if (e.altKey && e.key === "3") {
        e.preventDefault();
        setView("archive");
      }
    }
    window.addEventListener("keydown", handleGlobalKey);
    return () => window.removeEventListener("keydown", handleGlobalKey);
  }, []);

  const navItems: {
    id: ViewName;
    label: string;
    icon: ReactNode;
    badge?: string;
  }[] = [
    {
      id: "studio",
      label: "Tailor Studio",
      icon: <Layers className="w-4 h-4 shrink-0" />,
      badge: generation ? `${Math.round(generation.gap_report.overall_match_score)}%` : undefined,
    },
    {
      id: "profile",
      label: "Master Profile",
      icon: <User className="w-4 h-4 shrink-0" />,
      badge: profileSummary
        ? `${profileSummary.counts.experiences + profileSummary.counts.projects}`
        : undefined,
    },
    {
      id: "archive",
      label: "Archive",
      icon: <Archive className="w-4 h-4 shrink-0" />,
      badge: archiveCount > 0 ? `${archiveCount}` : undefined,
    },
  ];

  return (
    <div className="h-screen w-screen flex bg-app-frame text-foreground overflow-hidden select-none">
      {/* LINEAR-STYLE LEFT APPLICATION SIDEBAR */}
      <aside
        className={`${
          sidebarCollapsed ? "w-[56px]" : "w-[228px]"
        } shrink-0 flex flex-col justify-between py-2.5 px-2 transition-[width] duration-200 ease-out`}
      >
        {/* Top Section: Workspace Header + Command Search + Primary Nav */}
        <div className="space-y-3">
          {/* Brand & Collapse Header */}
          <div className="flex items-center justify-between px-1.5 h-8">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="relative w-6 h-6 rounded-[6px] bg-[#111111] border border-white/15 flex items-center justify-center shrink-0 overflow-hidden shadow-sm">
                <svg viewBox="0 0 24 24" className="w-full h-full">
                  <rect width="24" height="24" fill="#111111" />
                  <polygon points="13,0 24,0 24,24 7,24" fill="#7C0808" />
                  <polygon points="16.5,0 24,0 24,24 10.5,24" fill="#E31B23" />
                  <polygon points="20,0 21.5,0 15.5,24 14,24" fill="#FFFFFF" />
                  <path d="M3.5 5.5H12.5V8H9.2V18.5H6.6V8H3.5V5.5Z" fill="#FFFFFF" />
                </svg>
              </div>
              {!sidebarCollapsed && (
                <div className="flex items-center gap-1.5 min-w-0">
                  <span className="text-[13px] font-semibold tracking-tight truncate">
                    ToTailor
                  </span>
                  <span className="text-[10px] font-mono text-subtle-foreground px-1 py-0.2 rounded bg-surface-2 border border-border">
                    Studio
                  </span>
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={() => setSidebarCollapsed((c) => !c)}
              title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
              className="w-6 h-6 rounded-md flex items-center justify-center text-subtle-foreground hover:text-foreground hover:bg-surface-2/70 transition-colors cursor-pointer shrink-0"
            >
              {sidebarCollapsed ? (
                <PanelLeftOpen className="w-3.5 h-3.5" />
              ) : (
                <PanelLeftClose className="w-3.5 h-3.5" />
              )}
            </button>
          </div>

          {/* Raycast Quick Command Trigger */}
          <button
            type="button"
            onClick={() => setPaletteOpen(true)}
            title="Open Command Palette (Ctrl+K)"
            className={`w-full flex items-center ${
              sidebarCollapsed ? "justify-center px-0" : "justify-between px-2.5"
            } h-8 rounded-md bg-surface-1/80 hover:bg-surface-2 border border-border text-[12px] text-subtle-foreground hover:text-foreground transition-colors cursor-pointer`}
          >
            <span className="flex items-center gap-2 truncate">
              <Search className="w-3.5 h-3.5 shrink-0" />
              {!sidebarCollapsed && <span className="truncate">Quick actions...</span>}
            </span>
            {!sidebarCollapsed && <Kbd>Ctrl K</Kbd>}
          </button>

          {/* Workspace Navigation */}
          <nav className="space-y-0.5" aria-label="Workspace Views">
            {!sidebarCollapsed && (
              <div className="px-2 pb-1 text-[10.5px] font-medium text-subtle-foreground">
                Workspace
              </div>
            )}
            {navItems.map((item) => {
              const active = view === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setView(item.id)}
                  title={sidebarCollapsed ? item.label : undefined}
                  className={`relative w-full h-8 flex items-center ${
                    sidebarCollapsed ? "justify-center px-0" : "justify-between px-2.5"
                  } rounded-md text-[12.5px] font-medium transition-colors cursor-pointer ${
                    active
                      ? "bg-surface-2/95 text-foreground shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]"
                      : "text-muted-foreground hover:text-foreground hover:bg-surface-2/50"
                  }`}
                >
                  {active && (
                    <motion.span
                      layoutId="sidebar-active-indicator"
                      className="absolute left-0 top-1.5 bottom-1.5 w-[2.5px] rounded-full bg-primary"
                      transition={{ type: "spring", stiffness: 450, damping: 35 }}
                    />
                  )}
                  <span className="flex items-center gap-2.5 min-w-0">
                    <span className={active ? "text-primary" : "text-subtle-foreground"}>
                      {item.icon}
                    </span>
                    {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
                  </span>
                  {!sidebarCollapsed && item.badge && (
                    <span
                      className={`font-mono text-[10.5px] tabular-nums px-1.5 py-0.2 rounded ${
                        active && item.id === "studio"
                          ? "bg-[var(--brand-soft)] text-[var(--brand-text)] font-semibold"
                          : "text-subtle-foreground bg-surface-3/60"
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* Active Career Database Context Card */}
          {!sidebarCollapsed && profileSummary && (
            <div className="pt-2">
              <div className="px-2 pb-1.5 text-[10.5px] font-medium text-subtle-foreground flex items-center justify-between">
                <span>Active Database</span>
                <span className="inline-flex items-center gap-1 font-mono text-[10px]">
                  {profileSummary.is_example ? (
                    "Demo"
                  ) : (
                    <>
                      <Lock className="w-2.5 h-2.5 text-emerald-500" /> Private
                    </>
                  )}
                </span>
              </div>
              <button
                type="button"
                onClick={() => setView("profile")}
                className="w-full text-left p-2.5 rounded-lg bg-surface-1/75 hover:bg-surface-2/80 border border-border transition-colors cursor-pointer space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[12.5px] font-semibold truncate">
                    {profileSummary.full_name}
                  </span>
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 shrink-0" />
                </div>
                <div className="text-[10.5px] text-subtle-foreground font-mono tabular-nums truncate">
                  {profileSummary.counts.experiences} roles &middot;{" "}
                  {profileSummary.counts.achievements} ach &middot;{" "}
                  {profileSummary.counts.skills} skills
                </div>
              </button>
            </div>
          )}
        </div>

        {/* Bottom Section: Engine Status & Theme Segmented Switch */}
        <div className="space-y-2 pt-2 border-t border-border-subtle">
          {!sidebarCollapsed && (
            <div className="px-2 py-1 flex items-center justify-between text-[11px] text-subtle-foreground">
              <span className="flex items-center gap-1.5 truncate">
                <span
                  className={`w-1.5 h-1.5 rounded-full shrink-0 ${
                    meta?.llm_available ? "bg-emerald-500" : "bg-stone"
                  }`}
                />
                <span className="truncate">
                  {meta?.llm_available ? `LLM (${meta.llm_provider})` : "Deterministic Engine"}
                </span>
              </span>
              <Sparkles className="w-3 h-3 text-subtle-foreground shrink-0" />
            </div>
          )}

          {/* Theme Switcher */}
          {sidebarCollapsed ? (
            <button
              type="button"
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
              title="Toggle theme"
              className="w-full h-8 rounded-md flex items-center justify-center bg-surface-1 border border-border text-muted-foreground hover:text-foreground cursor-pointer"
            >
              {theme === "dark" ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            </button>
          ) : (
            <div className="grid grid-cols-2 p-0.5 rounded-lg bg-surface-1 border border-border">
              {(["dark", "light"] as const).map((t) => {
                const active = theme === t;
                return (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setTheme(t)}
                    className={`relative h-7 rounded-[6px] text-[11.5px] font-medium flex items-center justify-center gap-1.5 transition-colors cursor-pointer ${
                      active ? "text-foreground" : "text-subtle-foreground hover:text-foreground"
                    }`}
                  >
                    {active && (
                      <motion.span
                        layoutId="theme-segment"
                        className="absolute inset-0 rounded-[6px] bg-surface-3/90 border border-border shadow-xs"
                        transition={{ type: "spring", stiffness: 450, damping: 35 }}
                      />
                    )}
                    <span className="relative z-10 flex items-center gap-1.5 capitalize">
                      {t === "dark" ? (
                        <Moon className="w-3 h-3" />
                      ) : (
                        <Sun className="w-3 h-3" />
                      )}
                      {t}
                    </span>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </aside>

      {/* INSET FLOATING LINEAR WORKSPACE PANEL */}
      <main className="flex-1 py-2 pr-2 pl-0 flex min-w-0 min-h-0">
        <div className="flex-1 rounded-[10px] border border-border bg-workspace shadow-sm overflow-hidden flex flex-col min-w-0 min-h-0">
          <AnimatePresence mode="wait">
            <motion.div
              key={view}
              initial={{ opacity: 0, y: 3 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -3 }}
              transition={{ duration: 0.13, ease: "easeOut" }}
              className="flex-1 flex flex-col min-w-0 min-h-0 select-text"
            >
              {view === "studio" && (
                <StudioView
                  meta={meta}
                  selectedProfile={selectedProfile}
                  onSelectProfile={setSelectedProfile}
                  templateName={templateName}
                  onTemplateNameChange={setTemplateName}
                  generation={generation}
                  onGenerationChange={(g) => {
                    setGeneration(g);
                    refreshArchiveCount();
                  }}
                  jobText={jobText}
                  onJobTextChange={setJobText}
                  registerCompileTrigger={(fn) => {
                    compileTriggerRef.current = fn;
                  }}
                />
              )}
              {view === "profile" && (
                <ProfileView selectedProfile={selectedProfile} onProfileSaved={refreshMeta} />
              )}
              {view === "archive" && (
                <ArchiveView
                  onLoadInStudio={(data, jd) => {
                    setGeneration(data);
                    setJobText(jd);
                    setView("studio");
                  }}
                />
              )}
            </motion.div>
          </AnimatePresence>
        </div>
      </main>

      {/* RAYCAST-STYLE COMMAND PALETTE */}
      <CommandPalette
        open={paletteOpen}
        onClose={() => setPaletteOpen(false)}
        theme={theme}
        onToggleTheme={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
        onNavigate={setView}
        onSelectSample={(s: SampleJob) => setJobText(s.content)}
        onSelectTemplate={(tpl: string) => setTemplateName(tpl)}
        onTriggerCompile={() => compileTriggerRef.current?.()}
        samples={meta?.samples || []}
        templates={meta?.templates || ["editorial_ribbon", "executive_split"]}
      />
    </div>
  );
}

export default App;
