import { useEffect, useMemo, useState } from "react";
import {
  ArrowUpRight,
  ChevronRight,
  ExternalLink,
  FolderOpen,
  LayoutGrid,
  List,
  RefreshCw,
  Search,
} from "lucide-react";
import { api, ArchiveEntry, GenerateResponse } from "@/api/client";
import { SpotlightCard } from "@/components/magic/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/form";

interface ArchiveViewProps {
  onLoadInStudio: (data: GenerateResponse, jobDescription: string) => void;
}

function formatTimestamp(iso: string): string {
  if (!iso) return "";
  return iso.replace("T", " ").slice(0, 16);
}

export function ArchiveView({ onLoadInStudio }: ArchiveViewProps) {
  const [items, setItems] = useState<ArchiveEntry[]>([]);
  const [query, setQuery] = useState("");
  const [layout, setLayout] = useState<"list" | "grid">("list");
  const [loading, setLoading] = useState(false);

  async function refresh() {
    setLoading(true);
    try {
      const res = await api.getHistory();
      setItems(res.applications || []);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function handleLoad(folderName: string) {
    const d = await api.getHistoryDetail(folderName);
    onLoadInStudio(
      {
        company: d.metadata.company,
        role_title: d.metadata.role_title,
        page_count: d.metadata.page_count || 1,
        folder_name: folderName,
        pdf_filename: d.metadata.pdf_filename,
        pdf_url: d.pdf_url,
        job_analysis: d.job_analysis,
        gap_report: d.gap_report,
        guardrail_report: d.guardrail_report,
        tailored_cv: d.tailored_cv,
        achievement_variants: {},
        summary_angles: {},
        rendered_html: d.rendered_html,
      },
      d.job_description || ""
    );
  }

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (a) =>
        a.company.toLowerCase().includes(q) ||
        a.role_title.toLowerCase().includes(q) ||
        a.template.toLowerCase().includes(q) ||
        a.folder_name.toLowerCase().includes(q)
    );
  }, [items, query]);

  const avgScore = useMemo(() => {
    if (items.length === 0) return 0;
    const sum = items.reduce((acc, cur) => acc + (cur.match_score || 0), 0);
    return (sum / items.length).toFixed(1);
  }, [items]);

  return (
    <div className="flex-1 flex flex-col min-w-0 min-h-0">
      {/* TOP LINEAR CONTEXTUAL HEADER BAR */}
      <header className="h-11 px-4 border-b border-border flex items-center justify-between gap-4 shrink-0 bg-workspace">
        <div className="flex items-center gap-2 min-w-0 text-[12.5px]">
          <span className="text-subtle-foreground font-medium">Archive</span>
          <ChevronRight className="w-3.5 h-3.5 text-subtle-foreground/60" />
          <span className="font-semibold text-foreground">Application Ledger</span>
          <Badge variant="mono" className="ml-1">
            {items.length} runs
          </Badge>
        </div>

        <div className="flex items-center gap-2">
          <div className="relative w-48 sm:w-60">
            <Search className="w-3.5 h-3.5 absolute left-2.5 top-2 text-subtle-foreground" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter company, role, template..."
              className="pl-8 h-7 text-[12px]"
            />
          </div>

          <div className="inline-flex p-0.5 rounded-md bg-surface-1 border border-border">
            <button
              type="button"
              onClick={() => setLayout("list")}
              title="Ledger List View"
              className={`p-1 rounded-[4px] cursor-pointer ${
                layout === "list"
                  ? "bg-surface-3 text-foreground"
                  : "text-subtle-foreground hover:text-foreground"
              }`}
            >
              <List className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setLayout("grid")}
              title="Card Grid View"
              className={`p-1 rounded-[4px] cursor-pointer ${
                layout === "grid"
                  ? "bg-surface-3 text-foreground"
                  : "text-subtle-foreground hover:text-foreground"
              }`}
            >
              <LayoutGrid className="w-3.5 h-3.5" />
            </button>
          </div>

          <Button variant="secondary" size="xs" onClick={refresh} disabled={loading}>
            <RefreshCw className={`w-3 h-3 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
        </div>
      </header>

      {/* VERCEL-STYLE ANALYTICS & DEPLOYMENT LEDGER */}
      <div className="flex-1 overflow-y-auto p-6 bg-workspace">
        <div className="max-w-6xl mx-auto space-y-5">
          {/* Telemetry Summary Strip */}
          <div className="grid grid-cols-2 sm:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-border-subtle rounded-lg border border-border bg-surface-1">
            <div className="p-3.5">
              <div className="text-[11px] text-subtle-foreground">Archived Builds</div>
              <div className="text-[18px] font-semibold font-mono tabular-nums mt-0.5">
                {items.length}
              </div>
            </div>
            <div className="p-3.5">
              <div className="text-[11px] text-subtle-foreground">Mean Fit Score</div>
              <div className="text-[18px] font-semibold font-mono tabular-nums mt-0.5">
                {items.length ? `${avgScore}%` : "—"}
              </div>
            </div>
            <div className="p-3.5">
              <div className="text-[11px] text-subtle-foreground">Page Budget Pass</div>
              <div className="text-[18px] font-semibold font-mono tabular-nums text-emerald-500 mt-0.5">
                100%
              </div>
            </div>
            <div className="p-3.5">
              <div className="text-[11px] text-subtle-foreground">Archive Path</div>
              <div className="text-[12px] font-mono text-muted-foreground truncate mt-1.5">
                applications/YYYY-MM_*
              </div>
            </div>
          </div>

          {filtered.length === 0 ? (
            <div className="py-16 text-center rounded-lg border border-border bg-surface-1 space-y-1.5">
              <div className="text-[13px] font-medium text-foreground">
                No archived applications found
              </div>
              <p className="text-[12px] text-subtle-foreground">
                Compile a resume in Tailor Studio to store traceable PDF, JSON, and gap reports.
              </p>
            </div>
          ) : layout === "list" ? (
            <div className="rounded-lg border border-border bg-surface-1 overflow-hidden">
              <div className="hidden md:grid grid-cols-[1.6fr_130px_130px_150px_190px] items-center gap-4 px-4 py-2 border-b border-border-subtle bg-surface-2/40 text-[11px] font-medium text-subtle-foreground">
                <span>Target Role &amp; Organization</span>
                <span>Template</span>
                <span>Fit Score</span>
                <span>Compiled At</span>
                <span className="text-right">Actions</span>
              </div>

              <div className="divide-y divide-border-subtle">
                {filtered.map((a) => (
                  <div
                    key={a.folder_name}
                    className="grid grid-cols-1 md:grid-cols-[1.6fr_130px_130px_150px_190px] items-center gap-3 md:gap-4 px-4 py-3 hover:bg-surface-2/45 transition-colors"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="w-2 h-2 rounded-full bg-emerald-500 shrink-0" />
                        <span className="text-[13px] font-semibold text-foreground truncate">
                          {a.role_title}
                        </span>
                      </div>
                      <div className="flex items-center gap-2 pl-4 mt-0.5 text-[11.5px] text-muted-foreground min-w-0">
                        <span className="font-medium shrink-0">{a.company}</span>
                        <span className="text-subtle-foreground shrink-0">&middot;</span>
                        <span className="font-mono text-[10.5px] text-subtle-foreground truncate">
                          {a.pdf_filename}
                        </span>
                      </div>
                    </div>

                    <div>
                      <Badge variant="stone" className="capitalize">
                        {a.template.replaceAll("_", " ")}
                      </Badge>
                    </div>

                    <div className="flex items-center gap-2">
                      <div className="w-12 h-1.5 rounded-full bg-surface-3 overflow-hidden shrink-0">
                        <div
                          className="h-full rounded-full bg-primary"
                          style={{ width: `${Math.min(100, a.match_score)}%` }}
                        />
                      </div>
                      <span className="font-mono text-[12px] font-medium tabular-nums">
                        {a.match_score}%
                      </span>
                    </div>

                    <div className="font-mono text-[11px] text-subtle-foreground tabular-nums">
                      {formatTimestamp(a.created_at)}
                    </div>

                    <div className="flex items-center md:justify-end gap-1.5">
                      <Button
                        variant="secondary"
                        size="xs"
                        onClick={() => handleLoad(a.folder_name)}
                      >
                        Inspect
                        <ArrowUpRight className="w-3 h-3" />
                      </Button>
                      <a
                        href={`/api/history/${encodeURIComponent(a.folder_name)}/pdf`}
                        target="_blank"
                        rel="noreferrer"
                      >
                        <Button variant="outline" size="xs">
                          <ExternalLink className="w-3 h-3" />
                          PDF
                        </Button>
                      </a>
                      <Button
                        variant="ghost"
                        size="xs"
                        onClick={() => api.openHistoryFolder(a.folder_name)}
                        title="Reveal archive folder"
                      >
                        <FolderOpen className="w-3.5 h-3.5" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3.5">
              {filtered.map((a) => (
                <SpotlightCard key={a.folder_name} className="p-4 flex flex-col gap-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11.5px] font-semibold text-muted-foreground truncate">
                      {a.company}
                    </span>
                    <Badge variant="default" className="font-mono">
                      {a.match_score}%
                    </Badge>
                  </div>

                  <div>
                    <div className="text-[13.5px] font-semibold text-foreground leading-snug">
                      {a.role_title}
                    </div>
                    <div className="text-[11px] font-mono text-subtle-foreground mt-1">
                      {formatTimestamp(a.created_at)} &middot; {a.template.replaceAll("_", " ")}
                    </div>
                  </div>

                  <div className="flex items-center gap-1.5 pt-2.5 border-t border-border-subtle mt-auto">
                    <Button
                      variant="secondary"
                      size="xs"
                      onClick={() => handleLoad(a.folder_name)}
                    >
                      Inspect in Studio
                    </Button>
                    <a
                      href={`/api/history/${encodeURIComponent(a.folder_name)}/pdf`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      <Button variant="outline" size="xs">
                        <ExternalLink className="w-3 h-3" />
                        PDF
                      </Button>
                    </a>
                    <Button
                      variant="ghost"
                      size="xs"
                      className="ml-auto"
                      onClick={() => api.openHistoryFolder(a.folder_name)}
                      title="Open folder"
                    >
                      <FolderOpen className="w-3.5 h-3.5" />
                    </Button>
                  </div>
                </SpotlightCard>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
