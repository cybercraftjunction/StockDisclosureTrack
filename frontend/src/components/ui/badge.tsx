import { cn } from "@/lib/utils";

export function Badge({
  children,
  variant = "default",
}: {
  children: React.ReactNode;
  variant?: "buy" | "sell" | "default" | "politician" | "insider" | "neutral";
}) {
  const styles = {
    buy: "border border-terminal-green/30 bg-terminal-green/10 text-terminal-green",
    sell: "border border-terminal-red/30 bg-terminal-red/10 text-terminal-red",
    politician: "border border-blue-500/30 bg-blue-500/10 text-blue-600 dark:text-blue-400",
    insider: "border border-violet-500/30 bg-violet-500/10 text-violet-600 dark:text-violet-400",
    neutral: "border border-terminal-border bg-terminal-bg text-terminal-text-secondary",
    default: "border border-terminal-border bg-terminal-bg text-terminal-muted",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center rounded px-2 py-0.5 text-2xs font-mono font-medium uppercase tracking-wide transition-all duration-300",
        styles[variant]
      )}
    >
      {children}
    </span>
  );
}
