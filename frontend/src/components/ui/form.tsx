import * as React from "react";
import { cn } from "@/lib/utils";

export const Input = React.forwardRef<
  HTMLInputElement,
  React.InputHTMLAttributes<HTMLInputElement>
>(({ className, ...props }, ref) => (
  <input
    ref={ref}
    className={cn(
      "flex h-8 w-full rounded-md border border-border bg-surface-1 px-2.5 py-1 text-[12.5px] text-foreground placeholder:text-subtle-foreground focus:outline-none focus:border-border-strong focus:ring-2 focus:ring-primary/15 transition-craft",
      className
    )}
    {...props}
  />
));
Input.displayName = "Input";

export const Textarea = React.forwardRef<
  HTMLTextAreaElement,
  React.TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      "flex w-full rounded-md border border-border bg-surface-1 px-3 py-2 text-[12.5px] text-foreground placeholder:text-subtle-foreground focus:outline-none focus:border-border-strong focus:ring-2 focus:ring-primary/15 transition-craft resize-y leading-relaxed",
      className
    )}
    {...props}
  />
));
Textarea.displayName = "Textarea";

export const Select = React.forwardRef<
  HTMLSelectElement,
  React.SelectHTMLAttributes<HTMLSelectElement>
>(({ className, ...props }, ref) => (
  <select
    ref={ref}
    className={cn(
      "flex h-8 w-full rounded-md border border-border bg-surface-1 px-2.5 py-1 text-[12px] font-medium text-foreground focus:outline-none focus:border-border-strong focus:ring-2 focus:ring-primary/15 transition-craft cursor-pointer",
      className
    )}
    {...props}
  />
));
Select.displayName = "Select";
