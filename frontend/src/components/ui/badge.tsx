"use client";

import { cn } from "@/lib/utils";

const variants = {
  default:
    "border-terminal-border text-terminal-muted bg-terminal-panel",
  politician:
    "border-terminal-accent/30 text-terminal-accent bg-terminal-accent-muted shadow-neon-accent",
  insider:
    "border-terminal-neon-magenta/30 text-terminal-neon-magenta bg-terminal-neon-magenta/10 shadow-neon-magenta",
  neon: "border-terminal-neon-cyan/30 text-terminal-neon-cyan bg-terminal-neon-cyan/10 shadow-neon-cyan",
  violet: "border-terminal-neon-violet/30 text-terminal-neon-violet bg-terminal-neon-violet/10 shadow-neon-violet",
  positive: "border-terminal-green/30 text-terminal-green bg-terminal-green/10",
  negative: "border-terminal-red/30 text-terminal-red bg-terminal-red/10",
  buy: "border-terminal-green/30 text-terminal-green bg-terminal-green/10 shadow-neon-positive",
  sell: "border-terminal-red/30 text-terminal-red bg-terminal-red/10 shadow-neon-negative",
  neutral: "border-terminal-border/50 text-terminal-muted bg-terminal-panel",
};

export function Badge({
  className,
  children,
  variant = "default",
}: {
  className?: string;
  children: React.ReactNode;
  variant?: keyof typeof variants;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-dt border px-2 py-0.5 font-mono text-2xs font-medium uppercase tracking-wider transition-all duration-300",
        variants[variant],
        className,
      )}
    >
      {children}
    </span>
  );
}
