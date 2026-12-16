import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-1.5 whitespace-nowrap rounded-md text-[12.5px] font-medium tracking-[-0.01em] transition-craft disabled:pointer-events-none disabled:opacity-45 cursor-pointer select-none btn-press",
  {
    variants: {
      variant: {
        default:
          "bg-primary text-primary-foreground shadow-[inset_0_1px_0_rgba(255,255,255,0.10),0_1px_2px_rgba(0,0,0,0.08)] hover:bg-primary-hover active:bg-primary-active specular-primary",
        secondary:
          "bg-surface-2 text-foreground border border-border shadow-[inset_0_1px_0_rgba(255,255,255,0.04)] hover:bg-surface-3 hover:border-border-strong specular-top",
        outline:
          "border border-border bg-surface-1/60 text-foreground hover:bg-surface-2 hover:border-border-strong",
        ghost:
          "bg-transparent text-muted-foreground hover:text-foreground hover:bg-surface-2/80",
        destructive:
          "bg-[var(--brand-soft)] text-brand-text border border-primary/30 hover:bg-primary/10 hover:border-primary/50",
      },
      size: {
        xs: "h-7 px-2.5 text-[11.5px] rounded-[5px]",
        sm: "h-7.5 px-3 text-[12px]",
        default: "h-8.5 px-3.5 text-[12.5px]",
        lg: "h-9.5 px-4 text-[13px] font-semibold",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      ref={ref}
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  )
);
Button.displayName = "Button";
