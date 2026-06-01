import { cn } from "@/lib/utils";

const LAG_CAP_DAYS = 60;

export function lagToneClass(days: number | null | undefined): string {
  if (days == null) return "text-terminal-muted";
  if (days > 45) return "text-terminal-red";
  if (days > 30) return "text-amber-500 dark:text-amber-400";
  return "text-terminal-muted";
}

function barToneClass(days: number): string {
  if (days > 45) return "bg-terminal-red";
  if (days > 30) return "bg-amber-500 dark:bg-amber-400";
  return "bg-terminal-green/60";
}

export function LagBar({
  days,
  maxDays = LAG_CAP_DAYS,
  showLabel = true,
  className,
}: {
  days: number | null | undefined;
  maxDays?: number;
  showLabel?: boolean;
  className?: string;
}) {
  if (days == null) {
    return <span className="text-2xs text-terminal-muted">—</span>;
  }

  const pct = Math.min(100, Math.round((days / maxDays) * 100));

  return (
    <div className={cn("flex min-w-[4.5rem] flex-col items-end gap-1", className)}>
      {showLabel && (
        <span className={cn("font-mono text-2xs tabular-nums", lagToneClass(days))}>{days}d</span>
      )}
      <div
        className="h-1 w-full overflow-hidden rounded-full bg-terminal-border"
        role="meter"
        aria-valuenow={days}
        aria-valuemin={0}
        aria-valuemax={maxDays}
        aria-label={`Disclosure lag ${days} days`}
      >
        <div
          className={cn("h-full rounded-full transition-[width]", barToneClass(days))}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
