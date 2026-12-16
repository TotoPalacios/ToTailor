import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-[5px] px-2 py-0.5 text-[11px] font-medium leading-tight tracking-tight transition-craft",
  {
    variants: {
      variant: {
        default:
          "bg-[var(--brand-soft)] text-brand-text border border-primary/25 font-semibold",
        solid: "bg-primary text-primary-foreground font-semibold specular-primary",
        crimson: "bg-crimson/90 text-white font-semibold",
        stone: "bg-surface-2 text-muted-foreground border border-border",
        emerald:
          "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/25",
        mono: "bg-surface-2 text-muted-foreground border border-border font-mono text-[10.5px] tabular-nums",
        guardrail: "bg-surface-2 text-foreground border border-border font-medium",
        guardrailPass: "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/25",
        guardrailFail: "bg-[var(--brand-soft)] text-brand-text border border-primary/30 font-medium",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant, className }))} {...props} />;
}
