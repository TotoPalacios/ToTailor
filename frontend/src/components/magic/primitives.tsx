import * as React from "react";
import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

/** Magic UI-inspired tabular animated counter for telemetry scores. */
export function NumberTicker({ value, suffix = "%" }: { value: number; suffix?: string }) {
  const [display, setDisplay] = useState(value);

  useEffect(() => {
    const start = display;
    const diff = value - start;
    if (Math.abs(diff) < 0.1) {
      setDisplay(value);
      return;
    }
    let frame = 0;
    const totalFrames = 18;
    const id = requestAnimationFrame(function tick() {
      frame += 1;
      const progress = Math.min(1, frame / totalFrames);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Number((start + diff * eased).toFixed(1)));
      if (frame < totalFrames) requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(id);
  }, [value]);

  return (
    <span className="tabular-nums font-mono">
      {display.toFixed(1)}
      {suffix}
    </span>
  );
}

/** Restrained Linear/Raycast active selection ring. */
export function BorderBeam({ active }: { active: boolean }) {
  if (!active) return null;
  return (
    <motion.span
      layoutId="active-template-ring"
      className="pointer-events-none absolute inset-0 rounded-lg border border-primary bg-primary/[0.04] shadow-[0_0_0_1px_rgba(227,27,35,0.22)]"
      transition={{ type: "spring", stiffness: 420, damping: 34 }}
    />
  );
}

/** Aceternity-inspired subtle surface spotlight card without heavy top borders. */
export function SpotlightCard({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  const [pos, setPos] = useState({ x: 0, y: 0, active: false });

  return (
    <div
      onMouseMove={(e) => {
        const rect = e.currentTarget.getBoundingClientRect();
        setPos({ x: e.clientX - rect.left, y: e.clientY - rect.top, active: true });
      }}
      onMouseLeave={() => setPos((p) => ({ ...p, active: false }))}
      className={cn(
        "relative overflow-hidden rounded-lg border border-border bg-surface-1 text-foreground transition-colors hover:border-border-strong",
        className
      )}
    >
      {pos.active && (
        <div
          className="pointer-events-none absolute -inset-px opacity-10 transition-opacity duration-300"
          style={{
            background: `radial-gradient(260px circle at ${pos.x}px ${pos.y}px, #E31B23, transparent 72%)`,
          }}
        />
      )}
      <div className="relative z-10">{children}</div>
    </div>
  );
}
