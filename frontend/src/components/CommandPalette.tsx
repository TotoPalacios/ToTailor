import { ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Archive,
  Briefcase,
  CornerDownLeft,
  FileText,
  Layers,
  Moon,
  Search,
  Sparkles,
  Sun,
  User,
} from "lucide-react";
import { SampleJob } from "@/api/client";
import { Kbd } from "@/components/ui/kbd";

export interface CommandItem {
  id: string;
  group: string;
  label: string;
  hint?: string;
  shortcut?: string;
  icon: ReactNode;
  onSelect: () => void;
}

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
  theme: "dark" | "light";
  onToggleTheme: () => void;
  onNavigate: (view: "studio" | "profile" | "archive") => void;
  onSelectSample: (sample: SampleJob) => void;
  onSelectTemplate: (tpl: string) => void;
  onTriggerCompile: () => void;
  samples: SampleJob[];
  templates: string[];
}

export function CommandPalette({
  open,
  onClose,
  theme,
  onToggleTheme,
  onNavigate,
  onSelectSample,
  onSelectTemplate,
  onTriggerCompile,
  samples,
  templates,
}: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  const items: CommandItem[] = useMemo(() => {
    const base: CommandItem[] = [
      {
        id: "compile",
        group: "Actions",
        label: "Compile 1-Page Tailored CV",
        hint: "Run pipeline",
        shortcut: "Ctrl ↵",
        icon: <Sparkles className="w-3.5 h-3.5 text-primary" />,
        onSelect: () => {
          onNavigate("studio");
          onTriggerCompile();
        },
      },
      {
        id: "theme",
        group: "Actions",
        label: theme === "dark" ? "Switch to Light Theme (Stone & Ink)" : "Switch to Dark Theme (Carbon Obsidian)",
        hint: "Appearance",
        icon: theme === "dark" ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />,
        onSelect: onToggleTheme,
      },
      {
        id: "nav-studio",
        group: "Navigation",
        label: "Go to Tailor Studio",
        hint: "Drafting workspace",
        shortcut: "Alt 1",
        icon: <Layers className="w-3.5 h-3.5" />,
        onSelect: () => onNavigate("studio"),
      },
      {
        id: "nav-profile",
        group: "Navigation",
        label: "Go to Master Profile",
        hint: "Career database & variants",
        shortcut: "Alt 2",
        icon: <User className="w-3.5 h-3.5" />,
        onSelect: () => onNavigate("profile"),
      },
      {
        id: "nav-archive",
        group: "Navigation",
        label: "Go to Application Archive",
        hint: "Traceable PDF runs",
        shortcut: "Alt 3",
        icon: <Archive className="w-3.5 h-3.5" />,
        onSelect: () => onNavigate("archive"),
      },
    ];

    for (const tpl of templates) {
      base.push({
        id: `tpl-${tpl}`,
        group: "Templates",
        label: `Use Template: ${tpl.replaceAll("_", " ").replace(/\b\w/g, (c) => c.toUpperCase())}`,
        hint: "1-page layout",
        icon: <FileText className="w-3.5 h-3.5" />,
        onSelect: () => {
          onNavigate("studio");
          onSelectTemplate(tpl);
        },
      });
    }

    for (const s of samples) {
      base.push({
        id: `sample-${s.id}`,
        group: "Sample Briefs",
        label: `Load Sample: ${s.label}`,
        hint: "Preset JD",
        icon: <Briefcase className="w-3.5 h-3.5" />,
        onSelect: () => {
          onNavigate("studio");
          onSelectSample(s);
        },
      });
    }

    return base;
  }, [theme, samples, templates, onNavigate, onSelectSample, onSelectTemplate, onToggleTheme, onTriggerCompile]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (i) =>
        i.label.toLowerCase().includes(q) ||
        i.group.toLowerCase().includes(q) ||
        (i.hint && i.hint.toLowerCase().includes(q))
    );
  }, [items, query]);

  useEffect(() => {
    if (open) {
      setQuery("");
      setActiveIndex(0);
      setTimeout(() => inputRef.current?.focus(), 10);
    }
  }, [open]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query]);

  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        setActiveIndex((prev) => (filtered.length ? (prev + 1) % filtered.length : 0));
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setActiveIndex((prev) =>
          filtered.length ? (prev - 1 + filtered.length) % filtered.length : 0
        );
      } else if (e.key === "Enter" && filtered[activeIndex]) {
        e.preventDefault();
        filtered[activeIndex].onSelect();
        onClose();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, filtered, activeIndex, onClose]);

  const grouped = useMemo(() => {
    const map = new Map<string, CommandItem[]>();
    for (const item of filtered) {
      const arr = map.get(item.group) || [];
      arr.push(item);
      map.set(item.group, arr);
    }
    return Array.from(map.entries());
  }, [filtered]);

  let runningIdx = -1;

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.12 }}
          onClick={onClose}
          className="fixed inset-0 z-50 bg-black/55 backdrop-blur-[2px] flex items-start justify-center pt-[13vh] px-4"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.97, y: -6 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.98, y: -4 }}
            transition={{ duration: 0.14, ease: "easeOut" }}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-[540px] rounded-xl border border-border-strong bg-workspace shadow-[0_24px_70px_rgba(0,0,0,0.55)] overflow-hidden"
          >
            <div className="flex items-center gap-2.5 px-3.5 py-2.5 border-b border-border">
              <Search className="w-4 h-4 text-subtle-foreground shrink-0" />
              <input
                ref={inputRef}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Type a command or search views, templates, samples..."
                className="flex-1 bg-transparent text-[13px] text-foreground placeholder:text-subtle-foreground focus:outline-none"
              />
              <Kbd>Esc</Kbd>
            </div>

            <div className="max-h-[340px] overflow-y-auto p-1.5 space-y-2">
              {grouped.length === 0 ? (
                <div className="py-8 text-center text-[12.5px] text-subtle-foreground">
                  No matching commands found.
                </div>
              ) : (
                grouped.map(([groupName, groupItems]) => (
                  <div key={groupName}>
                    <div className="px-2.5 py-1 text-[10.5px] font-semibold uppercase tracking-wider text-subtle-foreground">
                      {groupName}
                    </div>
                    <div className="space-y-0.5">
                      {groupItems.map((item) => {
                        runningIdx += 1;
                        const idx = runningIdx;
                        const isSelected = idx === activeIndex;
                        return (
                          <button
                            key={item.id}
                            type="button"
                            onMouseEnter={() => setActiveIndex(idx)}
                            onClick={() => {
                              item.onSelect();
                              onClose();
                            }}
                            className={`w-full flex items-center justify-between gap-3 px-2.5 py-2 rounded-lg text-left text-[12.5px] transition-colors cursor-pointer ${
                              isSelected
                                ? "bg-surface-2 text-foreground"
                                : "text-muted-foreground hover:text-foreground"
                            }`}
                          >
                            <span className="flex items-center gap-2.5 min-w-0">
                              <span className="text-muted-foreground shrink-0">{item.icon}</span>
                              <span className="font-medium truncate">{item.label}</span>
                            </span>
                            <span className="flex items-center gap-2 shrink-0">
                              {item.hint && (
                                <span className="text-[11px] text-subtle-foreground">
                                  {item.hint}
                                </span>
                              )}
                              {item.shortcut && <Kbd>{item.shortcut}</Kbd>}
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="px-3.5 py-2 border-t border-border-subtle bg-surface-1/60 flex items-center justify-between text-[11px] text-subtle-foreground">
              <span>ToTailor Command Bar</span>
              <span className="flex items-center gap-1.5">
                Select <CornerDownLeft className="w-3 h-3" />
              </span>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
