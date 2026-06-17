"use client";

import { cn } from "@/lib/utils";
import { AnimatedCounter } from "@/components/ui/animated-counter";

export function KpiStat({
  label,
  value,
  subtext,
  tone = "default",
  animated = true,
  delay = 0,
}: {
  label: string;
  value: React.ReactNode;
  subtext?: string;
  tone?: "default" | "positive" | "accent" | "negative";
  animated?: boolean;
  delay?: number;
}) {
  const toneClass = {
    default: "text-terminal-text",
    positive: "text-terminal-green",
    accent: "text-terminal-accent",
    negative: "text-terminal-red",
  }[tone];

  const glowClass = {
    default: "hover:shadow-neon-accent",
    positive: "hover:shadow-neon-positive",
    accent: "hover:shadow-neon-accent",
    negative: "hover:shadow-neon-negative",
  }[tone];

  const isNumeric =
    typeof value === "number" || (typeof value === "string" && !isNaN(Number(value)));

  return (
    <div
      className={cn(
        "rounded-dt-xl border border-terminal-border bg-terminal-panel/80 backdrop-blur-sm p-4 shadow-panel transition-all duration-300",
        "animate-fade-in",
        glowClass,
        "hover:border-terminal-accent/30 hover:-translate-y-0.5 hover:shadow-lg",
      )}
      style={{ animationDelay: `${delay}s` }}
    >
      <p className="dt-section-title mb-2">{label}</p>
      <p className={cn("text-2xl font-mono font-semibold tabular-nums tracking-tight", toneClass)}>
        {animated && isNumeric ? (
          <AnimatedCounter value={Number(value)} decimals={typeof value === "number" && value % 1 !== 0 ? 2 : 0} />
        ) : (
          value
        )}
      </p>
      {subtext && <p className="mt-1 text-2xs text-terminal-muted">{subtext}</p>}
    </div>
  );
}
