import { cn } from "@/lib/utils";

export function KpiStat({
  label,
  value,
  subtext,
  tone = "default",
}: {
  label: string;
  value: React.ReactNode;
  subtext?: string;
  tone?: "default" | "positive" | "accent" | "negative";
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

  return (
    <div
      className={cn(
        "rounded-dt-lg border border-terminal-border bg-terminal-panel p-4 shadow-panel transition-all duration-300",
        "animate-fade-in",
        glowClass,
        "hover:border-terminal-accent/20"
      )}
    >
      <p className="dt-section-title mb-2">{label}</p>
      <p className={cn("text-2xl font-mono font-semibold tabular-nums tracking-tight", toneClass)}>
        {value}
      </p>
      {subtext && <p className="mt-1 text-2xs text-terminal-muted">{subtext}</p>}
    </div>
  );
}
