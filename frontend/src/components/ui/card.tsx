import { cn } from "@/lib/utils";

export function Card({
  className,
  children,
  title,
}: {
  className?: string;
  children: React.ReactNode;
  title?: string;
}) {
  return (
    <div className={cn("rounded border border-terminal-border bg-terminal-panel p-4", className)}>
      {title && (
        <h3 className="text-xs font-mono uppercase tracking-wider text-terminal-muted mb-3">
          {title}
        </h3>
      )}
      {children}
    </div>
  );
}
