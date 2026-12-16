import * as React from "react";
import { cn } from "@/lib/utils";

export function Kbd({ className, ...props }: React.HTMLAttributes<HTMLElement>) {
  return (
    <kbd
      className={cn(
        "inline-flex items-center justify-center rounded-[4px] border border-border bg-surface-3/90 px-1.5 py-0.5 font-mono text-[10px] font-medium leading-none text-subtle-foreground shadow-[0_1px_0_rgba(0,0,0,0.12)] tabular-nums transition-craft",
        className
      )}
      {...props}
    />
  );
}
