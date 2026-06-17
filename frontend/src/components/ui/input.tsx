import { cn } from "@/lib/utils";

export function Input({
  className,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "w-full min-w-0 rounded-dt border border-terminal-border bg-terminal-bg px-3 py-2 text-xs text-terminal-text",
        "placeholder:text-terminal-muted",
        "transition-all duration-300 hover:border-terminal-muted/50",
        "focus:border-terminal-accent focus:ring-1 focus:ring-terminal-accent/30 focus:shadow-neon-accent",
        className
      )}
      {...props}
    />
  );
}

export function Select({
  className,
  children,
  ...props
}: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn(
        "w-full min-w-0 rounded-dt border border-terminal-border bg-terminal-bg px-3 py-2 text-xs text-terminal-text",
        "transition-all duration-300 hover:border-terminal-muted/50",
        "focus:border-terminal-accent focus:ring-1 focus:ring-terminal-accent/30 focus:shadow-neon-accent",
        className
      )}
      {...props}
    >
      {children}
    </select>
  );
}
